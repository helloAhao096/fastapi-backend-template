"""Auth 路由：发送验证码、手机号登录、刷新、登出。"""

from fastapi import APIRouter

from app.modules.auth.dependencies import AuthServiceDep
from app.modules.auth.schemas import (
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    RefreshRequest,
    SendCodeRequest,
    SendCodeResponse,
)

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/phone/send-code", response_model=SendCodeResponse)
async def send_code(body: SendCodeRequest, service: AuthServiceDep):
    """发送验证码。限流：1 分钟 1 次、每日 5 次。"""
    expires_in = await service.send_code(body.phone)
    return SendCodeResponse(expires_in=expires_in)


@router.post("/phone/login", response_model=LoginResponse)
async def login(body: LoginRequest, service: AuthServiceDep):
    """手机号 + 验证码登录/注册。"""
    return await service.login_with_phone(body.phone, body.code)


@router.post("/refresh", response_model=LoginResponse)
async def refresh(body: RefreshRequest, service: AuthServiceDep):
    """用 refresh_token 换取新的 access_token。"""
    return await service.refresh_tokens(body.refresh_token)


@router.post("/logout")
async def logout(service: AuthServiceDep, body: LogoutRequest | None = None):
    """登出。可选 Body 传入 refresh_token 以吊销该令牌。"""
    token = body.refresh_token if body else None
    await service.logout(token)
    return {}
