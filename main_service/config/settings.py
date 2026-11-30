"""全局配置。

所有环境变量从项目根目录 .env 加载（python-dotenv 在 import 时自动加载）。
各服务使用同一份根目录 .env，保证跨服务配置一致。
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录：main_service/ 的上一级（E:/ai_claude/smart_assistant）
BASE_DIR = Path(__file__).resolve().parents[2]
# 加载根目录 .env
load_dotenv(BASE_DIR / ".env")


class Settings:
    """main_service 配置项。"""

    # 服务
    HOST: str = os.getenv("MAIN_API_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("MAIN_API_PORT", "8000"))

    # 模型
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
    DASHSCOPE_BASE_URL: str = os.getenv(
        "DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    DASHSCOPE_MODEL: str = os.getenv("DASHSCOPE_MODEL", "qwen-turbo")

    # 数据库
    POSTGRES_URL: str = os.getenv(
        "POSTGRES_URL",
        "postgresql+psycopg://postgres:123456@127.0.0.1:5432/langgraph_agents",
    )

    # JWT
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "your-super-secret-key-change-me")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))

    # 下游服务地址
    RAG_API_URL: str = os.getenv("RAG_API_URL", "http://127.0.0.1:8011/api/docs")
    LANGGRAPH_API_URL: str = os.getenv("LANGGRAPH_API_URL", "http://127.0.0.1:2024")


Settings = Settings()