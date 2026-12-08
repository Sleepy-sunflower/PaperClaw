"""阅读助手的鉴权提问入口和服务端事件编码。"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import aclosing
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from fastapi.responses import Response, StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.api.auth import current_user_id
from app.api.responses import business_response, json_error
from app.services.questions import (
    NoEvidence,
    PreparedAnswer,
    QuestionScopeMissing,
    QuestionUnavailable,
    answer_events,
    prepare_answer,
)
from app.services.search import EmbeddingUnavailable

router = APIRouter()


@router.post("/api/v1/questions", response_model=None)
async def question_endpoint(request: Request) -> Response:
    """为当前用户提交一次提问，问答内容禁止缓存。"""
    response = await _question(request)
    response.headers["Cache-Control"] = "private, no-store"
    return response


async def _question(request: Request) -> Response:
    """先认证，再校验请求和检索范围，最后开始响应流。"""
    request_id = request.state.request_id
    user_id = await run_in_threadpool(current_user_id, request)
    if user_id is None:
        return json_error("unauthenticated", "未登录", request_id, 401)
    try:
        body = await request.json()
    except ValueError:
        body = None
    parsed = _parse_question(body)
    if parsed is None:
        return json_error(
            "invalid_argument", "问题、Agent 或文献范围不符合要求", request_id, 400
        )
    question, paper_id, agent_id = parsed
    try:
        answer = await run_in_threadpool(
            prepare_answer,
            request.app.state.database_url,
            user_id,
            question,
            paper_id,
            agent_id,
        )
    except psycopg.Error:
        return json_error(
            "unavailable", "文献检索暂时不可用，请重试。", request_id, 503
        )
    except QuestionScopeMissing:
        return json_error("not_found", "not found", request_id, 404)
    except (EmbeddingUnavailable, QuestionUnavailable) as error:
        return json_error("unavailable", str(error), request_id, 503)
    return StreamingResponse(
        _encode_events(answer, request_id), media_type="text/event-stream"
    )


def _parse_question(body: object) -> tuple[str, str | None, str | None] | None:
    """校验 JSON 字段及长度，并规范化 Agent 和文献 UUID。"""
    if not isinstance(body, dict) or body.keys() - {"question", "paper_id", "agent_id"}:
        return None
    question = body.get("question")
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1000:
        return None
    question = question.strip()
    # JSON 可以转义出 Python 无法再编码成 UTF-8 的孤立代理字符。
    try:
        question.encode("utf-8")
    except UnicodeEncodeError:
        return None
    paper_id = body.get("paper_id")
    agent_id = body.get("agent_id")
    if (paper_id is not None and not isinstance(paper_id, str)) or (
        "agent_id" in body and not isinstance(agent_id, str)
    ):
        return None
    try:
        return (
            question,
            str(UUID(paper_id)) if paper_id is not None else None,
            str(UUID(agent_id)) if agent_id is not None else None,
        )
    except ValueError:
        return None


async def _encode_events(
    answer: PreparedAnswer | NoEvidence, request_id: str
) -> AsyncIterator[str]:
    """将业务事件编码为 SSE，保持取消时关闭内层生成器。"""
    async with aclosing(answer_events(answer)) as events:
        async for event in events:
            code = "unavailable" if event.name == "error" else "ok"
            body = business_response(code, event.message, event.data, request_id)
            yield f"event: {event.name}\ndata: {json.dumps(body, ensure_ascii=False)}\n\n"
