"""rag_api_service REST API。

阶段2：
- POST /api/docs/upload          上传文件
- GET  /api/docs/documents        文档列表
- GET  /api/docs/chunks/{doc_id}  文档分块详情
- DELETE /api/docs/documents/{doc_id} 删除文档
- POST /api/docs/reset            重置系统
- POST /api/docs/query            知识库问答
- GET/PUT /api/docs/config/chunk  分块配置
"""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from config.settings import Settings
from utils.logger import setup_logger

logger = setup_logger(__name__)

router = APIRouter()

svc: Any = None


class QueryRequest(BaseModel):
    query: str


class ChunkConfigRequest(BaseModel):
    chunk_size: int
    chunk_overlap: int


def init_rag_service():
    global svc
    if svc is not None:
        return
    from core.application import RAGApplication

    class RAGApiService:
        def __init__(self):
            self.app = RAGApplication()

        def upload_files(
            self, files: list[tuple[str, bytes]],
            chunk_size: Optional[int] = None,
            chunk_overlap: Optional[int] = None,
        ) -> dict[str, Any]:
            tmpdir = tempfile.mkdtemp(prefix="rag_upload_")
            paths: list[str] = []
            names: list[str] = []
            try:
                for name, content in files:
                    p = Path(tmpdir) / name
                    p.write_bytes(content)
                    paths.append(str(p))
                    names.append(name)
                status, message = self.app.upload_and_process_files(
                    paths, chunk_size=chunk_size, chunk_overlap=chunk_overlap
                )
                return {
                    "status": status,
                    "message": message,
                    "processed_files": names,
                }
            except Exception as e:
                logger.exception("上传失败")
                return {"status": "error", "message": str(e), "processed_files": []}

        def list_documents(self) -> list[dict]:
            return self.app.doc_manager.get_all_document_names()

        def get_document_chunks(self, doc_id: str, page: int, page_size: int) -> dict:
            return self.app.doc_manager.get_document_chunks(doc_id, page, page_size)

        def delete_document(self, doc_id: str) -> dict:
            return self.app.doc_manager.delete_document(doc_id)

        def reset(self) -> dict[str, str]:
            self.app.reset()
            return {"status": "success", "message": "系统已重置"}

        async def query(self, query: str) -> dict:
            answer, sources = await self.app.query_documents(
                query=query, knowledge_bool=True
            )
            return {"answer": answer, "sources": sources}

    svc = RAGApiService()


@router.post("/upload")
async def upload_docs(
    files: list[UploadFile] = File(...),
    chunk_size: Optional[int] = Form(None),
    chunk_overlap: Optional[int] = Form(None),
):
    init_rag_service()
    payload = [(f.filename or "unnamed", await f.read()) for f in files]
    return svc.upload_files(payload, chunk_size=chunk_size, chunk_overlap=chunk_overlap)


@router.get("/documents")
async def list_docs():
    init_rag_service()
    return {"documents": svc.list_documents()}


@router.get("/chunks/{doc_id:path}")
async def get_chunks(doc_id: str, page: int = 1, page_size: int = 10):
    init_rag_service()
    return svc.get_document_chunks(doc_id, page, page_size)


@router.delete("/documents/{doc_id:path}")
async def delete_doc(doc_id: str):
    init_rag_service()
    return svc.delete_document(doc_id)


@router.get("/config/chunk")
async def get_chunk_config():
    return {
        "chunk_size": Settings.CHUNK_SIZE,
        "chunk_overlap": Settings.CHUNK_OVERLAP,
    }


@router.put("/config/chunk")
async def update_chunk_config(req: ChunkConfigRequest):
    if req.chunk_size < 50 or req.chunk_size > 4000:
        raise HTTPException(status_code=400, detail="chunk_size 范围: 50-4000")
    if req.chunk_overlap < 0 or req.chunk_overlap >= req.chunk_size:
        raise HTTPException(status_code=400, detail="chunk_overlap 必须 >= 0 且 < chunk_size")
    Settings.CHUNK_SIZE = req.chunk_size
    Settings.CHUNK_OVERLAP = req.chunk_overlap
    return {"status": "success", "chunk_size": Settings.CHUNK_SIZE, "chunk_overlap": Settings.CHUNK_OVERLAP}


@router.post("/reset")
async def reset_system():
    init_rag_service()
    return svc.reset()


@router.post("/query")
async def query_docs(req: QueryRequest):
    init_rag_service()
    logger.info("收到 /query 请求: %r", req.query)
    data = await svc.query(req.query)
    logger.info(
        "/query 响应: answer 长度=%d 字符, sources 数量=%d",
        len(data.get("answer", "")),
        len(data.get("sources", [])),
    )
    return data