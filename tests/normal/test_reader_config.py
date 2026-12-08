"""个人 Agent、Skill 与本地证据范围。"""

import json

import psycopg
import pytest
from psycopg.errors import ForeignKeyViolation

from app.db.migrate import migrate_down, migrate_up
from tests.paper_helpers import register_and_login
from tests.question_helpers import answer_events, ask
from tests.reader_config_helpers import configurations, create_agent, create_skill
from tests.retrieval_helpers import authorization, store_passages, vector_at


def test_personal_configuration_migrates_and_provisions(
    retrieval_client, test_database_url
):
    """Scenario: Users edit their independently provisioned defaults"""
    client = retrieval_client
    existing = register_and_login(client, "config-existing")
    _, paper_id = store_passages(
        client,
        test_database_url,
        existing,
        "existing.pdf",
        [(2, "Existing", vector_at())],
    )
    migrate_down(test_database_url, "005_reader_configurations")
    try:
        with psycopg.connect(test_database_url) as connection:
            assert connection.execute("SELECT id FROM agents").fetchall() == [
                ("local-reader",)
            ]
            assert connection.execute("SELECT id FROM skills").fetchall() == [
                ("reading-guidance",)
            ]
            assert connection.execute(
                "SELECT id FROM papers WHERE id = %s", (paper_id,)
            ).fetchone()
    finally:
        migrate_up(test_database_url)

    (first,) = configurations(client, existing, "agents")
    migrate_up(test_database_url)
    assert configurations(client, existing, "agents") == [first]
    registered = register_and_login(client, "config-new")
    (other,) = configurations(client, registered, "agents")
    assert first["id"] != other["id"]
    assert first["role_prompt"] == other["role_prompt"]
    assert first["is_default"] and first["scope_mode"] == "library"
    assert first["skill_ids"] != other["skill_ids"]

    with psycopg.connect(test_database_url) as connection:
        (owner_id,) = connection.execute(
            "SELECT id FROM users WHERE username = 'config-existing'"
        ).fetchone()
        (foreign_id,) = connection.execute(
            "SELECT id FROM users WHERE username = 'config-new'"
        ).fetchone()
        with pytest.raises(ForeignKeyViolation), connection.transaction():
            connection.execute(
                "INSERT INTO agent_skills (user_id, agent_id, skill_id, position) VALUES (%s, %s, %s, 2)",
                (owner_id, first["id"], other["skill_ids"][0]),
            )
        with pytest.raises(ForeignKeyViolation), connection.transaction():
            connection.execute(
                "INSERT INTO agent_papers (user_id, agent_id, paper_id) VALUES (%s, %s, %s)",
                (foreign_id, other["id"], paper_id),
            )

    changed_role = client.patch(
        f"/api/v1/agents/{first['id']}",
        headers=authorization(existing),
        json={"role_prompt": "Private role"},
    )
    assert changed_role.status_code == 200
    skill = first["skill_ids"][0]
    edited_skill = client.patch(
        f"/api/v1/skills/{skill}",
        headers=authorization(existing),
        json={"instructions": "Private skill"},
    )
    assert edited_skill.status_code == 200
    assert configurations(client, registered, "agents") == [other]
    assert (
        configurations(client, registered, "skills")[0]["instructions"]
        != "Private skill"
    )
    new_token = client.post(
        "/api/v1/sessions",
        json={"username": "config-existing", "password": "password1"},
    ).json()["data"]["token"]
    assert (
        configurations(client, new_token, "agents")[0]["role_prompt"] == "Private role"
    )
    assert (
        configurations(client, new_token, "skills")[0]["instructions"]
        == "Private skill"
    )
    assert (
        client.delete(
            f"/api/v1/agents/{first['id']}", headers=authorization(new_token)
        ).status_code
        == 200
    )
    migrate_up(test_database_url)
    assert configurations(client, new_token, "agents") == []


def test_agent_binds_skills_and_a_specific_collection_of_papers(
    retrieval_client, test_database_url
):
    """Scenario: Agent binds skills and a specific collection of papers"""
    client = retrieval_client
    token = register_and_login(client, "config-multiple")
    skills = [create_skill(client, token, name, name)["id"] for name in ("A", "B")]
    papers = [
        store_passages(
            client, test_database_url, token, name + ".pdf", [(1, name, vector_at())]
        )[1]
        for name in ("first", "second")
    ]
    agent = create_agent(client, token, skills, papers)
    path = f"/api/v1/agents/{agent['id']}"
    assert agent["skill_ids"] == skills
    assert set(agent["paper_ids"]) == set(papers)
    assert client.get(path, headers=authorization(token)).json()["data"] == agent
    changed = client.patch(
        path,
        headers=authorization(token),
        json={"skill_ids": skills[::-1], "scope_mode": "library", "paper_ids": []},
    )
    assert changed.status_code == 200
    assert changed.json()["data"] == {
        **agent,
        "scope_mode": "library",
        "skill_ids": skills[::-1],
        "paper_ids": [],
    }


def test_deletion_respects_skill_and_paper_dependencies(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: Deletion respects skill and paper dependencies; Scenario: No relevant passage skips the chat model"""
    client = retrieval_client
    token = register_and_login(client, "config-delete")
    first = create_skill(client, token, "First", "one")["id"]
    second = create_skill(client, token, "Second", "two")["id"]
    file_id, paper_id = store_passages(
        client, test_database_url, token, "selected.pdf", [(1, "selected", vector_at())]
    )
    _, unscoped = store_passages(
        client, test_database_url, token, "unscoped.pdf", [(1, "unscoped", vector_at())]
    )
    agent = create_agent(client, token, [first, second], [paper_id])
    path = f"/api/v1/agents/{agent['id']}"
    for skill in (first, second):
        blocked = client.delete(f"/api/v1/skills/{skill}", headers=authorization(token))
        assert blocked.status_code == 409 and "绑定" in blocked.json()["message"]
    assert (
        client.delete(
            f"/api/v1/paper-files/{file_id}", headers=authorization(token)
        ).status_code
        == 200
    )
    remaining = client.get(path, headers=authorization(token)).json()["data"]
    assert remaining["scope_mode"] == "selected" and remaining["paper_ids"] == []
    assert (
        client.patch(
            path, headers=authorization(token), json={"name": "Empty scope"}
        ).status_code
        == 200
    )
    result = answer_events(ask(client, token, "Any evidence", agent_id=agent["id"]))
    assert result[0][1]["data"] == {"outcome": "no_match", "keywords": []} and len(result) == 1
    assert not chat_gateway.requests
    assert client.delete(path, headers=authorization(token)).status_code == 200
    assert (
        client.get(
            f"/api/v1/papers/{unscoped}", headers=authorization(token)
        ).status_code
        == 200
    )
    for skill in (first, second):
        assert (
            client.get(
                f"/api/v1/skills/{skill}", headers=authorization(token)
            ).status_code
            == 200
        )
        assert (
            client.delete(
                f"/api/v1/skills/{skill}", headers=authorization(token)
            ).status_code
            == 200
        )


def test_bound_collection_filters_and_uses_current_prompt_order(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: Bound collection retrieval excludes higher ranked papers; Scenario: Role and skill guide a bounded model request"""
    client = retrieval_client
    token = register_and_login(client, "config-scope")
    other = register_and_login(client, "config-other-scope")
    first = create_skill(client, token, "One", "EARLY PROMPT")["id"]
    second = create_skill(client, token, "Two", "LATE PROMPT")["id"]
    bound = [
        store_passages(
            client,
            test_database_url,
            token,
            title + ".pdf",
            [(2, title, vector_at(0.7))],
        )[1]
        for title in ("Bound A", "Bound B")
    ]
    for owner, title in [(token, "Outside"), (other, "Foreign")]:
        store_passages(
            client,
            test_database_url,
            owner,
            title + ".pdf",
            [(page, title, vector_at()) for page in range(1, 7)],
        )
    agent = create_agent(client, token, [first, second], bound)

    for latest in (False, True):
        response = answer_events(ask(client, token, "Evidence?", agent_id=agent["id"]))
        assert {source["paper_id"] for source in response[0][1]["data"]} == set(bound)
        request = chat_gateway.requests[-1]
        assert request["stream"] and request["max_tokens"] == 512
        system, message = request["messages"]
        parts = system["content"].split("\n\n")
        assert "本地证据规则" in parts[0]
        assert parts[1:] == [
            "Custom Agent role",
            "EARLY PROMPT",
            "EDITED" if latest else "LATE PROMPT",
        ]
        assert {
            passage["excerpt"] for passage in json.loads(message["content"])["passages"]
        } == {"Bound A", "Bound B"}
        if not latest:
            assert (
                client.patch(
                    f"/api/v1/skills/{second}",
                    headers=authorization(token),
                    json={"instructions": "EDITED"},
                ).status_code
                == 200
            )
