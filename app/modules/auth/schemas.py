"""Auth 请求/响应模型，符合 api-spec §二."""

from __future__ import annotations

from pydantic import BaseModel, Field


# ---------- 发送验证码 ----------


class SendCodeRequest(BaseModel):
    phone: str = Field(..., description="手机号 E.164，如 +8613800138000")


class SendCodeResponse(BaseModel):
    expires_in: int = Field(..., description="验证码有效秒数，如 300")


# ---------- 手机号登录 ----------


class LoginRequest(BaseModel):
    phone: str = Field(..., description="手机号 E.164")
    code: str = Field(..., description="验证码")


class UserPublic(BaseModel):
    id: str
    display_name: str | None = None
    avatar_url: str | None = None
    phone: str | None = None
    accessibility_mode: bool = False

    class Config:
        from_attributes = True


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: UserPublic


# ---------- 刷新 Token ----------


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., description="刷新令牌")


# ---------- 登出 ----------


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(None, description="可选，传入则吊销该 refresh_token")
