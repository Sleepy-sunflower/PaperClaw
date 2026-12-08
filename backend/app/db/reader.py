"""读写个人阅读配置及其绑定。"""

from __future__ import annotations

from typing import Literal, TypedDict, cast
from uuid import uuid4

import psycopg
from psycopg.errors import ForeignKeyViolation
from psycopg.rows import dict_row

ScopeMode = Literal["library", "selected"]


class SkillChanges(TypedDict, total=False):
    name: str
    instructions: str


class SkillRecord(TypedDict):
    id: str
    name: str
    instructions: str


class AgentChanges(TypedDict, total=False):
    name: str
    role_prompt: str
    question_templates: list[str]
    scope_mode: ScopeMode
    skill_ids: list[str]
    paper_ids: list[str]


class AgentRecord(TypedDict):
    id: str
    name: str
    role_prompt: str
    question_templates: list[str]
    scope_mode: ScopeMode
    is_default: bool
    skill_ids: list[str]
    paper_ids: list[str]


class QuestionAgent(AgentRecord):
    instructions: list[str]


class BindingMissing(Exception):
    """绑定对象不存在、属于他人或尚未入库。"""


class InvalidScope(Exception):
    """保存的范围与文献绑定不相符。"""


class SkillInUse(Exception):
    """有 Agent 正在使用该 Skill。"""


_AGENT_FIELDS = """
    SELECT a.id, a.name, a.role_prompt, a.scope_mode, a.is_default, a.question_templates,
           ARRAY[a.skill_id] || ARRAY(
               SELECT s.skill_id FROM agent_skills AS s
               WHERE s.user_id = a.user_id AND s.agent_id = a.id ORDER BY s.position
           ) AS skill_ids,
           ARRAY(
               SELECT p.paper_id::text FROM agent_papers AS p
               WHERE p.user_id = a.user_id AND p.agent_id = a.id ORDER BY p.paper_id
           ) AS paper_ids
    FROM agents AS a
    WHERE a.user_id = %(user_id)s
"""


def list_skills(database_url: str, user_id: str) -> list[SkillRecord]:
    """按创建顺序返回用户自己的 Skill。"""
    with psycopg.connect(database_url, row_factory=dict_row) as connection:
        rows = connection.execute(
            "SELECT id, name, instructions FROM skills WHERE user_id = %s ORDER BY created_at, id",
            (user_id,),
        ).fetchall()
    return cast(list[SkillRecord], rows)


def find_skill(database_url: str, user_id: str, skill_id: str) -> SkillRecord | None:
    """按归属和标识查找 Skill。"""
    with psycopg.connect(database_url, row_factory=dict_row) as connection:
        row = connection.execute(
            "SELECT id, name, instructions FROM skills WHERE user_id = %s AND id = %s",
            (user_id, skill_id),
        ).fetchone()
    return cast(SkillRecord | None, row)


def save_skill(
    database_url: str, user_id: str, skill_id: str | None, changes: SkillChanges
) -> SkillRecord | None:
    """新建 Skill 或更新已有 Skill，保留未传入的字段。"""
    with psycopg.connect(database_url, row_factory=dict_row) as connection:
        if skill_id is None:
            row = connection.execute(
                """
                INSERT INTO skills (id, user_id, name, instructions) VALUES (%s, %s, %s, %s)
                RETURNING id, name, instructions
                """,
                (str(uuid4()), user_id, changes["name"], changes["instructions"]),
            ).fetchone()
        else:
            row = connection.execute(
                """
                UPDATE skills SET name = COALESCE(%s, name), instructions = COALESCE(%s, instructions)
                WHERE user_id = %s AND id = %s RETURNING id, name, instructions
                """,
                (changes.get("name"), changes.get("instructions"), user_id, skill_id),
            ).fetchone()
    return cast(SkillRecord | None, row)


def delete_skill(database_url: str, user_id: str, skill_id: str) -> bool:
    """删除本人未被引用的 Skill，仍有绑定时报告冲突。"""
    try:
        with psycopg.connect(database_url) as connection:
            return (
                connection.execute(
                    "DELETE FROM skills WHERE user_id = %s AND id = %s",
                    (user_id, skill_id),
                ).rowcount
                == 1
            )
    except ForeignKeyViolation:
        raise SkillInUse from None


def list_agents(database_url: str, user_id: str) -> list[AgentRecord]:
    """返回本人的 Agent 及绑定，将初始 Agent 排在首位。"""
    with psycopg.connect(database_url, row_factory=dict_row) as connection:
        rows = connection.execute(
            _AGENT_FIELDS + " ORDER BY a.is_default DESC, a.created_at, a.id",
            {"user_id": user_id},
        ).fetchall()
    return cast(list[AgentRecord], rows)


def _agent_row(connection, user_id: str, agent_id: str) -> AgentRecord | None:
    """在给定连接上读取指定 Agent 及其绑定。"""
    row = connection.execute(
        _AGENT_FIELDS + " AND a.id = %(agent_id)s",
        {"user_id": user_id, "agent_id": agent_id},
    ).fetchone()
    return cast(AgentRecord | None, row)


def find_agent(database_url: str, user_id: str, agent_id: str) -> AgentRecord | None:
    """查找属于该用户的单项 Agent。"""
    with psycopg.connect(database_url, row_factory=dict_row) as connection:
        return _agent_row(connection, user_id, agent_id)


def load_question_agent(
    database_url: str, user_id: str, agent_id: str | None
) -> QuestionAgent | None:
    """用同一 SQL 快照读取选定的 Agent 和各段技能正文。"""
    selector = "a.is_default" if agent_id is None else "a.id = %(agent_id)s"
    with psycopg.connect(database_url, row_factory=dict_row) as connection:
        row = connection.execute(
            f"""
            WITH selected AS ({_AGENT_FIELDS} AND {selector})
            SELECT selected.*, ARRAY(
                SELECT s.instructions
                FROM unnest(selected.skill_ids) WITH ORDINALITY AS binding(id, position)
                JOIN skills AS s ON s.id = binding.id AND s.user_id = %(user_id)s
                ORDER BY binding.position
            ) AS instructions
            FROM selected
            """,
            {"user_id": user_id, "agent_id": agent_id},
        ).fetchone()
    return cast(QuestionAgent | None, row)


def save_agent(
    database_url: str, user_id: str, agent_id: str | None, changes: AgentChanges
) -> AgentRecord | None:
    """串行保存同一 Agent 的更新，任何绑定失败都会回滚。"""
    try:
        with psycopg.connect(database_url, row_factory=dict_row) as connection:
            previous = None
            if agent_id is not None:
                locked = connection.execute(
                    "SELECT id FROM agents WHERE user_id = %s AND id = %s FOR UPDATE",
                    (user_id, agent_id),
                ).fetchone()
                if locked is None:
                    return None
                previous = _agent_row(connection, user_id, agent_id)

            values = {**(previous or {}), **changes}
            scope_changed = (
                previous is None or "scope_mode" in changes or "paper_ids" in changes
            )
            skills_changed = previous is None or "skill_ids" in changes
            if scope_changed:
                _check_papers(
                    connection, user_id, values["scope_mode"], values["paper_ids"]
                )
            if skills_changed:
                _check_skills(connection, user_id, values["skill_ids"])
            fields = (
                values["name"],
                values["role_prompt"],
                values["question_templates"],
                values["scope_mode"],
                values["skill_ids"][0],
            )
            if agent_id is None:
                agent_id = str(uuid4())
                connection.execute(
                    "INSERT INTO agents (name, role_prompt, question_templates, scope_mode, skill_id, user_id, id) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (*fields, user_id, agent_id),
                )
            else:
                connection.execute(
                    "UPDATE agents SET name = %s, role_prompt = %s, question_templates = %s, scope_mode = %s, skill_id = %s WHERE user_id = %s AND id = %s",
                    (*fields, user_id, agent_id),
                )
            if skills_changed:
                connection.execute(
                    "DELETE FROM agent_skills WHERE user_id = %s AND agent_id = %s",
                    (user_id, agent_id),
                )
                connection.execute(
                    """
                    INSERT INTO agent_skills (user_id, agent_id, skill_id, position)
                    SELECT %s, %s, skill_id, position + 1
                    FROM unnest(%s::text[]) WITH ORDINALITY AS binding(skill_id, position)
                    """,
                    (user_id, agent_id, values["skill_ids"][1:]),
                )
            if scope_changed:
                connection.execute(
                    "DELETE FROM agent_papers WHERE user_id = %s AND agent_id = %s",
                    (user_id, agent_id),
                )
                connection.execute(
                    """
                    INSERT INTO agent_papers (user_id, agent_id, paper_id)
                    SELECT %s, %s, unnest(%s::uuid[])
                    """,
                    (user_id, agent_id, values["paper_ids"]),
                )
            return _agent_row(connection, user_id, agent_id)
    except ForeignKeyViolation:
        raise BindingMissing from None


def _check_skills(connection, user_id: str, skill_ids: list[str]) -> None:
    """验证 Skill 都属于当前用户，并在保存绑定期间保护引用。"""
    rows = connection.execute(
        "SELECT id FROM skills WHERE user_id = %s AND id = ANY(%s::text[]) FOR KEY SHARE",
        (user_id, skill_ids),
    ).fetchall()
    if len(rows) != len(skill_ids):
        raise BindingMissing


def _check_papers(
    connection, user_id: str, scope_mode: str, paper_ids: list[str]
) -> None:
    """核对范围模式及文献归属，锁定本次绑定的已入库文献。"""
    if (scope_mode == "selected") != bool(paper_ids):
        raise InvalidScope
    if not paper_ids:
        return
    rows = connection.execute(
        """
        SELECT p.id FROM papers AS p
        WHERE p.user_id = %(user_id)s AND p.id = ANY(%(ids)s::uuid[])
          AND EXISTS (
              SELECT 1 FROM ingest_tasks AS t
              WHERE t.paper_id = p.id AND t.user_id = %(user_id)s AND t.status = '已可检索'
          )
        FOR KEY SHARE OF p
        """,
        {"user_id": user_id, "ids": paper_ids},
    ).fetchall()
    if len(rows) != len(paper_ids):
        raise BindingMissing


def delete_agent(database_url: str, user_id: str, agent_id: str) -> bool:
    """删除本人 Agent，由外键级联清除其绑定。"""
    with psycopg.connect(database_url) as connection:
        return (
            connection.execute(
                "DELETE FROM agents WHERE user_id = %s AND id = %s", (user_id, agent_id)
            ).rowcount
            == 1
        )
