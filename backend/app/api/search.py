"""当前用户的正文检索接口。"""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.api.auth import current_user_id
from app.api.responses import json_error, json_ok
from app.services.search import EmbeddingUnavailable, search_passages

router = APIRouter()


@router.get("/api/v1/search", response_model=None)
def search_endpoint(
    request: Request,
    q: str = "",
    mode: str = "vector",
) -> JSONResponse:
    """先认证再校验查询，所有响应都禁止缓存。"""
    response = _search(request, q, mode)
    response.headers["Cache-Control"] = "private, no-store"
    return response


def _search(request: Request, query: str, mode: str) -> JSONResponse:
    """检索当前用户的文献并封装结果或错误。"""
    request_id = request.state.request_id
    user_id = current_user_id(request)
    if user_id is None:
        return json_error("unauthenticated", "未登录", request_id, 401)
    query = query.strip()
    if not 1 <= len(query) <= 200 or mode not in ("vector", "keyword"):
        return json_error(
            "invalid_argument", "查询或检索方式不符合要求", request_id, 400
        )
    try:
        results = search_passages(request.app.state.database_url, user_id, query, mode)
    except EmbeddingUnavailable as error:
        return json_error("unavailable", str(error), request_id, 503)
    return json_ok(results, request_id)
