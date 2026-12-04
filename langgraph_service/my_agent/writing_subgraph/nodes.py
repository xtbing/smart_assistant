"""写作子图节点实现（含 interrupt 人机交互）。"""
from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.types import interrupt

from config.settings import Settings
from my_agent.writing_subgraph.state import WritingState

llm = ChatOpenAI(
    model=Settings.DASHSCOPE_MODEL,
    api_key=Settings.DASHSCOPE_API_KEY,
    base_url=Settings.DASHSCOPE_BASE_URL,
    temperature=0.3,
)


def understand(state: WritingState) -> dict:
    """理解写作需求：提取主题。"""
    last = state["messages"][-1].content if state["messages"] else ""
    resp = llm.invoke(
        f"请从下面的请求中提取写作主题（一句话概括）。只输出主题，不要其他内容。\n\n请求：{last}"
    ).content.strip()
    return {"topic": resp or last}


def outline(state: WritingState) -> dict:
    """生成大纲并 interrupt 暂停，等待用户确认/修改。"""
    topic = state.get("topic", "")
    outline_text = llm.invoke(
        f"为写作主题「{topic}」生成一份简洁的中文大纲，分点列出（3-6 个要点）。"
    ).content.strip()

    # interrupt：暂停并请求用户确认大纲；resume 时收到用户反馈
    user_feedback = interrupt(f"已生成大纲如下：\n{outline_text}\n\n请确认或提出修改意见")

    # 用户提出修改意见时，重生成大纲
    if user_feedback and user_feedback.strip() not in ("", "确认", "确认，继续", "ok", "OK", "通过"):
        outline_text = llm.invoke(
            f"根据修改意见重写大纲。主题：「{topic}」。"
            f"当前大纲：\n{outline_text}\n修改意见：{user_feedback}"
        ).content.strip()

    return {"outline": outline_text}


def draft(state: WritingState) -> dict:
    """基于大纲撰写正文；若有审核意见则据此修改。"""
    base_outline = state.get("outline", "")
    feedback = state.get("review_feedback", "")
    prompt = f"请根据以下大纲撰写一篇结构完整的中文文章：\n\n大纲：\n{base_outline}"
    if feedback:
        prompt += f"\n\n上一版审核意见，请据此修改：\n{feedback}"
    resp = llm.invoke(prompt).content.strip()
    return {"draft": resp}


def review(state: WritingState) -> dict:
    """审核草稿，给出反馈或标记通过。递增修订计数。"""
    topic = state.get("topic", "")
    draft = state.get("draft", "")
    resp = llm.invoke(
        f"审核关于「{topic}」的文章是否完整、清晰、可交付。"
        "需改进则给出简短意见；合格则输出『通过』。只输出结论。\n\n文章：\n{draft}"
    ).content.strip()
    passed = "通过" in resp
    count = state.get("revise_count", 0) + 1
    return {"review_feedback": "" if passed else resp, "revise_count": count}


def format_output(state: WritingState) -> dict:
    """整理最终文章写入 messages。"""
    draft = state.get("draft", "")
    topic = state.get("topic", "")
    return {"messages": [AIMessage(content=f"# {topic}\n\n{draft}")]}


def review_gate(state: WritingState) -> str:
    """review 路由：有反馈且未超修订上限则回 draft，否则进 format_output。"""
    count = state.get("revise_count", 0)
    if state.get("review_feedback", "") and count < 2:
        return "draft"
    return "format_output"