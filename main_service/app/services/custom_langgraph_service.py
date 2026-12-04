"""调用 langgraph_service 的自定义 HTTP 客户端。"""
from __future__ import annotations

import httpx

from config.settings import Settings


class CustomLangGraphService:
    """封装对 langgraph_service /api/chat 的调用。

    阶段1：提供非流式 chat 与 SSE 流式 chat/stream 两种接口。
    线程隔离：由调用方把用户名经 uuid5 映射为确定性 thread_id 传入。
    """

    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or Settings.LANGGRAPH_API_URL).rstrip("/")

    async def chat(self, thread_id: str, message: str, user_id: str | None = None) -> dict:
        """非流式：调用 langgraph /api/chat，返回 {"thread_id","answer"}。"""
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                f"{self.base_url}/api/chat",
                json={"thread_id": thread_id, "message": message, "user_id": user_id},
            )
            resp.raise_for_status()
            return resp.json()

    async def chat_stream(self, thread_id: str, message: str, user_id: str | None = None):
        """流式：调用 langgraph /api/chat/stream，返回 SSE 响应体。"""
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/chat/stream",
                json={"thread_id": thread_id, "message": message, "user_id": user_id},
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if line:
                        yield line

    async def resume(self, thread_id: str, message: str = "", user_id: str | None = None) -> dict:
        """恢复 interrupt：调用 langgraph /api/chat/resume。"""
        async with httpx.AsyncClient(timeout=600) as client:
            resp = await client.post(
                f"{self.base_url}/api/chat/resume",
                json={"thread_id": thread_id, "message": message, "user_id": user_id},
            )
            resp.raise_for_status()
            return resp.json()

    async def get_history(self, thread_id: str) -> dict:
        """获取会话消息历史。"""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.base_url}/api/chat/history",
                params={"thread_id": thread_id},
            )
            resp.raise_for_status()
            return resp.json()

    async def delete_history(self, thread_id: str) -> dict:
        """删除会话检查点状态。"""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.delete(
                f"{self.base_url}/api/chat/history/{thread_id}"
            )
            resp.raise_for_status()
            return resp.json()