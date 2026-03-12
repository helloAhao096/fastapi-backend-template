"""Auth 业务逻辑：发送验证码、登录、刷新、登出."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import InvalidCode, RateLimited
from app.core.security import create_access_token
from app.db.models import User
from app.modules.auth.models import PhoneVerificationCode, RefreshToken
from app.modules.auth.repositories import (
    PhoneVerificationCodeRepository,
    RefreshTokenRepository,
    UserRepository,
)
from app.modules.auth.schemas import LoginResponse, UserPublic

CODE_EXPIRE_SECONDS = 300
RATE_LIMIT_PER_MINUTE = 1
RATE_LIMIT_PER_DAY = 5


def _hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _user_to_public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        phone=user.phone,
        accessibility_mode=user.accessibility_mode,
    )


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)
        self.code_repo = PhoneVerificationCodeRepository(session)
        self.refresh_repo = RefreshTokenRepository(session)

    async def send_code(self, phone: str) -> int:
        """发送验证码，返回有效秒数。限流：1 分钟 1 次、每日 5 次。"""
        now = datetime.now(timezone.utc)
        one_min_ago = now - timedelta(minutes=1)
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        n_min = await self.code_repo.count_by_phone_since(phone, one_min_ago)
        if n_min >= RATE_LIMIT_PER_MINUTE:
            raise RateLimited("发送过于频繁，请 1 分钟后再试")

        n_day = await self.code_repo.count_by_phone_since(phone, day_start)
        if n_day >= RATE_LIMIT_PER_DAY:
            raise RateLimited("今日发送次数已达上限")

        code = "".join(secrets.choice("0123456789") for _ in range(6))
        expires_at = now + timedelta(seconds=CODE_EXPIRE_SECONDS)
        row = PhoneVerificationCode(
            phone=phone,
            code=code,
            status="pending",
            expires_at=expires_at,
        )
        await self.code_repo.create(row)
        # TODO: 调用短信通道发送 code，MVP 阶段可仅落库（开发时查库或日志查看）
        return CODE_EXPIRE_SECONDS

    async def login_with_phone(self, phone: str, code: str) -> LoginResponse:
        """验证码校验通过则登录或注册，返回 tokens 与用户信息。"""
        pending = await self.code_repo.get_valid_pending(phone, code)
        if not pending:
            raise InvalidCode("验证码错误或已过期")

        now = datetime.now(timezone.utc)
        pending.status = "used"
        pending.used_at = now
        await self.session.flush()

        user = await self.user_repo.get_by_phone(phone)
        if user is None:
            user = User(
                phone=phone,
                auth_provider="phone",
            )
            await self.user_repo.create(user)

        refresh_token_str = secrets.token_urlsafe(32)
        token_hash = _hash_refresh_token(refresh_token_str)
        expires_at = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        refresh_row = RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        await self.refresh_repo.create(refresh_row)

        access_token = create_access_token(user.id)
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token_str,
            token_type="Bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_SECONDS,
            user=_user_to_public(user),
        )

    async def refresh_tokens(self, refresh_token: str) -> LoginResponse:
        """用 refresh_token 换新的 access_token 与可选的新 refresh_token。"""
        token_hash = _hash_refresh_token(refresh_token)
        row = await self.refresh_repo.get_valid_by_hash(token_hash)
        if not row:
            raise InvalidCode("刷新令牌无效或已过期")

        user = await self.user_repo.get(row.user_id)
        if not user:
            raise InvalidCode("用户不存在")

        # 可选：轮换 refresh_token（撤销旧的、签发新的），此处简化仅重新签发 access_token
        access_token = create_access_token(user.id)
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="Bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_SECONDS,
            user=_user_to_public(user),
        )

    async def logout(self, refresh_token: str | None) -> None:
        """若传入 refresh_token 则吊销该令牌。"""
        if not refresh_token:
            return
        token_hash = _hash_refresh_token(refresh_token)
        row = await self.refresh_repo.get_valid_by_hash(token_hash)
        if row:
            row.revoked_at = datetime.now(timezone.utc)
            await self.session.flush()
