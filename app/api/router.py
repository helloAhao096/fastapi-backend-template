"""API 路由入口：仅挂载版本路由，前缀在 main 中统一为 /api。"""
from fastapi import APIRouter

from app.api.v1.api import api_router as v1_router

router = APIRouter()


@router.get("/ping", tags=["探针"])
def ping() -> dict[str, str]:
    """存活探针，供负载均衡 / k8s 使用。无 DB、无鉴权。"""
    return {"status": "ok"}


router.include_router(v1_router)

__all__ = ["router"]
