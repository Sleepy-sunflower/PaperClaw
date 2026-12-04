"""用真实管理接口准备 Agent 和 Skill。"""

from tests.retrieval_helpers import authorization


def configurations(client, token, resource):
    response = client.get(f"/api/v1/{resource}", headers=authorization(token))
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "private, no-store"
    return response.json()["data"]


def create_skill(client, token, name, instructions):
    response = client.post(
        "/api/v1/skills",
        headers=authorization(token),
        json={"name": name, "instructions": instructions},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def create_agent(client, token, skill_ids, paper_ids=None, *, name="Custom Agent"):
    response = client.post(
        "/api/v1/agents",
        headers=authorization(token),
        json={
            "name": name,
            "role_prompt": "Custom Agent role",
            "skill_ids": skill_ids,
            "scope_mode": "library" if paper_ids is None else "selected",
            "paper_ids": paper_ids or [],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]
