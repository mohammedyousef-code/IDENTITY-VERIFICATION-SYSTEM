from pydantic import BaseModel
from typing import Optional


class EnrollRequest(BaseModel):
    images: list[str]  # list of base64 images (3 to 5)


class EnrollResponse(BaseModel):
    message: str
    image_count: int
    quality_score: float


class VerifyRequest(BaseModel):
    image: str           # base64 image
    user_id: Optional[str] = None  # defaults to current user


class VerifyResponse(BaseModel):
    result: str
    similarity_score: float
    threshold: float
    processing_ms: int
    verification_id: Optional[str] = None
    timestamp: str