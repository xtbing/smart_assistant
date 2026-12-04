"""LangGraph 图状态定义。

阶段4：增加 writing（写作意图）及写作子图相关字段。
"""
from __future__ import annotations

from typing import Annotated, NotRequired, TypedDict

from langgraph.graph.message import add_messages


class GraphState(TypedDict):
    # 对话消息列表；add_messages 负责消息追加与替换
    messages: Annotated[list, add_messages]
    # 意图：knowledge / writing / chat
    intent: NotRequired[str]
    # 知识库检索来源（knowledge_agent 填充）
    sources: NotRequired[list[str]]
    # 是否走了兜底搜索（knowledge_guard / fallback_search 填充）
    fallback_used: NotRequired[bool]
    # 写作子图相关（writing_workflow 填充）
    topic: NotRequired[str]
    outline: NotRequired[str]
    draft: NotRequired[str]
    review_feedback: NotRequired[str]
    # 短期记忆：历史消息摘要（summarize 节点填充）
    summary: NotRequired[str]