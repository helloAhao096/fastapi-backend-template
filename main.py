"""FastAPI application entry. All routes under /api/v1."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import router as api_router
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.pagination import add_pagination
from app.core.response import error_response
from app.db.connection import close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.DEBUG:
        await init_db()
    yield
    await close_db()


app = FastAPI(title="Backend API", version="0.1.0", lifespan=lifespan)

# CORS: allow_origins from config (e.g. "*" or "https://app.example.com")
_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
add_pagination(app)


# ---------- Exception handlers (order: specific → generic) ----------


@app.exception_handler(AppError)
async def app_error_handler(
    _request: Request, exc: AppError
) -> JSONResponse:
    body = error_response(exc.code, exc.message, exc.details)
    return JSONResponse(status_code=exc.status_code, content=body)


_HTTP_CODE_MAP: dict[int, str] = {
    400: "INVALID_PARAMETER",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    429: "RATE_LIMITED",
}


@app.exception_handler(HTTPException)
async def http_exception_handler(
    _request: Request, exc: HTTPException
) -> JSONResponse:
    code = _HTTP_CODE_MAP.get(exc.status_code, "HTTP_ERROR")
    message = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    body = error_response(code, message)
    return JSONResponse(status_code=exc.status_code, content=body)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    details = [
        {"field": e.get("loc", [""])[-1], "message": e.get("msg", "")}
        for e in exc.errors()
    ]
    body = error_response("VALIDATION_ERROR", "请求参数校验失败", details)
    return JSONResponse(status_code=422, content=body)


@app.exception_handler(Exception)
async def generic_exception_handler(
    _request: Request, exc: Exception
) -> JSONResponse:
    body = error_response(
        "INTERNAL_ERROR",
        "服务器内部错误" if not settings.DEBUG else str(exc),
    )
    return JSONResponse(status_code=500, content=body)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
