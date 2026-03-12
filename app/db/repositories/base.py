"""Generic async repository with CRUD, soft-delete, and pagination."""
from typing import Any, Generic, TypeVar
from uuid import UUID

from fastapi_pagination import Params
from fastapi_pagination.ext.sqlalchemy import paginate
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base, SoftDeleteMixin

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    model: type[ModelType]

    def __init__(self, session: AsyncSession):
        self.session = session

    def _supports_soft_delete(self) -> bool:
        return issubclass(self.model, SoftDeleteMixin)

    def _not_deleted(self, stmt):
        if self._supports_soft_delete():
            stmt = stmt.where(self.model.deleted_at.is_(None))  # type: ignore[attr-defined]
        return stmt

    async def get(self, id: str | UUID, *, include_deleted: bool = False):
        instance = await self.session.get(self.model, str(id))
        if instance is None:
            return None
        if (
            not include_deleted
            and self._supports_soft_delete()
            and instance.deleted_at is not None  # type: ignore[attr-defined]
        ):
            return None
        return instance

    async def list(
        self,
        *,
        offset: int = 0,
        limit: int = 100,
        order_by: Any | None = None,
        include_deleted: bool = False,
    ) -> list[ModelType]:
        stmt = select(self.model)
        if not include_deleted:
            stmt = self._not_deleted(stmt)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        stmt = stmt.offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def paginate(
        self,
        params: Params | None = None,
        *,
        order_by: Any | None = None,
        include_deleted: bool = False,
    ):
        stmt = select(self.model)
        if not include_deleted:
            stmt = self._not_deleted(stmt)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        return await paginate(self.session, stmt, params=params or Params())

    async def create(self, instance: ModelType) -> ModelType:
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    def _allowed_update_keys(self) -> set[str]:
        """Column names that are writable (exclude pk, server_default-only, etc.)."""
        return {c.name for c in self.model.__table__.columns if c.name != "id"}

    async def update(self, id: str | UUID, **kwargs: Any):
        instance = await self.get(id)
        if instance is None:
            return None
        allowed = self._allowed_update_keys()
        for key, value in kwargs.items():
            if key in allowed:
                setattr(instance, key, value)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def delete(self, id: str | UUID) -> bool:
        instance = await self.get(id, include_deleted=True)
        if instance is None:
            return False
        if self._supports_soft_delete():
            instance.soft_delete()  # type: ignore[attr-defined]
            await self.session.flush()
        else:
            await self.session.delete(instance)
            await self.session.flush()
        return True

    async def hard_delete(self, id: str | UUID) -> bool:
        instance = await self.get(id, include_deleted=True)
        if instance is None:
            return False
        await self.session.delete(instance)
        await self.session.flush()
        return True

    async def restore(self, id: str | UUID) -> bool:
        if not self._supports_soft_delete():
            return False
        instance = await self.get(id, include_deleted=True)
        if instance is None or not instance.is_deleted:  # type: ignore[attr-defined]
            return False
        instance.restore()  # type: ignore[attr-defined]
        await self.session.flush()
        return True

    async def exists(self, id: str | UUID, *, include_deleted: bool = False) -> bool:
        return (await self.get(id, include_deleted=include_deleted)) is not None

    async def count(self, *, include_deleted: bool = False) -> int:
        stmt = select(func.count()).select_from(self.model)
        if not include_deleted:
            stmt = self._not_deleted(stmt)
        result = await self.session.execute(stmt)
        return result.scalar_one()
