import base64
import time
import io
import numpy as np
from PIL import Image
import cv2
import insightface
from insightface.app import FaceAnalysis
from app.config import get_settings
from app.core.exceptions import FaceException

settings = get_settings()

# ── Initialise InsightFace once at module level ──────────────
_face_app: FaceAnalysis | None = None


def get_face_app() -> FaceAnalysis:
    global _face_app
    if _face_app is None:
        _face_app = FaceAnalysis(
            name="buffalo_l",
            providers=["CPUExecutionProvider"],
        )
        _face_app.prepare(ctx_id=-1, det_size=(640, 640))
    return _face_app


def decode_base64_image(b64_string: str) -> np.ndarray:
    """Convert base64 image string to BGR numpy array."""
    if "," in b64_string:
        b64_string = b64_string.split(",", 1)[1]
    raw = base64.b64decode(b64_string)
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def extract_embedding(b64_image: str) -> tuple[list[float], float]:
    """
    Detect face, extract ArcFace embedding.
    Returns (embedding_512d, det_confidence).
    Raises FaceException on failure.
    """
    app = get_face_app()
    img = decode_base64_image(b64_image)

    faces = app.get(img)

    if len(faces) == 0:
        raise FaceException("No face detected in the image.")
    if len(faces) > 1:
        raise FaceException("Multiple faces detected. Please provide a single face.")

    face = faces[0]
    det_score = float(face.det_score)

    if det_score < 0.90:
        raise FaceException(f"Face quality too low (score={det_score:.2f}). Please use a clearer image.")

    # L2-normalise the embedding
    emb = face.embedding
    emb = emb / np.linalg.norm(emb)
    return emb.tolist(), det_score


def compute_similarity(emb1: list[float], emb2: list[float]) -> float:
    """Cosine similarity between two L2-normalised embeddings."""
    a = np.array(emb1, dtype=np.float32)
    b = np.array(emb2, dtype=np.float32)
    return float(np.dot(a, b))  # both are already L2-normalised


def enroll_embeddings(b64_images: list[str]) -> tuple[list[float], float]:
    """
    Extract embeddings from multiple images and return the mean embedding.
    Returns (mean_embedding, avg_quality).
    """
    embeddings = []
    qualities = []

    for b64 in b64_images:
        emb, quality = extract_embedding(b64)
        embeddings.append(emb)
        qualities.append(quality)

    mean_emb = np.mean(embeddings, axis=0).tolist()
    # Re-normalise the mean
    arr = np.array(mean_emb)
    arr = arr / np.linalg.norm(arr)
    return arr.tolist(), float(np.mean(qualities))


def verify(
    probe_b64: str,
    stored_embedding: list[float],
    threshold: float = 0.65,
) -> dict:
    """
    Full verification pipeline.
    Returns dict with result, similarity_score, processing_ms.
    """
    start = time.perf_counter()
    probe_emb, _ = extract_embedding(probe_b64)
    score = compute_similarity(probe_emb, stored_embedding)
    elapsed_ms = int((time.perf_counter() - start) * 1000)

    return {
        "result": "MATCH" if score >= threshold else "NO_MATCH",
        "similarity_score": round(score, 4),
        "threshold": threshold,
        "processing_ms": elapsed_ms,
    }