"""LangGraph 图构建入口。

阶段1：最小图 START -> chat_agent -> END。
使用 MemorySaver（内存 checkpointer）实现多轮对话，不依赖 Postgres，
方便先跑通 MVP；后续阶段再切换到 Postgres checkpointer。
"""
from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from my_agent.utils.nodes import chat_agent
from my_agent.utils.state import GraphState


def build_graph():
    """构建并编译最小对话图，返回可调用图。"""
    builder = StateGraph(GraphState)
    builder.add_node("chat_agent", chat_agent)
    builder.add_edge(START, "chat_agent")
    builder.add_edge("chat_agent", END)
    # MemorySaver：内存 checkpointer，保存多轮对话状态
    return builder.compile(checkpointer=MemorySaver())


graph = build_graph()