"""RAG 应用主类：摄取 + 查询 + 重置。"""
from __future__ import annotations

from typing import Any, Optional, Tuple

from llama_index.core import Settings

from config.settings import Settings as AppSettings
from core.documentManager import DocumentManager
from core.embeddings import get_embed_model
from core.ingestion import DocumentIngestionPipeline
from core.workflow import RAGWorkflow
from utils.logger import setup_logger

logger = setup_logger(__name__)


class RAGApplication:
    """组合摄取管线与检索工作流，对外提供上传/查询/重置能力。"""

    def __init__(self) -> None:
        # 设置全局 embedding 与 LLM
        Settings.embed_model = get_embed_model()
        Settings.llm = self._build_llm()

        self.ingestion_pipeline = DocumentIngestionPipeline()
        self.doc_manager = DocumentManager(self.ingestion_pipeline)
        self.workflow: Optional[RAGWorkflow] = None

        # 启动时加载已有文档并构建索引
        self._restore_index()

    def _build_llm(self):
        """构建 LlamaIndex OpenAI 兼容 LLM（DashScope）。

        LlamaIndex 的 OpenAI.metadata 会无条件用内置白名单
        (openai_modelname_to_contextsize) 校验模型名；自定义/第三方模型名
        （如 agnes-3.0-flash）不在表里会抛 ValueError。这里在构造前把当前
        模型名注入白名单，避免改动模型名/端点/参数的情况下绕开该校验。
        """
        try:
            from llama_index.llms.openai import OpenAI

            # 把自定义模型名注册进 LlamaIndex 内置白名单（仅当不存在时）
            try:
                from llama_index.llms.openai.utils import ALL_AVAILABLE_MODELS

                model_name = AppSettings.DASHSCOPE_MODEL
                if model_name not in ALL_AVAILABLE_MODELS:
                    ALL_AVAILABLE_MODELS[model_name] = 128000
            except Exception:
                pass  # 白名单结构变化时忽略，靠下面构造报错兜底

            return OpenAI(
                model=AppSettings.DASHSCOPE_MODEL,
                api_key=AppSettings.DASHSCOPE_API_KEY,
                api_base=AppSettings.DASHSCOPE_BASE_URL,
                temperature=0.1,
                is_chat_model=True,
                context_window=128000,
                # 显式 max_tokens：让 LlamaIndex _update_max_tokens 走 "max_tokens is not None"
                # 分支，避免回退到 tiktoken.encoding_for_model(模型名) 的内置查表（第三方模型会 KeyError）
                max_tokens=8192,
            )
        except Exception as e:
            logger.error("初始化 LLM 失败: %s", e)
            return None

    def _restore_index(self) -> None:
        """从 documents 目录恢复已有文档的索引。"""
        try:
            files = self.ingestion_pipeline.collect_document_files()
            if files:
                paths = [str(f) for f in files]
                status, msg, nodes = self.ingestion_pipeline.ingest_documents(paths)
                if status == "success":
                    self.workflow = RAGWorkflow(self.ingestion_pipeline.index, nodes)
                    logger.info("恢复索引: %s", msg)
        except Exception as e:
            logger.warning("恢复索引失败: %s", e)

    def upload_and_process_files(
        self, files: list[str], chunk_size: int | None = None, chunk_overlap: int | None = None
    ) -> Tuple[str, str]:
        """上传并处理文件，返回 (status, message)。"""
        if not files:
            return "error", "未提供文件"
        status, message, nodes = self.ingestion_pipeline.ingest_documents(
            files, chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        if status == "success" and self.ingestion_pipeline.index:
            self.workflow = RAGWorkflow(self.ingestion_pipeline.index, nodes)
        return status, message

    async def query_documents(self, query: str, knowledge_bool: bool = True) -> Tuple[str, list[str]]:
        """查询知识库，返回 (answer, sources)。"""
        try:
            if knowledge_bool and self.workflow is not None:
                result = await self.workflow.run(query=query, timeout=60.0)
                response = str(result.get("response", ""))
                sources = self._format_sources(result.get("sources", []))
                return response, sources
            # 无知识库：直接走 LLM
            llm = Settings.llm
            if llm is None:
                return "未配置 LLM", []
            resp = await llm.acomplete(query)
            return resp.text, []
        except Exception as e:
            logger.exception("查询失败")
            return f"查询失败: {e}", []

    def _format_sources(self, sources: list[dict]) -> list[str]:
        """把来源格式化为前端可读的 Markdown。"""
        out = []
        for i, s in enumerate(sources, 1):
            score = float(s.get("score", 0.0))
            meta = s.get("metadata", {}) or {}
            fname = meta.get("file_name", "未知文件")
            content = s.get("content", "")
            out.append(
                f"{i}. **{fname}** (相似度: {score * 100:.1f}%)\n\n> {content}"
            )
        return out

    def reset(self) -> None:
        self.ingestion_pipeline.reset()
        self.workflow = None
        logger.info("RAG 已重置")