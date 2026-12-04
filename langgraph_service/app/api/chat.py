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
from langgraph.types import Command

from app.schemas.chat import ChatRequest, ResumeRequest
from config.settings import Settings
from my_agent.agent import graph
from utils.logger import setup_logger

logger = setup_logger(__name__)

router = APIRouter()


def _resolve_thread_id(thread_id: str | None) -> str:
    """缺省时生成一个随机 thread_id。"""
    return thread_id or uuid.uuid4().hex


def _invoke(message: str, thread_id: str, user_id: str | None = None):
    """调用图，输入用户消息。

    返回 (answer, interrupted)：若图停在 interrupt（写作大纲确认）则 interrupted=True。
    """
    config = {
        "configurable": {
            "thread_id": thread_id,
            # 长期记忆按 user_id 隔离；缺省用 thread_id 兜底
            "user_id": user_id or thread_id,
        }
    }
    result = graph.invoke(
        {"messages": [HumanMessage(content=message)]},
        config=config,
    )
    # 检测 interrupt（写作大纲确认点）
    interrupts = result.get("__interrupt__") if isinstance(result, dict) else None
    if interrupts:
        # interrupt payload 里带着大纲文本（写作子图 outline 节点传入）
        payload = interrupts[0].value if hasattr(interrupts[0], "value") else interrupts[0]
        return payload, True
    last = result.get("messages", [])[-1] if result.get("messages") else None
    return (
        (last.content if isinstance(last, AIMessage) else str(last)) if last else "",
        False,
    )


@router.post("/chat")
def chat(req: ChatRequest):
    thread_id = _resolve_thread_id(req.thread_id)
    try:
        answer, interrupted = _invoke(req.message, thread_id, req.user_id)
        return {
            "thread_id": thread_id,
            "answer": answer,
            "interrupted": interrupted,
        }
    except Exception as e:
        logger.exception("chat failed")
        return {"thread_id": thread_id, "error": str(e)}


@router.post("/chat/stream")
def chat_stream(req: ChatRequest):
    thread_id = _resolve_thread_id(req.thread_id)
    # 只有这些节点产出的 LLM 消息才是真正面向用户的回答；
    # intent_router 等节点只是内部判断，其 token 不应流出。
    ANSWER_NODES = {"chat_agent", "knowledge_agent", "fallback_search", "format_output"}

    async def gen():
        config = {
            "configurable": {
                "thread_id": thread_id,
                "user_id": req.user_id or thread_id,
            }
        }
        yield f"data: {json.dumps({'type': 'thread_id', 'thread_id': thread_id})}\n\n"
        try:
            for chunk in graph.stream(
                {"messages": [HumanMessage(content=req.message)]},
                config=config,
                stream_mode="messages",
            ):
                msg = chunk[0]
                meta = chunk[1] if len(chunk) > 1 else {}
                node = meta.get("langgraph_node", "")
                content = getattr(msg, "content", None)
                # 只发真正回答节点的 delta
                if node in ANSWER_NODES and content:
                    yield f"data: {json.dumps({'type': 'delta', 'content': content})}\n\n"

            # 迭代结束：检查图是否停在 interrupt（写作大纲确认点）
            state = graph.get_state(config)
            if state and state.next and state.interrupts:
                # interrupt payload（大纲）在 state.interrupts[0].value
                interrupts = state.interrupts
                first = interrupts[0]
                outline = getattr(first, "value", None)
                if not isinstance(outline, str):
                    # value 可能直接是 dict/其他，尝试提取
                    outline = str(outline) if outline else ""
                yield f"data: {json.dumps({'type': 'interrupt', 'outline': outline, 'next': list(state.next)})}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            logger.exception("stream failed")
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/chat/resume")
def chat_resume(req: ResumeRequest):
    """恢复 interrupt（写作大纲确认后继续写正文）。

    用 Command(resume=...) 把用户反馈传给 interrupt，图从暂停处继续。
    """
    config = {
        "configurable": {
            "thread_id": req.thread_id,
            "user_id": req.user_id or req.thread_id,
        }
    }
    try:
        # Command(resume=...) 恢复被 interrupt 暂停的图
        result = graph.invoke(Command(resume=req.message), config=config)
        last = result.get("messages", [])[-1] if result.get("messages") else None
        answer = last.content if isinstance(last, AIMessage) else str(last or "")
        # 若再次 interrupt（多轮确认），标记 pending
        pending = "__interrupt__" in result if isinstance(result, dict) else False
        return {
            "thread_id": req.thread_id,
            "answer": answer,
            "interrupted": pending,
        }
    except Exception as e:
        logger.exception("resume failed")
        return {"thread_id": req.thread_id, "error": str(e)}


@router.get("/chat/history")
def chat_history(thread_id: str):
    """获取某会话（thread）的消息历史。"""
    config = {"configurable": {"thread_id": thread_id}}
    try:
        state = graph.get_state(config)
        msgs = state.values.get("messages", []) if state and state.values else []
    except Exception:
        msgs = []
    out = []
    for m in msgs:
        mtype = getattr(m, "type", "")
        if mtype == "human":
            out.append({"role": "user", "content": m.content})
        elif mtype == "ai":
            content = m.content or ""
            # 跳过纯工具调用的空 AI 消息
            if content:
                out.append({"role": "assistant", "content": content})
    return {"thread_id": thread_id, "messages": out}


@router.delete("/chat/history/{thread_id}")
def delete_history(thread_id: str):
    """删除某会话（thread）的检查点状态。"""
    try:
        graph.checkpointer.delete_thread(thread_id)
    except Exception as e:
        logger.exception("delete thread failed")
        return {"status": "error", "message": str(e)}
    return {"status": "success", "thread_id": thread_id}