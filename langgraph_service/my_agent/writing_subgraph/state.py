"""写作子图状态定义。"""
from __future__ import annotations

from typing import Annotated, NotRequired, TypedDict

from langgraph.graph.message import add_messages


class WritingState(TypedDict):
    # 对话消息（复用 add_messages）
    messages: Annotated[list, add_messages]
    # 写作需求（understand 解析）
    topic: str
    # 大纲（outline 生成，interrupt 点）
    outline: str
    # 正文草稿（draft 生成）
    draft: str
    # 审核意见（review）
    review_feedback: str
    # 修订次数（限制 revise 循环，避免无限重写）
    revise_count: NotRequired[int]