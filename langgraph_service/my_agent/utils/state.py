"""LangGraph 图状态定义。

阶段1：仅包含多轮对话所需的消息状态。
后续阶段在此加入 intent、sources 等字段。
"""
from __future__ import annotations

from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class GraphState(TypedDict):
    # 对话消息列表；add_messages 负责消息追加与替换
    messages: Annotated[list, add_messages]