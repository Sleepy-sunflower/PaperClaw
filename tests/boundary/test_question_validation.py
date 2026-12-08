"""问题参数的字符、类型及范围边界。"""

from tests.paper_helpers import register_and_login
from tests.question_helpers import answer_events, ask
from tests.retrieval_helpers import authorization, store_passages, vector_at


def test_question_input_has_explicit_boundaries(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: Question input has explicit boundaries"""
    token = register_and_login(retrieval_client, "boundary-qa")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "ready.pdf",
        [(1, "Evidence", vector_at())],
    )
    for question in (" 字 ", "字" * 1000):
        assert answer_events(ask(retrieval_client, token, question))[-1][1]["data"] == {
            "outcome": "answered",
            "keywords": [],
        }
    for invalid in (
        {},
        {"question": ""},
        {"question": " \n "},
        {"question": "字" * 1001},
        {"question": 1},
        {"question": "a", "paper_id": "bad id"},
        {"question": "a", "paper_id": 1},
        {"question": "a", "agent_id": "bad id"},
        {"question": "a", "agent_id": None},
        {"question": "a", "sources": []},
        ["a"],
    ):
        response = retrieval_client.post(
            "/api/v1/questions", headers=authorization(token), json=invalid
        )
        assert response.status_code == 400
        assert response.json()["code"] == "invalid_argument"
        assert response.json()["data"] is None
    assert len(chat_gateway.requests) == 2
