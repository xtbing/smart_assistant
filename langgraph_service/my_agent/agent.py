"""LangGraph 图构建入口。

阶段2：多分支图。
START -> intent_router -> (knowledge_agent | chat_agent) -> finalize -> END
使用 MemorySaver（内存 checkpointer）实现多轮对话。
"""
from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from my_agent.utils.nodes import chat_agent, finalize, intent_router, knowledge_agent
from my_agent.utils.state import GraphState


def build_graph():
    """构建并编译多分支图，返回可调用图。"""
    builder = StateGraph(GraphState)
    builder.add_node("intent_router", intent_router)
    builder.add_node("knowledge_agent", knowledge_agent)
    builder.add_node("chat_agent", chat_agent)
    builder.add_node("finalize", finalize)

    builder.add_edge(START, "intent_router")

    # 根据意图路由到 knowledge 或 chat
    builder.add_conditional_edges(
        "intent_router",
        lambda state: state.get("intent", "chat"),
        {
            "knowledge": "knowledge_agent",
            "chat": "chat_agent",
        },
    )

    builder.add_edge("knowledge_agent", "finalize")
    builder.add_edge("chat_agent", "finalize")
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=MemorySaver())


graph = build_graph()