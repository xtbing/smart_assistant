"""检索工作流。

混合检索：向量检索 (ChromaDB) + BM25 词法检索 -> 融合 -> LLM 生成回答。
"""
from __future__ import annotations

import asyncio
from typing import Any

from llama_index.core import Settings
from llama_index.core.llms import ChatMessage, MessageRole
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.core.schema import NodeWithScore
from llama_index.retrievers.bm25 import BM25Retriever

from config.settings import Settings as AppSettings
from utils.logger import setup_logger

logger = setup_logger(__name__)

RAG_SYSTEM_PROMPT = (
    "你是一个严谨的知识库问答助手。请仅根据给定的资料回答问题，不要编造。"
    "如果资料中没有相关内容，请明确说明'资料中未找到相关信息'。回答使用中文，简洁准确。\n\n"
    "参考资料：\n{context}"
)


class RAGWorkflow:
    """无状态检索工作流：查询 -> 混合检索 -> LLM 生成。"""

    def __init__(self, index, nodes: list[Any] | None = None) -> None:
        self.index = index
        self.nodes = nodes or []
        self._vector_retriever = index.as_retriever(
            similarity_top_k=AppSettings.SIMILARITY_TOP_K
        )
        self._bm25_retriever = None
        self._retriever = self._vector_retriever
        self._setup_bm25()

    def _setup_bm25(self) -> None:
        """构建 BM25 检索器，并与向量检索融合。"""
        if not self.nodes:
            return
        try:
            self._bm25_retriever = BM25Retriever.from_defaults(
                nodes=self.nodes,
                similarity_top_k=AppSettings.SIMILARITY_TOP_K,
                language="zh",
            )
            self._retriever = QueryFusionRetriever(
                retrievers=[self._vector_retriever, self._bm25_retriever],
                similarity_top_k=AppSettings.SIMILARITY_TOP_K,
                num_queries=1,
                mode="reciprocal_rerank",
            )
        except Exception as e:
            logger.warning("BM25 融合失败，回退到纯向量检索: %s", e)
            self._retriever = self._vector_retriever

    def _retrieve(self, query: str) -> list[NodeWithScore]:
        return self._retriever.retrieve(query)

    def _llm(self):
        """返回 LlamaIndex 全局 LLM（已在应用启动时设置）。"""
        return Settings.llm

    async def run(self, query: str, timeout: float = 60.0) -> dict[str, Any]:
        """执行检索 + 生成，返回 {response, sources}。"""
        nodes = self._retrieve(query)

        # 组织上下文与来源
        context_parts: list[str] = []
        sources: list[dict] = []
        for n in nodes:
            context_parts.append(n.node.get_content())
            meta = n.node.metadata or {}
            sources.append({
                "score": float(n.score) if n.score is not None else 0.0,
                "content": n.node.get_content()[:300],
                "metadata": meta,
            })

        context = "\n\n".join(context_parts) or "（无相关资料）"
        prompt = RAG_SYSTEM_PROMPT.format(context=context)

        messages = [
            ChatMessage(role=MessageRole.SYSTEM, content=prompt),
            ChatMessage(role=MessageRole.USER, content=query),
        ]

        llm = self._llm()
        if llm is None:
            # 未配置 LLM 时，直接返回检索到的片段
            logger.warning("LLM 未配置，query=%r 仅返回检索结果 (%d 条)", query, len(sources))
            return {
                "response": "（未配置 LLM，仅返回检索结果）\n\n" + context[:1000],
                "sources": sources,
            }

        # 检索阶段日志：命中条数 + 每条来源文件与分数
        logger.info(
            "query=%r 检索到 %d 条来源: %s",
            query,
            len(sources),
            [f"{(s['metadata'] or {}).get('file_name','?')}@{s['score']:.3f}" for s in sources],
        )

        try:
            resp = await asyncio.wait_for(
                llm.achat(messages=messages), timeout=timeout
            )
            logger.info("LLM 生成完成，回答长度=%d 字符", len(resp.message.content))
            return {"response": resp.message.content, "sources": sources}
        except Exception as e:
            logger.exception("LLM 生成失败，返回检索结果")
            return {
                "response": f"（LLM 生成失败: {e}）\n\n检索到以下资料：\n{context[:1000]}",
                "sources": sources,
            }