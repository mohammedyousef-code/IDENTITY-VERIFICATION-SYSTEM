import pytest
import numpy as np
from app.services.face_recognition import compute_similarity
from app.services.crypto import encrypt_embedding, decrypt_embedding


# ── Unit tests: similarity ────────────────────────────────

def test_cosine_similarity_identical_vectors():
    """Two identical L2-normalised vectors → similarity = 1.0."""
    n = 512
    vec = [1.0 / (n ** 0.5)] * n
    assert abs(compute_similarity(vec, vec) - 1.0) < 1e-5


def test_cosine_similarity_orthogonal_vectors():
    """Two orthogonal vectors → similarity ≈ 0.0."""
    v1 = [1.0] + [0.0] * 511
    v2 = [0.0, 1.0] + [0.0] * 510
    assert abs(compute_similarity(v1, v2)) < 1e-5


def test_cosine_similarity_opposite_vectors():
    """Two opposite vectors → similarity ≈ -1.0."""
    v1 = [1.0] + [0.0] * 511
    v2 = [-1.0] + [0.0] * 511
    assert abs(compute_similarity(v1, v2) + 1.0) < 1e-5


def test_cosine_similarity_range():
    """Similarity must always be in [-1, 1]."""
    rng = np.random.default_rng(42)
    for _ in range(20):
        v1 = rng.standard_normal(512).tolist()
        v2 = rng.standard_normal(512).tolist()
        # Normalise
        v1 = (np.array(v1) / np.linalg.norm(v1)).tolist()
        v2 = (np.array(v2) / np.linalg.norm(v2)).tolist()
        score = compute_similarity(v1, v2)
        assert -1.0 - 1e-5 <= score <= 1.0 + 1e-5


# ── Unit tests: crypto ────────────────────────────────────

def test_encrypt_decrypt_roundtrip_precision():
    """Encrypt then decrypt returns original floats within float32 precision."""
    original = [float(i) / 1000.0 for i in range(512)]
    ct, iv = encrypt_embedding(original)
    recovered = decrypt_embedding(ct, iv)

    assert len(recovered) == 512
    for a, b in zip(original, recovered):
        assert abs(a - b) < 1e-6, f"Mismatch at value {a}: got {b}"


def test_different_iv_each_call():
    """Every encryption call must produce a unique IV (nonce)."""
    emb = [0.5] * 512
    _, iv1 = encrypt_embedding(emb)
    _, iv2 = encrypt_embedding(emb)
    assert iv1 != iv2, "IVs must be unique per encryption"


def test_ciphertext_not_plaintext():
    """Encrypted bytes must differ from raw embedding bytes."""
    import struct
    emb = [1.0] * 512
    raw = struct.pack(f"{len(emb)}f", *emb)
    ct, _ = encrypt_embedding(emb)
    assert ct != raw


def test_tampered_ciphertext_raises():
    """Decrypting a tampered ciphertext must raise an exception (GCM auth tag)."""
    from cryptography.exceptions import InvalidTag
    emb = [0.1] * 512
    ct, iv = encrypt_embedding(emb)
    tampered = bytes([ct[0] ^ 0xFF]) + ct[1:]  # flip first byte
    with pytest.raises(Exception):
        decrypt_embedding(tampered, iv)


# ── Integration test: enroll API (no real model, mock) ───

@pytest.mark.asyncio
async def test_enroll_requires_auth(client):
    """Enroll endpoint rejects unauthenticated requests."""
    resp = await client.post("/v1/faces/enroll", json={"images": ["base64data"]})
    assert resp.status_code == 422  # missing Authorization header


@pytest.mark.asyncio
async def test_enroll_too_few_images(client):
    """Enroll with fewer than 3 images returns 422."""
    # Register & login first
    await client.post("/v1/auth/register", json={
        "first_name": "FaceUser", "last_name": "Test",
        "email": "faceuser@test.com", "password": "FacePass123!"
    })
    login = await client.post("/v1/auth/login", json={
        "email": "faceuser@test.com", "password": "FacePass123!"
    })
    token = login.json()["access_token"]

    resp = await client.post(
        "/v1/faces/enroll",
        json={"images": ["img1", "img2"]},  # only 2 → should fail
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_verify_no_template(client):
    """Verify fails with 404 if user has no template enrolled."""
    await client.post("/v1/auth/register", json={
        "first_name": "NoFace", "last_name": "User",
        "email": "noface@test.com", "password": "NoFacePass123!"
    })
    login = await client.post("/v1/auth/login", json={
        "email": "noface@test.com", "password": "NoFacePass123!"
    })
    token = login.json()["access_token"]

    resp = await client.post(
        "/v1/faces/verify",
        json={"image": "base64imagedata"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 404