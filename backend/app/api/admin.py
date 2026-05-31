from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.schemas.user import UserResponse
from app.models.user import User
from app.models.verification_history import VerificationHistory
from app.models.audit_log import AuditLog
from app.dependencies import require_admin
from app.services.user_service import get_user_by_id

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    offset = (page - 1) * limit
    result = await db.execute(
        select(User).offset(offset).limit(limit).order_by(User.created_at.desc())
    )
    return [UserResponse.model_validate(u) for u in result.scalars().all()]


@router.put("/users/{user_id}/suspend")
async def suspend_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_admin),
):
    user = await get_user_by_id(db, user_id)
    user.status = "SUSPENDED"
    db.add(AuditLog(event_type="USER_SUSPENDED", actor_id=admin.id, target_id=user_id))
    return {"message": f"User {user_id} suspended"}


@router.put("/users/{user_id}/activate")
async def activate_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_admin),
):
    user = await get_user_by_id(db, user_id)
    user.status = "ACTIVE"
    db.add(AuditLog(event_type="USER_ACTIVATED", actor_id=admin.id, target_id=user_id))
    return {"message": f"User {user_id} activated"}


@router.get("/stats")
async def get_stats(db: AsyncSession = Depends(get_db), _=Depends(require_admin)):
    total_users = (await db.execute(select(func.count(User.id)))).scalar()
    total_verif = (await db.execute(select(func.count(VerificationHistory.id)))).scalar()
    matches = (await db.execute(
        select(func.count(VerificationHistory.id))
        .where(VerificationHistory.result == "MATCH")
    )).scalar()
    return {
        "total_users": total_users,
        "total_verifications": total_verif,
        "total_matches": matches,
        "success_rate": round(matches / total_verif * 100, 2) if total_verif else 0,
    }


@router.get("/audit-log")
async def get_audit_log(
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
):
    offset = (page - 1) * limit
    result = await db.execute(
        select(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .offset(offset).limit(limit)
    )
    logs = result.scalars().all()
    return [{"id": l.id, "event_type": l.event_type, "actor_id": l.actor_id,
             "ip_address": l.ip_address, "created_at": l.created_at.isoformat()}
            for l in logs]