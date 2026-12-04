"""图节点实现。

阶段2：
- chat_agent      普通对话
- intent_router   意图识别（knowledge / chat）
- knowledge_agent 知识库问答（调 rag_api_service /api/docs/query）
- finalize        收尾
"""
from __future__ import annotations

import httpx
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_openai import ChatOpenAI

from config.settings import Settings
from my_agent.memory import MEMORY_TOOLS
from my_agent.utils.state import GraphState

SYSTEM_PROMPT = "你是一个乐于助人的智能助手，请用简洁、准确的中文回答用户的问题。"

# 单模型实例
llm = ChatOpenAI(
    model=Settings.DASHSCOPE_MODEL,
    api_key=Settings.DASHSCOPE_API_KEY,
    base_url=Settings.DASHSCOPE_BASE_URL,
    temperature=0.1,
)

# 绑定长期记忆工具的模型
llm_with_tools = llm.bind_tools(MEMORY_TOOLS)

# rag 查询接口
RAG_QUERY_URL = f"{Settings.RAG_API_URL.rstrip('/')}/query"

# 短期记忆参数：消息超过阈值时摘要；对话只用最近窗口
SUMMARY_TRIGGER = 12   # messages 条数超过该值时触发摘要
RECENT_WINDOW = 8      # chat_agent 实际使用最近多少条消息


def summarize(state: GraphState) -> dict:
    """短期记忆：对话过长时把早期消息压缩成摘要。"""
    msgs = state["messages"]
    if len(msgs) <= SUMMARY_TRIGGER:
        return {}
    old = msgs[:-6]
    prev = state.get("summary", "")
    text = "\n".join(
        f"{getattr(m, 'type', 'msg')}: {getattr(m, 'content', '')}" for m in old
    )
    prompt = (
        "请把下面的对话合并为一段简洁的中文摘要，保留关键事实与用户偏好。\n"
        f"已有摘要：{prev or '（无）'}\n\n新的对话内容：\n{text}"
    )
    try:
        summary = llm.invoke(prompt).content.strip()
    except Exception:
        summary = prev
    return {"summary": summary}


def chat_agent(state: GraphState, config) -> dict:
    """普通对话节点：支持长期记忆工具的工具调用循环。"""
    summary = state.get("summary", "")
    sys_content = SYSTEM_PROMPT
    if summary:
        sys_content += f"\n\n此前对话摘要：\n{summary}"
    # 滑动窗口：只带最近若干条，避免上下文无限增长
    recent = state["messages"][-RECENT_WINDOW:]
    messages: list[BaseMessage] = [SystemMessage(content=sys_content)]
    messages.extend(recent)

    response = llm_with_tools.invoke(messages)
    tool_map = {t.name: t for t in MEMORY_TOOLS}

    # 工具调用循环（记忆工具需要存取，可能需要多轮）
    iterations = 0
    while getattr(response, "tool_calls", None) and iterations < 4:
        iterations += 1
        messages.append(response)
        for tc in response.tool_calls:
            tool = tool_map.get(tc["name"])
            if tool is None:
                continue
            try:
                result = tool.invoke(tc["args"], config)
            except Exception as e:
                result = f"工具执行错误: {e}"
            messages.append(
                ToolMessage(content=str(result), tool_call_id=tc["id"])
            )
        response = llm_with_tools.invoke(messages)

    return {"messages": [response]}


def intent_router(state: GraphState) -> dict:
    """意图识别：判断问题是知识库问答、写作请求还是普通对话。"""
    last_msg = state["messages"][-1].content if state["messages"] else ""
    prompt = (
        "请判断用户请求的意图类型，只输出以下三者之一：\n"
        "- writing：用户要求撰写/写作（如写文章、写报告、写文案、总结成文）\n"
        "- knowledge：用户需要查询知识库资料才能准确回答的事实性问题\n"
        "- chat：普通闲聊、主观感受、打招呼等\n\n"
        f"用户请求：{last_msg}"
    )
    resp = llm.invoke(prompt).content.strip().lower()
    if "writing" in resp:
        intent = "writing"
    elif "knowledge" in resp:
        intent = "knowledge"
    else:
        intent = "chat"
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


def knowledge_guard(state: GraphState) -> str:
    """质量守卫：判断 knowledge_agent 结果是否达标。

    返回路由目标：'fallback_search' 表示质量差需兜底，'finalize' 表示达标。
    判断依据：sources 为空、或 answer 含失败/未找到标记。
    """
    answer = state["messages"][-1].content if state["messages"] else ""
    sources = state.get("sources", [])
    fail_markers = ("查询失败", "未找到", "未配置", "暂无相关资料", "LLM 生成失败")
    if not sources:
        return "fallback_search"
    if any(m in answer for m in fail_markers):
        return "fallback_search"
    return "finalize"


def fallback_search_agent(state: GraphState) -> dict:
    """兜底搜索：优先 Tavily 网络搜索，否则降级为 LLM 常识回答。"""
    last_msg = state["messages"][-1].content if state["messages"] else ""
    tavily_key = Settings.TAVILY_API_KEY
    try:
        if tavily_key:
            from langchain_tavily import TavilySearch

            tool = TavilySearch(api_key=tavily_key, max_results=5)
            result = tool.invoke(last_msg)
            # TavilySearch 是 LangChain BaseTool，invoke 返回搜索摘要文本
            prompt = (
                "根据以下网络搜索结果回答问题，引用来源。\n\n"
                f"搜索结果：\n{result}\n\n问题：{last_msg}"
            )
            answer = llm.invoke(prompt).content
            answer += "\n\n*（来源：网络搜索）*"
        else:
            prompt = (
                "未配置网络搜索，请基于你的知识用中文回答用户问题，"
                "并说明这是常识回答而非检索结果。\n\n问题：" + last_msg
            )
            answer = llm.invoke(prompt).content + "\n\n*（常识回答，未检索网络）*"
    except Exception as e:
        answer = f"兜底搜索失败: {e}"
    return {"messages": [AIMessage(content=answer)], "fallback_used": True}


def finalize(state: GraphState) -> dict:
    """收尾：确保有输出。"""
    if not state.get("messages"):
        return {"messages": [AIMessage(content="（无输出）")]}
    return {}


def writing_workflow(state: GraphState) -> dict:
    """写作工作流节点：调用写作子图（含大纲 interrupt）。

    - 首次调用：子图停在大纲 interrupt，返回大纲并提示用户确认。
    - resume 后：子图继续写正文、审核、输出成稿。
    """
    from my_agent.writing_subgraph.graph import writing_graph

    last_msg = state["messages"][-1].content if state["messages"] else ""
    config = {
        "configurable": {"thread_id": f"writing_{id(state.get('messages', []))}"}
    }
    try:
        result = writing_graph.invoke(
            {"messages": [HumanMessage(content=last_msg)]},
            config=config,
        )
        # 子图停在 interrupt：返回大纲，等待用户确认
        if result.get("__interrupt__"):
            outline_text = result.get("outline", "")
            return {
                "messages": [
                    AIMessage(
                        content=f"已生成写作大纲，请确认或提出修改意见：\n\n{outline_text}"
                    )
                ],
                "outline": outline_text,
                "topic": result.get("topic", ""),
            }
        # 子图跑完：返回成稿
        final_msg = result["messages"][-1]
        return {"messages": [final_msg]}
    except Exception as e:
        return {"messages": [AIMessage(content=f"写作流程出错: {e}")]}