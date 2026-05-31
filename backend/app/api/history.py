import math
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.schemas.history import HistoryItem, PaginatedHistory
from app.models.verification_history import VerificationHistory
from app.dependencies import get_current_user

router = APIRouter(prefix="/history", tags=["History"])


@router.get("", response_model=PaginatedHistory)
async def get_my_history(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    offset = (page - 1) * limit

    count_result = await db.execute(
        select(func.count()).where(VerificationHistory.user_id == current_user.id)
    )
    total = count_result.scalar()

    rows = await db.execute(
        select(VerificationHistory)
        .where(VerificationHistory.user_id == current_user.id)
        .order_by(VerificationHistory.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    items = rows.scalars().all()

    return PaginatedHistory(
        data=[HistoryItem.model_validate(i) for i in items],
        total=total,
        page=page,
        pages=math.ceil(total / limit),
    )