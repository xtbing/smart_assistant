"""Embedding 模型封装。

使用 OpenAI 兼容接口调用 DashScope embedding（text-embedding-v3）。
继承 LlamaIndex BaseEmbedding，使其可与 VectorStoreIndex 配合。
"""
from __future__ import annotations

from llama_index.core.embeddings import BaseEmbedding
from llama_index.core.bridge.pydantic import Field

from config.settings import Settings
from utils.logger import setup_logger

logger = setup_logger(__name__)


class DashScopeEmbedding(BaseEmbedding):
    """基于 openai SDK 的 DashScope embedding。"""

    model_name: str = Field(default="text-embedding-v3")
    api_key: str = Field(default="")
    base_url: str = Field(default="")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        try:
            from openai import OpenAI

            self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        except Exception as e:  # pragma: no cover
            logger.error("初始化 DashScope 客户端失败: %s", e)
            self._client = None

    def _get_text_embedding(self, text: str):
        return self._embed([text])[0]

    def _get_text_embeddings(self, texts: list[str]):
        return self._embed(texts)

    def _get_query_embedding(self, query: str):
        return self._get_text_embedding(query)

    async def _aget_text_embedding(self, text: str):
        return self._get_text_embedding(text)

    async def _aget_text_embeddings(self, texts: list[str]):
        return self._get_text_embeddings(texts)

    async def _aget_query_embedding(self, query: str):
        return self._get_query_embedding(query)

    def _embed(self, texts: list[str]) -> list[list[float]]:
        if self._client is None:
            raise RuntimeError("DashScope 客户端未初始化")
        # 分批，避免超长
        batch = [t[:8000] for t in texts] or [""]
        resp = self._client.embeddings.create(model=self.model_name, input=batch)
        # 按输入顺序整理
        ordered = sorted(resp.data, key=lambda x: x.index)
        return [item.embedding for item in ordered]


_embed_model = None


def get_embed_model():
    """返回 embedding 实例（懒加载单例）。

    优先使用本地模型（EMBEDDING_MODEL_PATH），否则用 DashScope
    OpenAI 兼容接口（EMBEDDING_MODEL 指定模型名）。
    """
    global _embed_model
    if _embed_model is not None:
        return _embed_model

    if Settings.EMBEDDING_MODEL_PATH:
        logger.info("使用本地 embedding 模型: %s", Settings.EMBEDDING_MODEL_PATH)
        from llama_index.embeddings.huggingface import HuggingFaceEmbedding

        _embed_model = HuggingFaceEmbedding(model_name=Settings.EMBEDDING_MODEL_PATH)
    else:
        logger.info("使用 DashScope embedding (%s)", Settings.EMBEDDING_MODEL)
        _embed_model = DashScopeEmbedding(
            model_name=Settings.EMBEDDING_MODEL,
            api_key=Settings.DASHSCOPE_API_KEY,
            base_url=Settings.DASHSCOPE_BASE_URL,
        )
    return _embed_model