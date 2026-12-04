"""聊天接口请求/响应模型。"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class ChatRequest(BaseModel):
    """单轮对话请求。

    thread_id: 会话 ID（会话级，决定 checkpointer 线程隔离）
    user_id:   用户 ID（用户级，决定长期记忆命名空间隔离）
    message:   用户输入。
    """
    thread_id: Optional[str] = None
    user_id: Optional[str] = None
    message: str


class ResumeRequest(BaseModel):
    """恢复 interrupt（写作大纲确认）请求。"""
    thread_id: str
    user_id: Optional[str] = None
    message: str = ""