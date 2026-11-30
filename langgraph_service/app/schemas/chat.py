"""聊天接口请求/响应模型。"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class ChatRequest(BaseModel):
    """单轮对话请求。

    thread_id: 会话 ID，main_service 用 uuid5(username) 映射为确定性 ID，
               保证同一用户的多轮对话落在同一 checkpointer 线程上。
    message:   用户输入。
    """
    thread_id: Optional[str] = None
    message: str