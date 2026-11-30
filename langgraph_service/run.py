"""langgraph_service 启动入口。

阶段0：仅提供 /health 健康检查。
Windows 下需要 SelectorEventLoop（Psycopg 异步连接不支持默认 ProactorEventLoop）。
后续阶段在此加入图编译、/api/chat 等业务接口。
"""
from __future__ import annotations

import asyncio
import sys

if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import Settings
from utils.logger import setup_logger

logger = setup_logger(__name__)

app = FastAPI(title="Smart Assistant - LangGraph Service", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "langgraph_service"}


if __name__ == "__main__":
    logger.info("Starting langgraph_service on %s:%s", Settings.HOST, Settings.PORT)
    uvicorn.run(app, host=Settings.HOST, port=Settings.PORT, reload=False)