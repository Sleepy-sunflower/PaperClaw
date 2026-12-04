"""读取课程网关的流式对话文本，不转发上游元数据。"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx

from app.config import ChatSettings

CHAT_TIMEOUT = 90


class ChatUnavailable(Exception):
    """对话网关未提供完整且可读的流。"""


@asynccontextmanager
async def open_chat(
    settings: ChatSettings,
    role: str,
    prompt: str,
) -> AsyncIterator[AsyncIterator[str]]:
    """打开对话并在成功取得响应后提供文字迭代器。"""
    try:
        async with asyncio.timeout(CHAT_TIMEOUT):
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(20, connect=10)
            ) as client:
                async with client.stream(
                    "POST",
                    settings.base_url.rstrip("/") + "/chat/completions",
                    headers={"Authorization": f"Bearer {settings.api_key}"},
                    json={
                        "model": settings.model,
                        "stream": True,
                        "max_tokens": 512,
                        "messages": [
                            {"role": "system", "content": role},
                            {"role": "user", "content": prompt},
                        ],
                    },
                ) as response:
                    response.raise_for_status()
                    yield _text_deltas(response)
    except (httpx.HTTPError, httpx.InvalidURL, TimeoutError):
        raise ChatUnavailable from None


async def _text_deltas(response: httpx.Response) -> AsyncIterator[str]:
    """逐事件取出文字，只有收到结束标志才视作成功。"""
    fields: list[str] = []
    has_text = False
    async for line in response.aiter_lines():
        if line.startswith("data:"):
            fields.append(line[5:].removeprefix(" "))
        if line or not fields:
            continue
        event = "\n".join(fields)
        fields.clear()
        if event == "[DONE]":
            if has_text:
                return
            break
        try:
            message = json.loads(event)
            choices = message["choices"]
            if choices == []:
                continue
            delta = choices[0]["delta"]
            text = delta.get("content")
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            raise ChatUnavailable from None
        if isinstance(text, str) and text:
            has_text = has_text or bool(text.strip())
            yield text
    raise ChatUnavailable
