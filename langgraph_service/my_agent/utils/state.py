"""LangGraph 图状态定义。

阶段2：在消息基础上增加 intent（意图）与 sources（检索来源）字段。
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