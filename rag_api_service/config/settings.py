"""全局配置。

rag_api_service 拥有完整 RAG 核心，自身管理数据目录（file/）。
从根目录 .env 加载配置。
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
# 本服务数据目录
SERVICE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = SERVICE_DIR / "file"

load_dotenv(BASE_DIR / ".env")


class Settings:
    # 服务
    HOST: str = os.getenv("RAG_API_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("RAG_API_PORT", "8011"))

    # 数据目录
    DATA_DIR: Path = DATA_DIR
    CHROMA_DIR: Path = DATA_DIR / "chroma_db"
    BM25_DIR: Path = DATA_DIR / "storage_bm25"
    DOCUMENTS_DIR: Path = DATA_DIR / "documents"
    IMAGE_DIR: Path = DATA_DIR / "image"
    STORAGE_DIR: Path = DATA_DIR / "storage"
    LOGS_DIR: Path = DATA_DIR / "logs"

    # Redis
    REDIS_HOST: str = os.getenv("REDIS_HOST", "127.0.0.1")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")

    # 模型 API（embedding 回退 + LLM 生成回答）
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
    DASHSCOPE_BASE_URL: str = os.getenv(
        "DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    DASHSCOPE_MODEL: str = os.getenv("DASHSCOPE_MODEL", "qwen-turbo")

    # RAG 参数
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "512"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "50"))
    SIMILARITY_TOP_K: int = int(os.getenv("SIMILARITY_TOP_K", "5"))
    RERANK_TOP_K: int = int(os.getenv("RERANK_TOP_K", "3"))
    EMBEDDING_MODEL_PATH: str = os.getenv("EMBEDDING_MODEL_PATH", "")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-v1")
    RERANK_MODEL_PATH: str = os.getenv("RERANK_MODEL_PATH", "")

    def ensure_dirs(self) -> None:
        for d in (
            self.CHROMA_DIR,
            self.BM25_DIR,
            self.DOCUMENTS_DIR,
            self.IMAGE_DIR,
            self.STORAGE_DIR,
            self.LOGS_DIR,
        ):
            d.mkdir(parents=True, exist_ok=True)


Settings = Settings()
Settings.ensure_dirs()