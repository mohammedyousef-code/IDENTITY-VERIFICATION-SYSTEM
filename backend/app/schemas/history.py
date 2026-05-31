from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class HistoryItem(BaseModel):
    id: str
    result: str
    similarity_score: float
    threshold_used: float
    processing_ms: Optional[int]
    ip_address: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class PaginatedHistory(BaseModel):
    data: list[HistoryItem]
    total: int
    page: int
    pages: int