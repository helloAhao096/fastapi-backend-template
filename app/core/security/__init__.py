"""JWT creation/verification and current-user dependencies.

Token payload: sub (user_id), exp, type="access" (per architecture §6.2).
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Annotated

from fastapi import Depends, Request
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import InvalidCredentials
from app.db.connection import get_db
from app.db.models import User

ALGORITHM = "HS256"
TOKEN_TYPE_ACCESS = "access"


def create_access_token(sub: str) -> str:
    """Create a signed access_token for user_id (sub)."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(seconds=settings.ACCESS_TOKEN_EXPIRE_SECONDS)
    payload = {
        "sub": sub,
        "exp": expire,
        "iat": now,
        "type": TOKEN_TYPE_ACCESS,
    }
    return jwt.encode(
        payload,
        settings.JWT_SECRET,
        algorithm=ALGORITHM,
    )


def _get_bearer_token(request: Request) -> str | None:
    raw = request.headers.get("Authorization")
    if not raw or not raw.startswith("Bearer "):
        return None
    return raw[7:].strip() or None


def _verify_access_token(token: str) -> str:
    """Decode and validate token; return sub (user_id). Raises InvalidCredentials on failure."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[ALGORITHM],
        )
    except JWTError:
        raise InvalidCredentials("无效或过期的访问凭证")
    if payload.get("type") != TOKEN_TYPE_ACCESS:
        raise InvalidCredentials("无效的访问凭证")
    sub = payload.get("sub")
    if not sub:
        raise InvalidCredentials("无效的访问凭证")
    return str(sub)


async def get_current_user(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Dependency: require valid Bearer token and return the authenticated User."""
    token = _get_bearer_token(request)
    if not token:
        raise InvalidCredentials("未提供访问凭证")
    user_id = _verify_access_token(token)
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or user.deleted_at is not None:
        raise InvalidCredentials("用户不存在或已失效")
    return user


async def get_current_user_optional(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User | None:
    """Dependency: if Bearer token present and valid, return User; otherwise None."""
    token = _get_bearer_token(request)
    if not token:
        return None
    try:
        user_id = _verify_access_token(token)
    except InvalidCredentials:
        return None
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or user.deleted_at is not None:
        return None
    return user
