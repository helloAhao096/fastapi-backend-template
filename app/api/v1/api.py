"""API v1 路由注册。

前缀 /v1，与上层 prefix=/api 组合后为 /api/v1。
业务模块路由在 app.modules.{module}.routers 定义，在此按依赖阶段注册。
"""
from fastapi import APIRouter

from app.modules.auth.routers import router as auth_router

api_router = APIRouter(prefix="/v1")
api_router.include_router(auth_router, tags=["认证"])
