"""长期记忆：基于 langmem 的跨会话记忆工具。

使用 Postgres store 持久化（跨重启保留）。
工具 namespace 用 {user_id}，从 config.configurable.user_id 填充，
保证不同用户记忆隔离。
"""
from __future__ import annotations

from langmem import create_manage_memory_tool, create_search_memory_tool

from my_agent.runtime import store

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