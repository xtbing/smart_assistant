"""main_service 启动入口。

阶段1：完成 MVP 纯对话链路。
- lifespan：建表 + 创建默认管理员 root/admin123
- 路由：/users/* 鉴权、/api/chat 聊天
"""
from __future__ import annotations

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import chat, conversations, documents, users
from app.services.auth_service import get_password_hash
from config.settings import Settings
from db import Base, engine, SessionLocal
from models import UserModel
from utils.logger import setup_logger

logger = setup_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 建表 + 创建默认管理员 root/admin123
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        root = db.query(UserModel).filter(UserModel.username == "root").first()
        if root is None:
            db.add(
                UserModel(
                    username="root",
                    full_name="Administrator",
                    email="admin@example.com",
                    hashed_password=get_password_hash("admin123"),
                    disabled=False,
                    role="admin",
                )
            )
            db.commit()
            logger.info("created default admin root/admin123")
    finally:
        db.close()
    yield


app = FastAPI(title="Smart Assistant - Main Service", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(chat.router, prefix="/api", tags=["chat"])
app.include_router(documents.router, prefix="/api/docs", tags=["docs"])
app.include_router(conversations.router, prefix="/api/conversations", tags=["conversations"])


@app.get("/health")
@app.get("/api/health")
def health():
    return {"status": "ok", "service": "main_service"}


if __name__ == "__main__":
    logger.info("Starting main_service on %s:%s", Settings.HOST, Settings.PORT)
    uvicorn.run(app, host=Settings.HOST, port=Settings.PORT, reload=False)