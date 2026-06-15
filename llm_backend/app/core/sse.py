"""Server-Sent Events 格式化（与前端 AIChat 约定一致）。"""

import json
from typing import AsyncIterator, Iterator, Union


def format_sse_data(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def format_sse_response(text: str) -> str:
    return format_sse_data({"response": text})


def format_sse_error(message: str) -> str:
    return format_sse_data({"error": message})


def format_sse_progress(status: str, message: str) -> str:
    """v2.4: 处理后端进度通知（如：正在分析、正在检索...）"""
    return format_sse_data({"type": "progress", "status": status, "message": message})


async def stream_text_as_sse(
    text: str,
    chunk_size: int = 1,
) -> AsyncIterator[str]:
    """将完整文本按块编码为 SSE。"""
    for i in range(0, len(text), chunk_size):
        yield format_sse_response(text[i : i + chunk_size])


def iter_text_as_sse(text: str, chunk_size: int = 1) -> Iterator[str]:
    for i in range(0, len(text), chunk_size):
        yield format_sse_response(text[i : i + chunk_size])
