"""Unified limit/offset pagination per API spec §1.2.

Re-export LimitOffsetParams and LimitOffsetPage so all list endpoints use
the same query params (limit, offset) and response shape (items, total, limit, offset).
Call add_pagination(app) in main.py once.
"""

from __future__ import annotations

from fastapi_pagination import add_pagination
from fastapi_pagination.limit_offset import LimitOffsetPage, LimitOffsetParams

__all__ = [
    "LimitOffsetParams",
    "LimitOffsetPage",
    "add_pagination",
]
