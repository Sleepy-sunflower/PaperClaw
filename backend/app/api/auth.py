"""从请求中的 Bearer 令牌识别当前用户。"""

from __future__ import annotations

from fastapi import Request

from app.services.accounts import user_id_for_token


def current_user_id(request: Request) -> str | None:
    """用有效令牌取出用户标识。"""
    header = request.headers.get("authorization", "")
    prefix = "Bearer "
    if not header.startswith(prefix) or header == prefix:
        return None
    return user_id_for_token(request.app.state.database_url, header[len(prefix) :])
