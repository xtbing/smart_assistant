"""LangGraph 运行时：Postgres checkpointer（多轮持久化）+ Postgres store（长期记忆持久化）。

使用同步 psycopg 连接（当前图为同步 invoke）。
连接串来自 .env 的 POSTGRES_URI_CUSTOM（postgresql:// 协议）。
"""
from __future__ import annotations

import psycopg
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.postgres import PostgresStore
from psycopg.rows import dict_row

from config.settings import Settings
from utils.logger import setup_logger

logger = setup_logger(__name__)

DB_URI = Settings.POSTGRES_URI_CUSTOM or Settings.POSTGRES_URL


def _connect():
    return psycopg.connect(DB_URI, autocommit=True, row_factory=dict_row)


# 检查点连接（对话多轮状态持久化）
_checkpoint_conn = _connect()
checkpointer = PostgresSaver(_checkpoint_conn)
checkpointer.setup()
logger.info("Postgres checkpointer 就绪")

# 长期记忆连接（跨会话记忆持久化）
_store_conn = _connect()
store = PostgresStore(_store_conn)
store.setup()
logger.info("Postgres store 就绪")