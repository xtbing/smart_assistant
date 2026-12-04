"""文档路由：上传 / 列表 / 分块 / 删除 / 重置，转发到 rag_api_service。"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.services.auth_service import get_current_user
from app.services.rag_api_service import RAGApiService
from models import UserModel

router = APIRouter()
svc = RAGApiService()


@router.post("/upload")
async def upload_docs(
    files: list[UploadFile] = File(...),
    chunk_size: Optional[int] = Form(None),
    chunk_overlap: Optional[int] = Form(None),
    _user: UserModel = Depends(get_current_user),
):
    payload = [(f.filename or "unnamed", await f.read()) for f in files]
    try:
        return await svc.upload(payload, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/documents")
async def list_docs(_user: UserModel = Depends(get_current_user)):
    try:
        docs = await svc.list_documents()
        return {"documents": docs}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/chunks/{doc_id:path}")
async def get_chunks(doc_id: str, page: int = 1, page_size: int = 10, _user: UserModel = Depends(get_current_user)):
    try:
        return await svc.get_chunks(doc_id, page=page, page_size=page_size)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.delete("/documents/{doc_id:path}")
async def delete_doc(doc_id: str, _user: UserModel = Depends(get_current_user)):
    try:
        return await svc.delete_document(doc_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post("/reset")
async def reset_system(_user: UserModel = Depends(get_current_user)):
    try:
        return await svc.reset()
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))