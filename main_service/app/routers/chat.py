"""聊天路由。

阶段1：
- POST /api/chat         非流式
- POST /api/chat/stream  流式（SSE）

线程隔离：把用户名用 uuid5 映射为确定性 thread_id，保证同一用户
多轮对话落在同一个 LangGraph 线程上。
"""
from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.schemas import ChatRequest
from app.services.auth_service import get_current_user
from app.services.custom_langgraph_service import CustomLangGraphService
from db import get_db
from models import ConversationModel, UserModel

router = APIRouter()

langgraph_svc = CustomLangGraphService()


def _upsert_conversation(
    db: Session, username: str, conversation_id: str | None, first_message: str
) -> None:
    """首次发消息时自动创建会话记录；已有会话则刷新更新时间。

    仅当前端传了 conversation_id 时才记录（空则用 default 线程，不建记录）。
    """
    if not conversation_id:
        return
    row = (
        db.query(ConversationModel)
        .filter(
            ConversationModel.conversation_id == conversation_id,
            ConversationModel.username == username,
        )
        .first()
    )
    title = (first_message or "新对话").strip()[:20] or "新对话"
    if row is None:
        db.add(
            ConversationModel(
                username=username, conversation_id=conversation_id, title=title
            )
        )
    else:
        row.updated_at = datetime.utcnow()
        if row.title in ("新对话", ""):
            row.title = title
    db.commit()


def _thread_id_for(username: str, conversation_id: str | None) -> str:
    """用户名 + 会话ID 映射为确定性 UUID。

    同一用户名同一会话 => 同一 thread_id => 共享上下文；
    不同会话 => 不同 thread_id => 相互隔离。
    """
    seed = f"{username}:{conversation_id or 'default'}"
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, seed))


def _user_id_for(username: str) -> str:
    """用户名映射为用户级确定性 UUID（长期记忆跨会话共享）。"""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"user:{username}"))


@router.post("/chat")
async def chat(
    req: ChatRequest,
    _user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    thread_id = _thread_id_for(_user.username, req.conversation_id)
    user_id = _user_id_for(_user.username)
    _upsert_conversation(db, _user.username, req.conversation_id, req.message)
    result = await langgraph_svc.chat(thread_id, req.message, user_id)
    if result.get("error"):
        raise HTTPException(status_code=502, detail=result["error"])
    return {
        "thread_id": thread_id,
        "answer": result.get("answer", ""),
        "interrupted": result.get("interrupted", False),
    }


@router.post("/chat/stream")
async def chat_stream(
    req: ChatRequest,
    _user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    thread_id = _thread_id_for(_user.username, req.conversation_id)
    user_id = _user_id_for(_user.username)
    _upsert_conversation(db, _user.username, req.conversation_id, req.message)

    async def gen():
        async for line in langgraph_svc.chat_stream(thread_id, req.message, user_id):
            yield line + "\n"

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/chat/resume")
async def chat_resume(
    req: ChatRequest,
    _user: UserModel = Depends(get_current_user),
):
    """恢复 interrupt（写作大纲确认）。"""
    thread_id = _thread_id_for(_user.username, req.conversation_id)
    user_id = _user_id_for(_user.username)
    result = await langgraph_svc.resume(thread_id, req.message, user_id)
    if result.get("error"):
        raise HTTPException(status_code=502, detail=result["error"])
    return {
        "thread_id": thread_id,
        "answer": result.get("answer", ""),
        "interrupted": result.get("interrupted", False),
    }