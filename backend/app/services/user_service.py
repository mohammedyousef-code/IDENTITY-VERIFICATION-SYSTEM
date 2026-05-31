from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.core.security import hash_password, verify_password
from app.core.exceptions import NotFoundException, ConflictException, CredentialsException


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: str) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundException(f"User {user_id} not found")
    return user


async def create_user(db: AsyncSession, first_name: str, last_name: str,
                      email: str, password: str) -> User:
    existing = await get_user_by_email(db, email)
    if existing:
        raise ConflictException("Email already registered")

    user = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        password_hash=hash_password(password),
        status="PENDING",
    )
    db.add(user)
    await db.flush()
    return user


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User:
    user = await get_user_by_email(db, email)
    if not user:
        raise CredentialsException("Invalid email or password")

    # Check lockout
    if user.locked_until and user.locked_until > datetime.utcnow():
        raise CredentialsException(f"Account locked until {user.locked_until.isoformat()}")

    if not verify_password(password, user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= 5:
            from datetime import timedelta
            user.locked_until = datetime.utcnow() + timedelta(minutes=30)
        await db.flush()
        raise CredentialsException("Invalid email or password")

    # Reset on success
    user.failed_attempts = 0
    user.locked_until = None
    user.last_login = datetime.utcnow()
    await db.flush()
    return user