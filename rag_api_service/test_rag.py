"""阶段2 RAG 核心冒烟测试。

用法：uv run python test_rag.py
会创建一个临时文档，摄取后查询，验证检索与生成链路。
"""
from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

import sys
sys.path.insert(0, ".")

from core.application import RAGApplication


def main():
    # 准备测试文档
    tmp = tempfile.mkdtemp(prefix="rag_test_")
    doc = Path(tmp) / "sample.txt"
    doc.write_text(
        "人工智能（Artificial Intelligence，简称AI）是计算机科学的一个分支，"
        "它企图了解智能的实质，并生产出一种新的能以人类智能相似的方式做出反应的智能机器。"
        "机器学习是AI的一个子领域，让计算机从数据中学习而无需显式编程。"
        "深度学习是机器学习的一个分支，基于多层神经网络。"
        "RAG（检索增强生成）结合了检索系统与生成模型，先检索相关资料再生成回答。",
        encoding="utf-8",
    )

    app = RAGApplication()
    status, message = app.upload_and_process_files([str(doc)])
    print("上传状态:", status, "|", message)

    if status != "success":
        print("索引构建失败，中止")
        return

    docs = app.doc_manager.get_all_document_names()
    print("文档列表:", docs)

    # 查询
    answer, sources = asyncio.run(app.query_documents("什么是RAG？", knowledge_bool=True))
    print("\n==== 回答 ====")
    print(answer[:500])
    print("\n==== 来源 ====")
    for s in sources:
        print(s[:200])
        print("---")


if __name__ == "__main__":
    main()