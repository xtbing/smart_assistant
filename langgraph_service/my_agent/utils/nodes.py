"""图节点实现。

阶段1：仅包含普通对话节点 chat_agent，直接调用 LLM 返回回答。
"""
from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from config.settings import Settings
from my_agent.utils.state import GraphState

SYSTEM_PROMPT = "你是一个乐于助人的智能助手，请用简洁、准确的中文回答用户的问题。"

# 阶段1：单模型实例，不依赖 Postgres/Redis。
llm = ChatOpenAI(
    model=Settings.DASHSCOPE_MODEL,
    api_key=Settings.DASHSCOPE_API_KEY,
    base_url=Settings.DASHSCOPE_BASE_URL,
    temperature=0.1,
)


def chat_agent(state: GraphState) -> dict:
    """普通对话节点：组装系统提示 + 历史消息，调用 LLM。"""
    messages: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    messages.extend(state["messages"])
    response = llm.invoke(messages)
    # 返回 dict，add_messages 会把 AI 回答追加进 state["messages"]
    return {"messages": [response]}