"""Business exceptions mapped to API spec error codes (api-spec.md §1.8)."""

from __future__ import annotations


class AppError(Exception):
    """Base for all business exceptions.

    Subclasses set *status_code* and *code* as class-level defaults.
    Handlers in main.py read these to build the unified error envelope.
    """

    status_code: int = 500
    code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        message: str = "",
        *,
        details: list[dict] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


# --- 400 ---

class InvalidParameter(AppError):
    status_code = 400
    code = "INVALID_PARAMETER"


# --- 401 ---

class InvalidCredentials(AppError):
    status_code = 401
    code = "INVALID_CREDENTIALS"


class InvalidCode(AppError):
    status_code = 401
    code = "INVALID_CODE"


class OAuthFailed(AppError):
    status_code = 401
    code = "OAUTH_FAILED"


# --- 403 ---

class Forbidden(AppError):
    status_code = 403
    code = "FORBIDDEN"


# --- 404 ---

class NotFound(AppError):
    status_code = 404
    code = "NOT_FOUND"


# --- 409 ---

class Conflict(AppError):
    status_code = 409
    code = "CONFLICT"


# --- 429 ---

class RateLimited(AppError):
    status_code = 429
    code = "RATE_LIMITED"
