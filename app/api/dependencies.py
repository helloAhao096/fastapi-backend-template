"""API 层依赖入口。

路由所需注入项（DB 会话、当前用户、路径参数校验）在此统一定义类型别名，
实现仍在 core/db 层。路由从本模块 import 即可，便于统一签名与测试 override。

用法示例：

    from fastapi import APIRouter
    from app.api.dependencies import CurrentUser, SessionDep, UserIdParam

    @router.get("/users/me")
    async def me(user: CurrentUser):
        ...

    @router.get("/health/{user_id}")
    async def get_health(user_id: UserIdParam, db: SessionDep):
        ...
"""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.params import require_user_id_uuid
from app.core.security import get_current_user, get_current_user_optional
from app.db.connection import get_db
from app.db.models import User

# ---------- 类型别名：路由函数签名用 ----------

SessionDep = Annotated[AsyncSession, Depends(get_db)]
"""注入异步 DB 会话，请求结束自动 commit/rollback。"""

CurrentUser = Annotated[User, Depends(get_current_user)]
"""注入当前登录用户，未登录或无效 token 返回 401。"""

CurrentUserOptional = Annotated[User | None, Depends(get_current_user_optional)]
"""注入当前用户或 None（未带 token / token 无效时不报错）。"""

UserIdParam = Annotated[str, Depends(require_user_id_uuid)]
"""路径参数 user_id 的校验依赖：必须为有效 UUID，禁止 \"me\"。用于 /health/{user_id}、/location/{user_id}、/medications/{user_id}。"""

# ---------- 依赖函数：供 router 级 dependencies 或测试 dependency_overrides 使用 ----------

__all__ = [
    "SessionDep",
    "CurrentUser",
    "CurrentUserOptional",
    "UserIdParam",
    "get_db",
    "get_current_user",
    "get_current_user_optional",
    "require_user_id_uuid",
]
