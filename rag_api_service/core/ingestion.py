"""文档摄取管线。

流程：解析文档 -> 分块 -> embedding -> 写入 ChromaDB -> 构建 BM25。
文档会保存到 file/documents/ 以便跨重启持久化。
"""
from __future__ import annotations

import os
import shutil
import uuid
from pathlib import Path
from typing import Any

from llama_index.core import Document, Settings, VectorStoreIndex
from llama_index.core.node_parser import SimpleNodeParser
from llama_index.core.schema import TextNode
from llama_index.vector_stores.chroma import ChromaVectorStore

import chromadb

from config.settings import Settings as AppSettings
from core import redis_store
from core.embeddings import get_embed_model
from core.pdf_parser import is_supported, parse_document
from utils.logger import setup_logger

logger = setup_logger(__name__)


class DocumentIngestionPipeline:
    """管理文档摄取、持久化与索引构建。"""

    def __init__(self) -> None:
        self._chroma_client: Any = None
        self._collection: Any = None
        self.index: VectorStoreIndex | None = None
        self.nodes: list[TextNode] = []
        # 元数据：doc_id -> {filename, file_path}
        self.doc_meta: dict[str, dict] = {}

        # 设置全局 embedding
        Settings.embed_model = get_embed_model()

    # ---------- ChromaDB 基础设施 ----------
    def _ensure_chroma(self):
        if self._collection is not None:
            return
        self._chroma_client = chromadb.PersistentClient(
            path=str(AppSettings.CHROMA_DIR)
        )
        self._collection = self._chroma_client.get_or_create_collection(
            name="knowledge_base"
        )

    # ---------- 文档收集 ----------
    def collect_document_files(self) -> list[Path]:
        """扫描 documents 目录，返回所有受支持的文件。"""
        docs_dir = AppSettings.DOCUMENTS_DIR
        docs_dir.mkdir(parents=True, exist_ok=True)
        return [p for p in docs_dir.iterdir() if p.is_file() and is_supported(p.name)]

    # ---------- 摄取 ----------
    def ingest_documents(
        self, file_paths: list[str], chunk_size: int | None = None, chunk_overlap: int | None = None
    ) -> tuple[str, str, list[TextNode]]:
        """摄取文件：保存到 documents 目录并重建索引。

        返回 (status, message, nodes)。
        """
        if not file_paths:
            return "error", "未提供文件", []

        saved: list[Path] = []
        for fp in file_paths:
            src = Path(fp)
            if not src.exists() or not is_supported(src.name):
                logger.warning("跳过不支持或不存在的文件: %s", fp)
                continue
            # 保存到 documents 目录（文件名可能冲突，加 uuid 前缀避免覆盖）
            dest_name = f"{uuid.uuid4().hex[:8]}_{src.name}"
            dest = AppSettings.DOCUMENTS_DIR / dest_name
            shutil.copyfile(src, dest)
            saved.append(dest)
            self.doc_meta[dest_name] = {
                "filename": src.name,
                "file_path": str(dest),
            }

        if not saved:
            return "error", "没有可处理的支持文件", []

        # 解析 + 分块 + 构建索引
        try:
            self._build_index(saved, chunk_size, chunk_overlap)
            # 注册到 Redis 文档注册表（失败不影响主流程）
            for dest in saved:
                meta = self.doc_meta.get(dest.name, {})
                try:
                    redis_store.register_document(
                        dest.name,
                        {
                            "doc_id": dest.name,
                            "filename": meta.get("filename", dest.name),
                            "file_path": str(dest),
                            "size": dest.stat().st_size,
                        },
                    )
                except Exception as e:
                    logger.warning("Redis 注册文档失败: %s", e)
            total = len(self.nodes)
            names = ", ".join(m["filename"] for m in self.doc_meta.values())
            return "success", f"处理完成，共 {total} 个分块。文档: {names}", self.nodes
        except Exception as e:
            logger.exception("索引构建失败")
            return "error", f"索引构建失败: {e}", []

    def _build_index(self, files: list[Path], chunk_size, chunk_overlap) -> None:
        """解析所有文件 -> 合并节点 -> 建索引。"""
        size = chunk_size or AppSettings.CHUNK_SIZE
        overlap = chunk_overlap or AppSettings.CHUNK_OVERLAP
        all_nodes: list[TextNode] = []

        for fp in files:
            text = parse_document(fp)
            if not text or not text.strip():
                continue
            meta = {"file_name": self.doc_meta.get(fp.name, {}).get("filename", fp.name)}
            # 手写分块，避免 LlamaIndex 内部依赖 nltk punkt（在新版 nltk 上有权限问题）
            chunks = self._split_text(text, size, overlap)
            for c in chunks:
                if not c or not c.strip():
                    continue
                all_nodes.append(TextNode(text=c, metadata=dict(meta)))

        if not all_nodes:
            raise ValueError("文档内容为空，无法建立索引")

        self._ensure_chroma()
        # 清空并重建 collection，避免残留
        self._chroma_client.delete_collection(self._collection.name)
        self._collection = self._chroma_client.get_or_create_collection(
            name="knowledge_base"
        )
        vector_store = ChromaVectorStore(chroma_collection=self._collection)
        self.index = VectorStoreIndex(all_nodes, vector_store=vector_store)
        self.nodes = all_nodes

    @staticmethod
    def _split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
        """按字符数简单分块，带重叠。避免依赖 LlamaIndex/nltk 分词。"""
        step = max(chunk_size - overlap, 1)
        return [text[i:i + chunk_size] for i in range(0, len(text), step)]

    # ---------- 文档列表 ----------
    def list_documents(self) -> list[dict]:
        # 优先从 Redis 文档注册表读取
        try:
            docs = redis_store.list_documents()
            if docs:
                return docs
        except Exception as e:
            logger.warning("Redis 读取失败，回退到目录扫描: %s", e)
        # 兜底：扫描 documents 目录，并把结果回填 Redis
        docs_dir = AppSettings.DOCUMENTS_DIR
        docs_dir.mkdir(parents=True, exist_ok=True)
        result = []
        for p in docs_dir.iterdir():
            if p.is_file() and is_supported(p.name):
                meta = {
                    "doc_id": p.name,
                    "filename": self.doc_meta.get(p.name, {}).get("filename", p.name),
                    "file_path": str(p),
                    "size": p.stat().st_size,
                }
                result.append(meta)
                try:
                    redis_store.register_document(p.name, meta)
                except Exception:
                    pass
        return result

    # ---------- 删除 ----------
    def delete_document(self, doc_id: str) -> dict:
        """按文件名删除文档并重建索引。"""
        docs_dir = AppSettings.DOCUMENTS_DIR
        target = docs_dir / doc_id
        if not target.exists():
            return {"status": "error", "message": "文档不存在"}
        target.unlink()
        self.doc_meta.pop(doc_id, None)
        # 从 Redis 注册表移除
        try:
            redis_store.remove_document(doc_id)
        except Exception as e:
            logger.warning("Redis 移除文档失败: %s", e)
        # 重建索引
        remaining = self.collect_document_files()
        if remaining:
            self._build_index(remaining, None, None)
        else:
            self._clear_index()
        return {"status": "success", "message": "文档已删除"}

    def _clear_index(self) -> None:
        if self._chroma_client is not None and self._collection is not None:
            try:
                self._chroma_client.delete_collection(self._collection.name)
                self._collection = None
            except Exception:
                pass
        self.index = None
        self.nodes = []

    def reset(self) -> None:
        """清空 documents、chroma、bm25。"""
        for d in (AppSettings.DOCUMENTS_DIR, AppSettings.CHROMA_DIR, AppSettings.BM25_DIR):
            if d.exists():
                shutil.rmtree(d)
            d.mkdir(parents=True, exist_ok=True)
        # 连同 PersistentClient 一起置空：目录被 rmtree 重建后，
        # 旧的 client 句柄已失效，下次 _ensure_chroma 会干净地重建。
        self._chroma_client = None
        self._collection = None
        self.index = None
        self.nodes = []
        self.doc_meta = {}
        # 清空 Redis 文档注册表
        try:
            redis_store.clear()
        except Exception as e:
            logger.warning("Redis 清空失败: %s", e)
        logger.info("RAG 系统已重置")