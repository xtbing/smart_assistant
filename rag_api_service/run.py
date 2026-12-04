"""rag_api_service 启动入口。

阶段2：提供 REST API（上传/文档列表/chunks/删除/reset/query）+ /health。
"""
from __future__ import annotations

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import Settings
from rest_api import router as docs_router
from utils.logger import setup_logger

logger = setup_logger(__name__)

app = FastAPI(title="Smart Assistant - RAG API Service", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(docs_router, prefix="/api/docs", tags=["docs"])


@app.get("/health")
@app.get("/api/health")
def health():
    return {"status": "ok", "service": "rag_api_service"}


if __name__ == "__main__":
    logger.info("Starting rag_api_service on %s:%s", Settings.HOST, Settings.PORT)
    uvicorn.run(app, host=Settings.HOST, port=Settings.PORT, reload=False)