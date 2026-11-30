"""数据库连接与会话。

阶段1：默认使用 SQLite（dev 便捷，无需外部服务）；
若配置 POSTGRES_URL 指向可用 PostgreSQL，则自动切换为 postgresql。
通过 SQLAlchemy 2.0 风格创建 engine/session。
"""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from config.settings import Settings


def _make_url() -> str:
    url = Settings.POSTGRES_URL
    # 默认配置的占位密码说明 Postgres 未就绪，回退到本地 SQLite 保证 MVP 可运行
    if "your_password" in url:
        return "sqlite:///./smart_assistant.db"
    return url


DATABASE_URL = _make_url()

# SQLite 需要 check_same_thread=False
engine_kwargs: dict = {}
if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()


def get_db():
    """FastAPI 依赖：请求级数据库会话。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()