"""mcp_service 启动入口。

阶段0：仅提供 /health 健康检查。
后续阶段在此加入 FastMCP 服务（transport="streamable-http"）与 query_rag 工具。
"""
from __future__ import annotations

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import Settings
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
def health():
    return {"status": "ok", "service": "mcp_service"}


if __name__ == "__main__":
    logger.info("Starting mcp_service on %s:%s", Settings.HOST, Settings.PORT)
    uvicorn.run(app, host=Settings.HOST, port=Settings.PORT, reload=False)