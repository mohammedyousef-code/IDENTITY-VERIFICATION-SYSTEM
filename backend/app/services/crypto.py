import os
import struct
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from app.config import get_settings

settings = get_settings()

# Ensure 32-byte key
_RAW_KEY = settings.FACE_ENCRYPTION_KEY.encode()[:32].ljust(32, b"\x00")


def encrypt_embedding(embedding: list[float]) -> tuple[bytes, bytes]:
    """Encrypt a 512-d float32 embedding with AES-256-GCM."""
    raw = struct.pack(f"{len(embedding)}f", *embedding)
    iv = os.urandom(12)  # 96-bit nonce — never reuse
    ct = AESGCM(_RAW_KEY).encrypt(iv, raw, None)
    return ct, iv


def decrypt_embedding(ct: bytes, iv: bytes) -> list[float]:
    """Decrypt and reconstruct embedding vector."""
    raw = AESGCM(_RAW_KEY).decrypt(iv, ct, None)
    n = len(raw) // 4
    return list(struct.unpack(f"{n}f", raw))