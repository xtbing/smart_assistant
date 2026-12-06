"""Redis 文档注册表。

在 Redis 中维护已上传文档的元数据（doc_id -> 元信息），
避免每次列表都扫描文件目录，并作为文档清单的权威来源。
Redis 不可用时调用方应回退到文件扫描。
"""
from __future__ import annotations

import json

import redis

from config.settings import Settings
from utils.logger import setup_logger

logger = setup_logger(__name__)

_client = None
_HASH_KEY = "rag:documents"


def get_redis():
    """懒加载 Redis 客户端单例。"""
    global _client
    if _client is None:
        _client = redis.Redis(
            host=Settings.REDIS_HOST,
            port=Settings.REDIS_PORT,
            password=Settings.REDIS_PASSWORD or None,
            decode_responses=True,
            socket_connect_timeout=5,
        )
    return _client


def register_document(doc_id: str, meta: dict) -> None:
    """写入/更新单个文档的注册信息。"""
    get_redis().hset(_HASH_KEY, doc_id, json.dumps(meta, ensure_ascii=False))


def list_documents() -> list[dict]:
    """返回全部已注册文档。"""
    vals = get_redis().hvals(_HASH_KEY)
    return [json.loads(v) for v in vals]


def remove_document(doc_id: str) -> None:
    get_redis().hdel(_HASH_KEY, doc_id)


def clear() -> None:
    get_redis().delete(_HASH_KEY)


def ping() -> bool:
    try:
        return bool(get_redis().ping())
    except Exception:
        return False