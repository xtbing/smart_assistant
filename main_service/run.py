"""main_service 启动入口。

阶段0：仅提供一个可运行的 FastAPI 应用 + /health 健康检查。
后续阶段在此基础上加入鉴权、会话、文档、聊天等路由。
"""
from __future__ import annotations

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import Settings
from utils.logger import setup_logger

logger = setup_logger(__name__)

app = FastAPI(title="Smart Assistant - Main Service", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
@app.get("/api/health")
def health():
    return {"status": "ok", "service": "main_service"}


if __name__ == "__main__":
    logger.info("Starting main_service on %s:%s", Settings.HOST, Settings.PORT)
    uvicorn.run(app, host=Settings.HOST, port=Settings.PORT, reload=False)