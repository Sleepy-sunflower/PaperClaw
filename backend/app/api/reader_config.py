"""个人 Agent 与 Skill 的管理入口。"""

from __future__ import annotations

from collections.abc import Callable

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.api.auth import current_user_id
from app.api.responses import json_error, json_ok
from app.services.reader_config import (
    ConfigurationConflict,
    ConfigurationMissing,
    InvalidConfiguration,
    manage_agents,
    manage_skills,
)

router = APIRouter()


@router.get("/api/v1/agents")
@router.post("/api/v1/agents", status_code=201)
async def agents(request: Request) -> JSONResponse:
    """列出或新建当前用户的 Agent。"""
    return await _configuration(request, None, manage_agents)


@router.get("/api/v1/agents/{resource_id}")
@router.patch("/api/v1/agents/{resource_id}")
@router.delete("/api/v1/agents/{resource_id}")
async def agent(request: Request, resource_id: str) -> JSONResponse:
    """读取、修改或删除当前用户的一项 Agent。"""
    return await _configuration(request, resource_id, manage_agents)


@router.get("/api/v1/skills")
@router.post("/api/v1/skills", status_code=201)
async def skills(request: Request) -> JSONResponse:
    """列出或新建当前用户的 Skill。"""
    return await _configuration(request, None, manage_skills)


@router.get("/api/v1/skills/{resource_id}")
@router.patch("/api/v1/skills/{resource_id}")
@router.delete("/api/v1/skills/{resource_id}")
async def skill(request: Request, resource_id: str) -> JSONResponse:
    """读取、修改或删除当前用户的一项 Skill。"""
    return await _configuration(request, resource_id, manage_skills)


async def _configuration(
    request: Request,
    resource_id: str | None,
    operation: Callable[[str, str, str, str | None, object], object],
) -> JSONResponse:
    """先认证，再执行配置操作并生成禁止缓存的业务响应。"""
    request_id = request.state.request_id
    user_id = await run_in_threadpool(current_user_id, request)
    if user_id is None:
        result = json_error("unauthenticated", "未登录", request_id, 401)
    else:
        body = None
        if request.method in ("POST", "PATCH"):
            try:
                body = await request.json()
            except ValueError:
                pass
        try:
            data = await run_in_threadpool(
                operation,
                request.app.state.database_url,
                user_id,
                request.method,
                resource_id,
                body,
            )
            if data is None:
                raise ConfigurationMissing
            result = json_ok(data, request_id, 201 if request.method == "POST" else 200)
        except InvalidConfiguration as error:
            result = json_error("invalid_argument", str(error), request_id, 400)
        except ConfigurationMissing:
            result = json_error("not_found", "not found", request_id, 404)
        except ConfigurationConflict as error:
            result = json_error("conflict", str(error), request_id, 409)
    result.headers["Cache-Control"] = "private, no-store"
    return result
