"""LangGraph 图状态定义。

阶段3：增加 fallback_used（是否走了兜底搜索）字段。
"""
from __future__ import annotations

from typing import Annotated, NotRequired, TypedDict

from langgraph.graph.message import add_messages


class GraphState(TypedDict):
    # 对话消息列表；add_messages 负责消息追加与替换
    messages: Annotated[list, add_messages]
    # 意图：knowledge / chat（可选，首次无默认值）
    intent: NotRequired[str]
    # 知识库检索来源（knowledge_agent 填充，可选）
    sources: NotRequired[list[str]]
    # 是否走了兜底搜索（knowledge_guard / fallback_search 填充）
    fallback_used: NotRequired[bool]