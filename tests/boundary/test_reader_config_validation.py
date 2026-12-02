"""个人配置文本的输入约定。"""

import json

from tests.paper_helpers import register_and_login
from tests.reader_config_helpers import configurations, create_skill
from tests.retrieval_helpers import authorization


def test_configuration_inputs_are_validated_and_rendered_as_text(retrieval_client):
    """Scenario: Configuration inputs are validated and rendered as text"""
    client = retrieval_client
    token = register_and_login(client, "config-boundary")
    headers = authorization(token)
    for payload in (
        {"name": " "},
        {"name": "a" * 65},
        {"instructions": "x" * 4001},
        {"instructions": 1},
        {"instructions": "\x00"},
        {"instructions": "\ud800"},
        {"user_id": "unknown"},
    ):
        result = client.post(
            "/api/v1/skills",
            headers={**headers, "Content-Type": "application/json"},
            content=json.dumps({"name": "Valid", "instructions": "Valid", **payload}),
        )
        assert result.status_code == 400, result.text
    text = "First <b>literal</b>\n" + "字" * (4000 - len("First <b>literal</b>\n"))
    saved = create_skill(client, token, "名" * 64, " " + text + " ")
    assert saved["instructions"] == text
    (agent,) = configurations(client, token, "agents")
    path = f"/api/v1/agents/{agent['id']}"
    for invalid in (" ", "a" * 4001, False):
        assert (
            client.patch(
                path, headers=headers, json={"role_prompt": invalid}
            ).status_code
            == 400
        )
    assert (
        client.patch(path, headers=headers, json={"role_prompt": text}).json()["data"][
            "role_prompt"
        ]
        == text
    )
