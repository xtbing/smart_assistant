"""长期记忆：基于 langmem 的跨会话记忆工具。

使用 InMemoryStore 作为存储（进程内跨会话共享；重启清空）。
工具 namespace 用 {user_id}，从 config.configurable.user_id 填充，
保证不同用户记忆隔离。
"""
from __future__ import annotations

from langgraph.store.memory import InMemoryStore
from langmem import create_manage_memory_tool, create_search_memory_tool

# 全局 store（同进程跨会话共享）
store = InMemoryStore()

# 记忆工具（namespace 占位符 {user_id} 在调用时从 config 填充）
manage_memory_tool = create_manage_memory_tool(
    namespace=("memories", "{user_id}"),
    store=store,
    name="manage_memory",
)

search_memory_tool = create_search_memory_tool(
    namespace=("memories", "{user_id}"),
    store=store,
    name="search_memory",
)

MEMORY_TOOLS = [manage_memory_tool, search_memory_tool]