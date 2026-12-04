"""全局配置。

langgraph_service 负责多智能体编排。从根目录 .env 加载配置。
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


class Settings:
    # 服务
    HOST: str = os.getenv("LANGGRAPH_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("LANGGRAPH_PORT", "2024"))

    # 模型
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
    DASHSCOPE_BASE_URL: str = os.getenv(
        "DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    DASHSCOPE_MODEL: str = os.getenv("DASHSCOPE_MODEL", "qwen-turbo")

    # PostgreSQL（checkpointer + 长期记忆）
    POSTGRES_URL: str = os.getenv(
        "POSTGRES_URL",
        "postgresql+psycopg://postgres:123456@127.0.0.1:5432/langgraph_agents",
    )
    POSTGRES_URI_CUSTOM: str = os.getenv(
        "POSTGRES_URI_CUSTOM",
        "postgresql://postgres:123456@127.0.0.1:5432/langgraph_agents?sslmode=disable",
    )

    # 下游服务
    MCP_SERVICE_URL: str = os.getenv("MCP_SERVICE_URL", "http://127.0.0.1:8010/mcp")
    RAG_API_URL: str = os.getenv("RAG_API_URL", "http://127.0.0.1:8011/api/docs")

    # 第三方
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")


Settings = Settings()