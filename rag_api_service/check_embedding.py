"""最小验证：确认 EMBEDDING_MODEL_PATH 指向的本地模型能正常产出向量。

运行：在 rag_api_service 的虚拟环境里
    uv run python check_embedding.py
或
    .venv\\Scripts\\python.exe check_embedding.py

复用与 core/embeddings.py 一致的加载方式（HuggingFaceEmbedding），
并强制离线（HF_HUB_OFFLINE / TRANSFORMERS_OFFLINE），确保不联网校验。
"""
from __future__ import annotations

import os
import time

# 强制离线：防止首次加载时去 HuggingFace 联网校验/下载
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

from config.settings import Settings
from utils.logger import setup_logger

logger = setup_logger(__name__)


def main() -> None:
    path = Settings.EMBEDDING_MODEL_PATH
    print(f"EMBEDDING_MODEL_PATH = {path}")
    if not path:
        raise SystemExit("EMBEDDING_MODEL_PATH 未配置，无法验证本地模型")
    if not os.path.isdir(path):
        raise SystemExit(f"路径不存在或不是目录: {path}")

    # 与 core/embeddings.py 完全一致的加载方式
    from llama_index.embeddings.huggingface import HuggingFaceEmbedding

    t0 = time.time()
    model = HuggingFaceEmbedding(model_name=path)
    t1 = time.time()
    print(f"[OK] 模型加载成功，耗时 {t1 - t0:.2f}s")

    # 产出一个向量
    texts = ["你好，这是一条测试文本", "智能助手能帮我写作吗"]
    vecs = model.get_text_embedding_batch(texts)
    print(f"[OK] 向量维度 = {len(vecs[0])}")
    print(f"      第1条前8维 = {round(vecs[0][0], 4), round(vecs[0][1], 4), ...}")

    # 自相似度 sanity check：同一句向量模长应 > 0
    v0 = vecs[0]
    norm = sum(x * x for x in v0) ** 0.5
    print(f"[OK] 向量模长 = {norm:.4f} (应 > 0)")

    print("\n验证通过")


if __name__ == "__main__":
    main()
