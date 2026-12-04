"""图节点实现。

阶段2：
- chat_agent      普通对话
- intent_router   意图识别（knowledge / chat）
- knowledge_agent 知识库问答（调 rag_api_service /api/docs/query）
- finalize        收尾
"""
from __future__ import annotations

import httpx
from langchain_core.messages import AIMessage, BaseMessage, SystemMessage
from langchain_openai import ChatOpenAI

from config.settings import Settings
from my_agent.utils.state import GraphState

SYSTEM_PROMPT = "你是一个乐于助人的智能助手，请用简洁、准确的中文回答用户的问题。"

# 单模型实例
llm = ChatOpenAI(
    model=Settings.DASHSCOPE_MODEL,
    api_key=Settings.DASHSCOPE_API_KEY,
    base_url=Settings.DASHSCOPE_BASE_URL,
    temperature=0.1,
)

# rag 查询接口
RAG_QUERY_URL = f"{Settings.RAG_API_URL.rstrip('/')}/query"


def chat_agent(state: GraphState) -> dict:
    """普通对话节点：组装系统提示 + 历史消息，调用 LLM。"""
    messages: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    messages.extend(state["messages"])
    response = llm.invoke(messages)
    return {"messages": [response]}


def intent_router(state: GraphState) -> dict:
    """意图识别：判断问题是知识库问答还是普通对话。"""
    last_msg = state["messages"][-1].content if state["messages"] else ""
    prompt = (
        "请判断以下用户问题是否需要查询知识库资料来回答。"
        "如果问题涉及事实性信息、需要检索文档资料才能准确回答，则输出 'knowledge'；"
        "否则输出 'chat'。只输出 knowledge 或 chat，不要输出其他内容。\n\n"
        f"用户问题：{last_msg}"
    )
    resp = llm.invoke(prompt).content.strip().lower()
    intent = "knowledge" if "knowledge" in resp else "chat"
    return {"intent": intent}


def knowledge_agent(state: GraphState) -> dict:
    """知识库问答：调 rag_api_service /api/docs/query，把答案作为 AI 消息。"""
    last_msg = state["messages"][-1].content if state["messages"] else ""
    try:
        response = httpx.post(
            RAG_QUERY_URL,
            json={"query": last_msg},
            timeout=120.0,
        )
        response.raise_for_status()
        data = response.json()
        answer = data.get("answer", "")
        sources = data.get("sources", [])
        # 把引用来源追加到回答末尾，前端流式可直接展示
        if sources:
            answer += "\n\n---\n**参考资料：**\n" + "\n".join(sources)
    except Exception as e:
        answer = f"知识库查询失败: {e}"
        sources = []
    return {"messages": [AIMessage(content=answer)], "sources": sources}


def finalize(state: GraphState) -> dict:
    """收尾：确保有输出。"""
    if not state.get("messages"):
        return {"messages": [AIMessage(content="（无输出）")]}
    return {}