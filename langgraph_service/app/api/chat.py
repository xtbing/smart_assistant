"""聊天 API。

阶段1：
- POST /api/chat         非流式对话
- POST /api/chat/stream  SSE 流式对话
两者都通过 MemorySaver checkpointer 保存多轮上下文。
"""
from __future__ import annotations

import json
import uuid

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage

from app.schemas.chat import ChatRequest
from config.settings import Settings
from my_agent.agent import graph
from utils.logger import setup_logger

logger = setup_logger(__name__)

router = APIRouter()


def _resolve_thread_id(thread_id: str | None) -> str:
    """缺省时生成一个随机 thread_id。"""
    return thread_id or uuid.uuid4().hex


def _invoke(message: str, thread_id: str) -> str:
    """调用图，输入用户消息，返回 AI 回答文本。"""
    config = {"configurable": {"thread_id": thread_id}}
    # 将用户消息作为 HumanMessage 追加进线程状态
    result = graph.invoke(
        {"messages": [HumanMessage(content=message)]},
        config=config,
    )
    # result["messages"] 最后一条是本次 AI 回答
    last = result["messages"][-1]
    return last.content if isinstance(last, AIMessage) else str(last)


@router.post("/chat")
def chat(req: ChatRequest):
    thread_id = _resolve_thread_id(req.thread_id)
    try:
        answer = _invoke(req.message, thread_id)
        return {"thread_id": thread_id, "answer": answer}
    except Exception as e:
        logger.exception("chat failed")
        return {"thread_id": thread_id, "error": str(e)}


@router.post("/chat/stream")
def chat_stream(req: ChatRequest):
    thread_id = _resolve_thread_id(req.thread_id)

    async def gen():
        config = {"configurable": {"thread_id": thread_id}}
        # 流式：先发用户消息，再流式生成 AI 回答
        yield f"data: {json.dumps({'type': 'thread_id', 'thread_id': thread_id})}\n\n"
        try:
            for chunk in graph.stream(
                {"messages": [HumanMessage(content=req.message)]},
                config=config,
                stream_mode="messages",
            ):
                # chunk 结构：(message_chunk, metadata)
                msg = chunk[0]
                if msg and getattr(msg, "content", None):
                    yield f"data: {json.dumps({'type': 'delta', 'content': msg.content})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            logger.exception("stream failed")
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )