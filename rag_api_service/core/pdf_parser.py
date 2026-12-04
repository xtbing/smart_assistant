"""文档解析：PDF / TXT / Markdown。

统一返回文本内容字符串。
"""
from __future__ import annotations

import os
from pathlib import Path

from utils.logger import setup_logger

logger = setup_logger(__name__)

SUPPORTED_EXT = {".pdf", ".txt", ".md", ".markdown"}


def is_supported(filename: str) -> bool:
    return Path(filename).suffix.lower() in SUPPORTED_EXT


def parse_document(path: str | os.PathLike) -> str:
    """按扩展名解析文档，返回纯文本。"""
    p = Path(path)
    ext = p.suffix.lower()

    if ext == ".pdf":
        return _parse_pdf(p)
    if ext in (".txt", ".md", ".markdown"):
        return _parse_text(p)
    raise ValueError(f"不支持的文件类型: {ext}")


def _parse_text(p: Path) -> str:
    for encoding in ("utf-8", "gbk", "latin-1"):
        try:
            return p.read_text(encoding=encoding)
        except (UnicodeDecodeError, UnicodeError):
            continue
    # 最终兜底：忽略错误解码
    return p.read_text(encoding="utf-8", errors="ignore")


def _parse_pdf(p: Path) -> str:
    """使用 PyMuPDF 提取 PDF 文本。"""
    import pymupdf  # 现代写法，等价于 fitz

    doc = pymupdf.open(str(p))
    parts: list[str] = []
    for page in doc:
        text = page.get_text()
        if text and text.strip():
            parts.append(text)
    doc.close()
    return "\n".join(parts)