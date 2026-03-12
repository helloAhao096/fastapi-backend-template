"""全局共享 ORM 模型。

跨多个模块/层引用的模型放在此处，遵循分层规则：
core/ 和 modules/ 均可依赖 db/ 层。
"""

from app.db.models.user import User

__all__ = ["User"]
