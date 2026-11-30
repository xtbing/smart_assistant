"""Pydantic 请求/响应模型。"""
from __future__ import annotations

from pydantic import BaseModel


# ---------- 用户 ----------
class RegisterRequest(BaseModel):
    username: str
    password: str
    full_name: str = ""


class LoginRequest(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    full_name: str
    role: str

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- 聊天 ----------
class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None