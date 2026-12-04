"""LangGraph 图构建入口。

阶段4：多分支图 + 质量守卫 + 兜底搜索 + 写作子图。
START -> intent_router -> (knowledge_agent | writing_workflow | chat_agent)
  knowledge_agent -> knowledge_guard -> (fallback_search | finalize)
  fallback_search -> finalize
  writing_workflow -> finalize
  chat_agent -> finalize
使用 MemorySaver（内存 checkpointer）实现多轮对话与 interrupt 恢复。
"""
from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from my_agent.utils.nodes import (
    chat_agent,
    fallback_search_agent,
    finalize,
    intent_router,
    knowledge_agent,
    knowledge_guard,
    summarize,
)
from my_agent.utils.state import GraphState
from my_agent.writing_subgraph.graph import writing_graph
from my_agent.memory import store


def build_graph():
    """构建并编译多分支图，返回可调用图。"""
    builder = StateGraph(GraphState)
    builder.add_node("summarize", summarize)
    builder.add_node("intent_router", intent_router)
    builder.add_node("knowledge_agent", knowledge_agent)
    builder.add_node("knowledge_guard", knowledge_guard)
    builder.add_node("fallback_search", fallback_search_agent)
    # 写作子图作为主图节点嵌入（interrupt 会自动传播到主图）
    builder.add_node("writing_workflow", writing_graph)
    builder.add_node("chat_agent", chat_agent)
    builder.add_node("finalize", finalize)

    # START 先做短期记忆摘要，再进意图路由
    builder.add_edge(START, "summarize")
    builder.add_edge("summarize", "intent_router")

    # 根据意图路由到 knowledge / writing / chat
    builder.add_conditional_edges(
        "intent_router",
        lambda state: state.get("intent", "chat"),
        {
            "knowledge": "knowledge_agent",
            "writing": "writing_workflow",
            "chat": "chat_agent",
        },
    )

    # 知识库回答质量守卫：差则走兜底搜索，达标则收尾
    builder.add_conditional_edges(
        "knowledge_agent",
        knowledge_guard,
        {
            "fallback_search": "fallback_search",
            "finalize": "finalize",
        },
    )

    builder.add_edge("fallback_search", "finalize")
    builder.add_edge("writing_workflow", "finalize")
    builder.add_edge("chat_agent", "finalize")
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=MemorySaver(), store=store)


graph = build_graph()