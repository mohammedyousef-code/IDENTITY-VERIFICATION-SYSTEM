from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.core.security import decode_token
from app.core.exceptions import CredentialsException, ForbiddenException
from app.services.user_service import get_user_by_id
from app.models.user import User


async def get_current_user(
    authorization: str = Header(...),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not authorization.startswith("Bearer "):
        raise CredentialsException("Missing Bearer token")
    token = authorization.split(" ", 1)[1]
    try:
        payload = decode_token(token)
    except ValueError:
        raise CredentialsException()

    user_id: str = payload.get("sub")
    if not user_id:
        raise CredentialsException()

    user = await get_user_by_id(db, user_id)
    if user.status == "SUSPENDED":
        raise ForbiddenException("Account suspended")
    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role_id != 2:  # ADMIN role id = 2
        raise ForbiddenException("Admin access required")
    return current_user