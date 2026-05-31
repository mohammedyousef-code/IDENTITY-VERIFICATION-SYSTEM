from app.services.face_recognition import (
    extract_embedding,
    enroll_embeddings,
    compute_similarity,
    verify,
    decode_base64_image,
    get_face_app,
)
from app.services.crypto import (
    encrypt_embedding,
    decrypt_embedding,
)
from app.services.user_service import (
    get_user_by_email,
    get_user_by_id,
    create_user,
    authenticate_user,
)

__all__ = [
    "extract_embedding",
    "enroll_embeddings",
    "compute_similarity",
    "verify",
    "decode_base64_image",
    "get_face_app",
    "encrypt_embedding",
    "decrypt_embedding",
    "get_user_by_email",
    "get_user_by_id",
    "create_user",
    "authenticate_user",
]