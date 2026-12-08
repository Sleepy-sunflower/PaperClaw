"""校验并管理个人 Agent 和 Skill 配置。"""

from __future__ import annotations

from typing import cast
from uuid import UUID

from app.db import reader


class InvalidConfiguration(Exception):
    """输入不是可保存的阅读配置。"""


class ConfigurationMissing(Exception):
    """当前用户没有指定配置或绑定对象。"""


class ConfigurationConflict(Exception):
    """配置仍被其他阅读设置使用。"""


def _fields(body: object, accepted: set[str], create: bool) -> dict:
    """检查请求字段白名单及新建时的必填字段。"""
    if (
        not isinstance(body, dict)
        or body.keys() - accepted
        or (create and body.keys() != accepted)
    ):
        raise InvalidConfiguration("配置字段不符合要求。")
    return body


def _text(value: object, label: str, limit: int) -> str:
    """规范化名称或提示词，并检查长度和存储编码。"""
    if isinstance(value, str):
        cleaned = value.strip()
        try:
            cleaned.encode("utf-8")
        except UnicodeEncodeError:
            raise InvalidConfiguration(f"{label}包含无法保存的字符。") from None
        if 1 <= len(cleaned) <= limit and "\x00" not in cleaned:
            return cleaned
    raise InvalidConfiguration(f"{label}须包含 1 至 {limit} 个字符。")


def _identifier(value: object) -> str:
    """将合法 UUID 转为统一格式。"""
    if isinstance(value, str):
        try:
            return str(UUID(value))
        except ValueError:
            pass
    raise InvalidConfiguration("标识格式不符合要求。")


def _ids(value: object, *, required: bool) -> list[str]:
    """保留绑定顺序，同时拒绝空必填列表和重复标识。"""
    if not isinstance(value, list) or (required and not value):
        raise InvalidConfiguration("请选择有效的绑定。Agent 需要至少一项技能。")
    ids = [_identifier(item) for item in value]
    if len(set(ids)) != len(ids):
        raise InvalidConfiguration("绑定中不能有重复的标识。")
    return ids


def manage_skills(
    database_url: str, user_id: str, method: str, resource_id: str | None, body: object
) -> object:
    """校验并处理当前用户对 Skill 的管理请求。"""
    skill_id = None if resource_id is None else _identifier(resource_id)
    if method == "GET":
        if skill_id is None:
            return reader.list_skills(database_url, user_id)
        return reader.find_skill(database_url, user_id, skill_id)
    if method == "DELETE" and skill_id is not None:
        try:
            deleted = reader.delete_skill(database_url, user_id, skill_id)
        except reader.SkillInUse:
            raise ConfigurationConflict(
                "此技能仍被 Agent 使用。请先移除或更换绑定。"
            ) from None
        return {"deleted": True} if deleted else None
    if (
        skill_id is not None
        and reader.find_skill(database_url, user_id, skill_id) is None
    ):
        return None
    fields = _fields(body, {"name", "instructions"}, method == "POST")
    changes: reader.SkillChanges = {}
    if "name" in fields:
        changes["name"] = _text(fields["name"], "名称", 64)
    if "instructions" in fields:
        changes["instructions"] = _text(fields["instructions"], "技能提示词", 4000)
    return reader.save_skill(database_url, user_id, skill_id, changes)


def manage_agents(
    database_url: str, user_id: str, method: str, resource_id: str | None, body: object
) -> object:
    """校验并处理当前用户对 Agent 及其绑定的管理请求。"""
    agent_id = None if resource_id is None else _identifier(resource_id)
    if method == "GET":
        if agent_id is None:
            return reader.list_agents(database_url, user_id)
        return reader.find_agent(database_url, user_id, agent_id)
    if method == "DELETE" and agent_id is not None:
        return (
            {"deleted": True}
            if reader.delete_agent(database_url, user_id, agent_id)
            else None
        )
    if (
        agent_id is not None
        and reader.find_agent(database_url, user_id, agent_id) is None
    ):
        return None
    if method == "POST" and isinstance(body, dict):
        body = {"question_templates": [], **body}
    fields = _fields(
        body,
        {
            "name",
            "role_prompt",
            "scope_mode",
            "skill_ids",
            "paper_ids",
            "question_templates",
        },
        method == "POST",
    )
    changes: reader.AgentChanges = {}
    if "question_templates" in fields:
        templates = fields["question_templates"]
        if not isinstance(templates, list) or len(templates) > 5:
            raise InvalidConfiguration("问题模板最多五个。")
        changes["question_templates"] = [
            _text(item, "问题模板", 1000) for item in templates
        ]
    if "name" in fields:
        changes["name"] = _text(fields["name"], "名称", 64)
    if "role_prompt" in fields:
        changes["role_prompt"] = _text(fields["role_prompt"], "角色提示词", 4000)
    if "scope_mode" in fields:
        mode = fields["scope_mode"]
        if mode not in ("library", "selected"):
            raise InvalidConfiguration("请选择整个文献库或指定文献。")
        changes["scope_mode"] = cast(reader.ScopeMode, mode)
    if "skill_ids" in fields:
        changes["skill_ids"] = _ids(fields["skill_ids"], required=True)
    if "paper_ids" in fields:
        changes["paper_ids"] = _ids(fields["paper_ids"], required=False)
    try:
        return reader.save_agent(database_url, user_id, agent_id, changes)
    except reader.BindingMissing:
        raise ConfigurationMissing from None
    except reader.InvalidScope:
        raise InvalidConfiguration(
            "选择指定文献时至少绑定一篇，选择全库时清除指定文献。"
        ) from None
