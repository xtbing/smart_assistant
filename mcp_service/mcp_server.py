"""mcp_service：纯 HTTP 代理，暴露 query_rag 一个 MCP 工具。

query_rag 通过 HTTP 调用 rag_api_service 的 /api/docs/query。
"""
from __future__ import annotations

from typing import Any

import httpx
from fastmcp import FastMCP

from config.settings import Settings

mcp = FastMCP("smart-assistant-rag")

# rag 查询接口
RAG_QUERY_URL = f"{Settings.RAG_API_URL.rstrip('/')}/query"


@mcp.tool()
def query_rag(query: str) -> dict[str, Any]:
    """知识库问答：传入问题，返回 rag_api_service 的检索+生成结果。

    返回 {answer, sources}。
    """
    payload = {"query": query}
    response = httpx.post(RAG_QUERY_URL, json=payload, timeout=120.0)
    response.raise_for_status()
    return response.json()