"""User 模型：全局共享实体。

auth 写（创建用户）、user 读/改（个人资料）、cares/health/location/medication 读。
"""

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import SoftDeleteBaseModel


class User(SoftDeleteBaseModel):
    __tablename__ = "users"

    phone: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    apple_user_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    wechat_openid: Mapped[str | None] = mapped_column(String(255), nullable=True)
    auth_provider: Mapped[str] = mapped_column(String(20), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    accessibility_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
