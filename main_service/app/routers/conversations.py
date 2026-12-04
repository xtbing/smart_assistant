"""会话管理路由：列表 / 新建 / 重命名 / 删除 / 历史消息。"""
from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.services.auth_service import get_current_user
from app.services.custom_langgraph_service import CustomLangGraphService
from db import get_db
from models import ConversationModel, UserModel

router = APIRouter()
lg = CustomLangGraphService()


class ConversationOut(BaseModel):
    conversation_id: str
    title: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class CreateReq(BaseModel):
    title: str = "新对话"


class RenameReq(BaseModel):
    title: str


def _thread_id_for(username: str, conversation_id: str | None) -> str:
    seed = f"{username}:{conversation_id or 'default'}"
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, seed))


@router.get("")
def list_conversations(
    user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ConversationModel)
        .filter(ConversationModel.username == user.username)
        .order_by(ConversationModel.updated_at.desc())
        .all()
    )
    return {"conversations": [ConversationOut.model_validate(r) for r in rows]}


@router.post("")
def create_conversation(
    req: CreateReq,
    user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cid = uuid.uuid4().hex
    row = ConversationModel(
        username=user.username, conversation_id=cid, title=req.title
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return ConversationOut.model_validate(row)


@router.patch("/{conversation_id}")
def rename_conversation(
    conversation_id: str,
    req: RenameReq,
    user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(ConversationModel)
        .filter(
            ConversationModel.conversation_id == conversation_id,
            ConversationModel.username == user.username,
        )
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    row.title = req.title
    db.commit()
    return {"status": "success"}


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(ConversationModel)
        .filter(
            ConversationModel.conversation_id == conversation_id,
            ConversationModel.username == user.username,
        )
        .first()
    )
    if row is not None:
        db.delete(row)
        db.commit()
    # 同步删除 langgraph 检查点线程
    tid = _thread_id_for(user.username, conversation_id)
    try:
        await lg.delete_history(tid)
    except Exception:
        pass
    return {"status": "success"}


@router.get("/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(ConversationModel)
        .filter(
            ConversationModel.conversation_id == conversation_id,
            ConversationModel.username == user.username,
        )
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    tid = _thread_id_for(user.username, conversation_id)
    try:
        data = await lg.get_history(tid)
        return {"conversation_id": conversation_id, "messages": data.get("messages", [])}
    except Exception as e:
        return {"conversation_id": conversation_id, "messages": [], "error": str(e)}