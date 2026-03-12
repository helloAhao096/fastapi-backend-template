"""Unified error response format per API spec (§1.1)."""

from __future__ import annotations

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    field: str | None = None
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorBody


def error_response(
    code: str,
    message: str,
    details: list[dict | ErrorDetail] | None = None,
) -> dict:
    """Build the canonical ``{"error": {...}}`` dict.

    *details* accepts raw dicts **or** ``ErrorDetail`` instances so both
    exception handlers (dicts) and typed callers work without conversion.
    """
    if details:
        detail_list = [
            d if isinstance(d, ErrorDetail) else ErrorDetail(**d)
            for d in details
        ]
    else:
        detail_list = None
    body = ErrorBody(code=code, message=message, details=detail_list)
    return {"error": body.model_dump()}
