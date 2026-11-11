"""当前用户上传的 PDF 文件管理接口。"""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from app.api.responses import json_error, json_ok
from app.services.accounts import user_id_for_token
from app.services.papers import delete_file, list_files, read_file

router = APIRouter()


def _user_id(request: Request) -> str | None:
    """验证 Bearer 令牌并返回当前用户。"""
    header = request.headers.get("authorization", "")
    if not header.startswith("Bearer ") or header == "Bearer ":
        return None
    return user_id_for_token(request.app.state.database_url, header[7:])


def _error(kind: str, request_id: str) -> JSONResponse:
    """对外只暴露已登记的错误码。"""
    if kind == "invalid":
        return json_error("invalid_argument", "请求不符合要求", request_id, 400)
    return json_error("not_found", "not found", request_id, 404)


@router.get("/api/v1/paper-files", response_model=None)
def list_file_endpoint(request: Request) -> JSONResponse:
    """列出当前用户所有已接受的 PDF 上传。"""
    request_id = request.state.request_id
    user_id = _user_id(request)
    if user_id is None:
        return json_error("unauthenticated", "未登录", request_id, 401)
    return json_ok(list_files(request.app.state.database_url, user_id), request_id)


@router.get("/api/v1/paper-files/{file_id}/content", response_model=None)
def read_file_endpoint(file_id: str, request: Request) -> Response:
    """只向上传者返回 PDF 原始字节。"""
    request_id = request.state.request_id
    user_id = _user_id(request)
    if user_id is None:
        return json_error("unauthenticated", "未登录", request_id, 401)
    kind, *rest = read_file(request.app.state.database_url, user_id, file_id)
    if kind != "found":
        return _error(kind, request_id)
    return Response(
        content=rest[0],
        media_type="application/pdf",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete("/api/v1/paper-files/{file_id}", response_model=None)
def delete_file_endpoint(file_id: str, request: Request) -> JSONResponse:
    """删除当前用户的一份上传及它的派生数据。"""
    request_id = request.state.request_id
    user_id = _user_id(request)
    if user_id is None:
        return json_error("unauthenticated", "未登录", request_id, 401)
    outcome = delete_file(request.app.state.database_url, user_id, file_id)
    if outcome != "deleted":
        return _error(outcome, request_id)
    return json_ok(None, request_id)
