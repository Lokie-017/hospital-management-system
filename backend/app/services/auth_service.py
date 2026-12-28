from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    hash_refresh_token,
    verify_password,
)
from app.models.user import RefreshToken, User


settings = get_settings()


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def create_refresh_token(db: Session, user: User) -> tuple[str, RefreshToken]:
    raw_token = RefreshToken.generate()
    expires_at = datetime.now(timezone.utc) + timedelta(
        days=settings.jwt_refresh_token_expire_days
    )
    refresh_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_token),
        expires_at=expires_at,
    )
    db.add(refresh_record)
    db.commit()
    db.refresh(refresh_record)
    return raw_token, refresh_record


def create_token_pair(db: Session, user: User) -> dict[str, str]:
    access_token = create_access_token(user.id, user.role.value)
    refresh_token, _ = create_refresh_token(db, user)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }
