"""文件读取、代码摘要和 token 粗略估算工具。"""

from __future__ import annotations

import io
import os
import zipfile
from typing import Iterable, List

ALLOWED_EXTENSIONS = {
    ".py", ".java", ".js", ".ts", ".vue", ".jsx", ".tsx",
    ".html", ".css", ".scss", ".sql", ".xml", ".yml", ".yaml",
    ".md", ".txt", ".json", ".properties", ".env", ".ini"
}

SKIP_DIR_KEYWORDS = {
    "node_modules", "target", "dist", "build", ".git", "__pycache__", ".idea", ".vscode",
    "venv", ".venv", "logs", "cache", ".mvn", "out"
}


def safe_decode(data: bytes) -> str:
    for enc in ("utf-8", "gbk", "gb2312", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="ignore")


def should_skip_path(path: str) -> bool:
    parts = {p.lower() for p in path.replace("\\", "/").split("/")}
    return bool(parts & SKIP_DIR_KEYWORDS)


def extract_zip_context(file_bytes: bytes, max_files: int = 80, max_chars_per_file: int = 3500, total_limit: int = 50000) -> str:
    """从 zip 项目中提取目录结构与部分关键代码内容。"""
    snippets: List[str] = []
    file_list: List[str] = []

    with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/") and not should_skip_path(n)]
        file_list = names[:300]

        selected = []
        for name in names:
            ext = os.path.splitext(name)[1].lower()
            if ext in ALLOWED_EXTENSIONS:
                selected.append(name)
            if len(selected) >= max_files:
                break

        for name in selected:
            try:
                raw = zf.read(name)
                if len(raw) > 1024 * 1024:
                    continue
                text = safe_decode(raw)
                text = text[:max_chars_per_file]
                snippets.append(f"\n--- 文件：{name} ---\n{text}")
            except Exception:
                continue

    tree = "\n".join(file_list[:200])
    context = f"【项目文件目录摘要】\n{tree}\n\n【关键代码片段】\n" + "\n".join(snippets)
    return context[:total_limit]


def extract_uploaded_files_context(uploaded_files: Iterable, total_limit: int = 50000) -> str:
    """读取 Streamlit 上传的 zip 或文本文件。"""
    contexts: List[str] = []
    for f in uploaded_files or []:
        name = getattr(f, "name", "uploaded_file")
        data = f.read()
        ext = os.path.splitext(name)[1].lower()
        try:
            if ext == ".zip":
                contexts.append(f"\n===== ZIP 项目：{name} =====\n" + extract_zip_context(data))
            elif ext in ALLOWED_EXTENSIONS:
                text = safe_decode(data)[:8000]
                contexts.append(f"\n===== 文件：{name} =====\n{text}")
        except Exception as exc:
            contexts.append(f"\n===== 文件：{name} 读取失败：{exc} =====")
    return "\n".join(contexts)[:total_limit]


def rough_token_estimate(text: str) -> int:
    """非常粗略的 token 估算：中文场景按字符数约 1.6 折算。"""
    if not text:
        return 0
    return max(1, int(len(text) / 1.6))


def join_outputs(**kwargs: str) -> str:
    parts = []
    for title, content in kwargs.items():
        if content:
            parts.append(f"# {title}\n\n{content.strip()}")
    return "\n\n---\n\n".join(parts)
