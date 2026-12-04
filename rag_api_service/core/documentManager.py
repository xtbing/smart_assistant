"""文档管理：列表、分块详情、删除。"""
from __future__ import annotations

from config.settings import Settings as AppSettings
from core.ingestion import DocumentIngestionPipeline
from utils.logger import setup_logger

logger = setup_logger(__name__)


class DocumentManager:
    """薄封装：把摄取管线的文档管理能力暴露给 REST 层。"""

    def __init__(self, pipeline: DocumentIngestionPipeline | None = None) -> None:
        self.pipeline = pipeline or DocumentIngestionPipeline()

    def get_all_document_names(self) -> list[dict]:
        return self.pipeline.list_documents()

    def get_document_chunks(self, doc_id: str, page: int = 1, page_size: int = 10) -> dict:
        """按文档返回分块（分页）。"""
        doc_id = doc_id.lstrip("/")
        # 匹配节点中 file_name 或 doc 主键
        matches = [
            n for n in self.pipeline.nodes
            if n.metadata.get("file_name") == doc_id
            or n.node_id == doc_id
        ]
        total = len(matches)
        start = (page - 1) * page_size
        chunks = [
            {"id": n.node_id, "text": n.get_content(), "metadata": n.metadata}
            for n in matches[start:start + page_size]
        ]
        return {"doc_id": doc_id, "total": total, "chunks": chunks}

    def delete_document(self, doc_id: str) -> dict:
        return self.pipeline.delete_document(doc_id.lstrip("/"))