"""Auth 数据访问：User、PhoneVerificationCode、RefreshToken."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.base import BaseRepository
from app.db.models import User
from app.modules.auth.models import PhoneVerificationCode, RefreshToken


class UserRepository(BaseRepository[User]):
    model = User

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def get_by_phone(self, phone: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.phone == phone).where(User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()


class PhoneVerificationCodeRepository(BaseRepository[PhoneVerificationCode]):
    model = PhoneVerificationCode

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def get_valid_pending(self, phone: str, code: str) -> PhoneVerificationCode | None:
        now = datetime.now(timezone.utc)
        result = await self.session.execute(
            select(PhoneVerificationCode)
            .where(PhoneVerificationCode.phone == phone)
            .where(PhoneVerificationCode.code == code)
            .where(PhoneVerificationCode.status == "pending")
            .where(PhoneVerificationCode.expires_at > now)
            .order_by(PhoneVerificationCode.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def count_by_phone_since(self, phone: str, since: datetime) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(PhoneVerificationCode)
            .where(PhoneVerificationCode.phone == phone)
            .where(PhoneVerificationCode.created_at >= since)
        )
        return result.scalar_one()


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    model = RefreshToken

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def get_valid_by_hash(self, token_hash: str) -> RefreshToken | None:
        now = datetime.now(timezone.utc)
        result = await self.session.execute(
            select(RefreshToken)
            .where(RefreshToken.token_hash == token_hash)
            .where(RefreshToken.revoked_at.is_(None))
            .where(RefreshToken.expires_at > now)
        )
        return result.scalar_one_or_none()
