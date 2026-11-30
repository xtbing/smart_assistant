"""全局配置。

mcp_service 是纯 HTTP 代理，不包含任何 RAG 代码。
从根目录 .env 加载配置。
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


class Settings:
    # 服务
    HOST: str = os.getenv("MCP_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("MCP_PORT", "8010"))

    # 下游 RAG 服务
    RAG_API_URL: str = os.getenv("RAG_API_URL", "http://127.0.0.1:8011/api/docs")


Settings = Settings()