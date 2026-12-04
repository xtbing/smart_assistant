"""调用 rag_api_service 的 HTTP 客户端。"""
from __future__ import annotations

from typing import Any

import httpx

from config.settings import Settings


class RAGApiService:
    """封装对 rag_api_service REST 接口的调用。"""

    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or Settings.RAG_API_URL).rstrip("/")

    async def upload(self, files: list[tuple[str, bytes]], chunk_size=None, chunk_overlap=None) -> dict:
        """上传文档，返回 {status, message, processed_files}。"""
        data = {}
        if chunk_size is not None:
            data["chunk_size"] = str(chunk_size)
        if chunk_overlap is not None:
            data["chunk_overlap"] = str(chunk_overlap)
        file_parts = [("files", (name, content, "application/octet-stream")) for name, content in files]
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(f"{self.base_url}/upload", files=file_parts, data=data)
            resp.raise_for_status()
            return resp.json()

    async def list_documents(self) -> list[dict]:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(f"{self.base_url}/documents")
            resp.raise_for_status()
            data = resp.json()
            return data.get("documents", [])

    async def get_chunks(self, doc_id: str, page: int = 1, page_size: int = 10) -> dict:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(f"{self.base_url}/chunks/{doc_id}", params={"page": page, "page_size": page_size})
            resp.raise_for_status()
            return resp.json()

    async def delete_document(self, doc_id: str) -> dict:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.delete(f"{self.base_url}/documents/{doc_id}")
            resp.raise_for_status()
            return resp.json()

    async def reset(self) -> dict:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(f"{self.base_url}/reset")
            resp.raise_for_status()
            return resp.json()