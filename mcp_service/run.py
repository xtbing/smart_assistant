"""mcp_service 启动入口。

提供 /health 健康检查，并把 FastMCP (query_rag) 挂载到 /mcp。
"""
from __future__ import annotations

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import Settings
from mcp_server import mcp
from utils.logger import setup_logger

logger = setup_logger(__name__)

app = FastAPI(title="Smart Assistant - MCP Service", version="0.1.0")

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
    return {"status": "ok", "service": "mcp_service"}


# 把 FastMCP 挂载到 FastAPI app（默认路径 /mcp）
mcp.from_fastapi(app)


if __name__ == "__main__":
    logger.info("Starting mcp_service on %s:%s", Settings.HOST, Settings.PORT)
    uvicorn.run(app, host=Settings.HOST, port=Settings.PORT, reload=False)