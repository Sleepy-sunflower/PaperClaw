"""配置及问答范围的失败和授权边界。"""

from uuid import uuid4

import psycopg

from tests.paper_helpers import register_and_login
from tests.question_helpers import answer_events, ask
from tests.reader_config_helpers import configurations, create_agent
from tests.retrieval_helpers import authorization, store_passages, vector_at


def _without_request_id(response):
    return {key: value for key, value in response.json().items() if key != "request_id"}


def test_configuration_access_does_not_reveal_another_account(retrieval_client, capsys):
    """Scenario: Configuration access does not reveal another account"""
    client = retrieval_client
    owner = register_and_login(client, "config-owner")
    other = register_and_login(client, "config-other")
    for resource in ("agents", "skills"):
        path = f"/api/v1/{resource}"
        (owner_record,) = configurations(client, owner, resource)
        (other_record,) = configurations(client, other, resource)
        assert owner_record["id"] != other_record["id"]
        foreign_path = path + "/" + other_record["id"]
        missing_path = path + "/" + str(uuid4())
        for method, target in [
            ("GET", path),
            ("POST", path),
            ("GET", foreign_path),
            ("PATCH", foreign_path),
            ("DELETE", foreign_path),
        ]:
            response = client.request(method, target)
            assert response.status_code == 401
            assert response.headers["cache-control"] == "private, no-store"
        for method in ("GET", "PATCH", "DELETE"):
            payload = (
                {"json": {"name": "secret sent in edit"}} if method == "PATCH" else {}
            )
            foreign = client.request(
                method, foreign_path, headers=authorization(owner), **payload
            )
            missing = client.request(
                method, missing_path, headers=authorization(owner), **payload
            )
            assert foreign.status_code == missing.status_code == 404
            assert _without_request_id(foreign) == _without_request_id(missing)
        assert configurations(client, other, resource) == [other_record]
    assert "secret sent in edit" not in capsys.readouterr().out


def test_invalid_bindings_do_not_overwrite_a_saved_configuration(
    retrieval_client, test_database_url
):
    """Scenario: Invalid bindings do not overwrite a saved configuration"""
    client = retrieval_client
    token = register_and_login(client, "edit-owner")
    foreign = register_and_login(client, "edit-foreign")
    (owner_agent,) = configurations(client, token, "agents")
    owner_skill = owner_agent["skill_ids"][0]
    foreign_skill = configurations(client, foreign, "skills")[0]["id"]
    _, foreign_paper = store_passages(
        client,
        test_database_url,
        foreign,
        "forbidden.pdf",
        [(1, "Foreign", vector_at())],
    )
    _, ready = store_passages(
        client, test_database_url, token, "own.pdf", [(1, "Own", vector_at())]
    )
    _, unready = store_passages(
        client, test_database_url, token, "pending.pdf", [(1, "Pending", vector_at())]
    )
    with psycopg.connect(test_database_url) as connection:
        connection.execute(
            "UPDATE ingest_tasks SET status = '处理中' WHERE paper_id = %s", (unready,)
        )
    path = f"/api/v1/agents/{owner_agent['id']}"
    for payload, status in [
        ({"skill_ids": [owner_skill, owner_skill.upper()]}, 400),
        ({"skill_ids": []}, 400),
        ({"skill_ids": [owner_skill, foreign_skill]}, 404),
        ({"scope_mode": "selected", "paper_ids": [ready, ready]}, 400),
        ({"scope_mode": "selected", "paper_ids": [foreign_paper]}, 404),
        ({"scope_mode": "selected", "paper_ids": [unready]}, 404),
        ({"scope_mode": "selected", "paper_ids": []}, 400),
        ({"paper_ids": [ready]}, 400),
    ]:
        rejected = client.patch(
            path,
            headers=authorization(token),
            json={"role_prompt": "Must not change", **payload},
        )
        assert rejected.status_code == status, rejected.text
        assert (
            client.get(path, headers=authorization(token)).json()["data"] == owner_agent
        )


def test_legacy_question_requests_resolve_the_personal_default(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: Legacy question requests resolve the personal default; Scenario: Foreign and absent question scopes are indistinguishable"""
    client = retrieval_client
    token = register_and_login(client, "legacy-agent")
    foreign = register_and_login(client, "foreign-agent")
    (own,) = configurations(client, token, "agents")
    (other,) = configurations(client, foreign, "agents")
    _, ready = store_passages(
        client, test_database_url, token, "allowed.pdf", [(1, "Allowed", vector_at())]
    )
    _, blocked = store_passages(
        client, test_database_url, token, "outside.pdf", [(1, "Blocked", vector_at())]
    )
    path = f"/api/v1/agents/{own['id']}"
    assert (
        client.patch(
            path,
            headers=authorization(token),
            json={"scope_mode": "selected", "paper_ids": [ready]},
        ).status_code
        == 200
    )
    create_agent(client, token, own["skill_ids"])
    response = answer_events(ask(client, token, "evidence", paper_id=ready))
    assert {source["paper_id"] for source in response[0][1]["data"]} == {ready}
    assert ask(client, token, "evidence", paper_id=blocked).status_code == 404
    assert client.delete(path, headers=authorization(token)).status_code == 200
    responses = [
        ask(client, token, "evidence", **params)
        for params in (
            {},
            {"agent_id": own["id"]},
            {"agent_id": other["id"]},
            {"agent_id": str(uuid4())},
        )
    ]
    assert all(response.status_code == 404 for response in responses)
    assert all(
        _without_request_id(response) == _without_request_id(responses[0])
        for response in responses
    )
    assert len(chat_gateway.requests) == 1
