from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserInfo
from app.services.user_service import create_user, authenticate_user, get_user_by_id
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.core.exceptions import CredentialsException
from app.models.session import Session
from app.models.audit_log import AuditLog
from app.dependencies import get_current_user
from app.config import get_settings
import uuid

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


@router.post("/register", status_code=201)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    user = await create_user(
        db, body.first_name, body.last_name, body.email, body.password
    )
    log = AuditLog(event_type="USER_REGISTER", actor_id=user.id,
                   metadata={"email": user.email})
    db.add(log)
    return {"message": "Registration successful. Please enroll your face.", "user_id": user.id}


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    user = await authenticate_user(db, body.email, body.password)

    token_data = {
        "sub": user.id,
        "email": user.email,
        "role_id": user.role_id,
        "face_enrolled": user.face_enrolled,
    }

    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token({"sub": user.id})

    # Persist session
    session = Session(
        user_id=user.id,
        refresh_token=refresh_token,
        expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.add(session)

    # Audit
    db.add(AuditLog(event_type="USER_LOGIN", actor_id=user.id,
                    ip_address=request.client.host if request.client else None))

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/refresh")
async def refresh_token(body: dict, db: AsyncSession = Depends(get_db)):
    token = body.get("refresh_token", "")
    try:
        payload = decode_token(token)
    except ValueError:
        raise CredentialsException("Invalid refresh token")

    result = await db.execute(
        select(Session).where(Session.refresh_token == token, Session.is_revoked == False)
    )
    session = result.scalar_one_or_none()
    if not session or session.expires_at < datetime.utcnow():
        raise CredentialsException("Refresh token expired or revoked")

    user = await get_user_by_id(db, payload["sub"])
    access_token = create_access_token({
        "sub": user.id, "email": user.email,
        "role_id": user.role_id, "face_enrolled": user.face_enrolled,
    })
    return {"access_token": access_token, "token_type": "Bearer"}


@router.post("/logout")
async def logout(body: dict, db: AsyncSession = Depends(get_db),
                 current_user=Depends(get_current_user)):
    token = body.get("refresh_token", "")
    result = await db.execute(
        select(Session).where(Session.refresh_token == token,
                              Session.user_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    if session:
        session.is_revoked = True
    db.add(AuditLog(event_type="USER_LOGOUT", actor_id=current_user.id))
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserInfo)
async def get_me(current_user=Depends(get_current_user)):
    return UserInfo(
        id=current_user.id,
        email=current_user.email,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        role=str(current_user.role_id),
        face_enrolled=current_user.face_enrolled,
        status=current_user.status,
    )