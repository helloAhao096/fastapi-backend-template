"""Shared path/query parameter validators as FastAPI dependencies.

Per API spec §1.5: health, location, medications 等领域的 user_id 必须为 UUID，不接受 me。
"""

from __future__ import annotations

import uuid

from app.core.exceptions import InvalidParameter


def require_user_id_uuid(user_id: str) -> str:
    """Dependency: validate path user_id is a UUID (not \"me\").

    Use in routes like GET /health/{user_id}, /location/{user_id}, /medications/{user_id}.
    Raises InvalidParameter (400) if user_id is \"me\" or not a valid UUID.
    """
    if user_id.strip().lower() == "me":
        raise InvalidParameter("此接口不支持 me，请传入有效 UUID")
    try:
        uuid.UUID(user_id)
    except (ValueError, TypeError):
        raise InvalidParameter("user_id 必须是有效 UUID")
    return user_id
