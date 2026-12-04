"""写作子图构建（使用 interrupt 函数实现人机交互）。

子图：
START -> understand -> outline(interrupt 点) -> draft -> review -> (draft | format_output)
"""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from my_agent.writing_subgraph.nodes import (
    draft,
    format_output,
    outline,
    review,
    review_gate,
    understand,
)
from my_agent.writing_subgraph.state import WritingState


def build_writing_graph():
    """构建并编译写作子图。interrupt 在 outline 节点内（函数式）。"""
    builder = StateGraph(WritingState)
    builder.add_node("understand", understand)
    builder.add_node("outline", outline)
    builder.add_node("draft", draft)
    builder.add_node("review", review)
    builder.add_node("format_output", format_output)

    builder.add_edge(START, "understand")
    builder.add_edge("understand", "outline")
    builder.add_edge("outline", "draft")
    builder.add_edge("draft", "review")
    builder.add_conditional_edges(
        "review",
        review_gate,
        {
            "draft": "draft",
            "format_output": "format_output",
        },
    )
    builder.add_edge("format_output", END)

    return builder.compile()


writing_graph = build_writing_graph()