"""授权拒绝、嵌入故障与对话流中断。"""

import httpx
import psycopg
import pytest
from uuid import uuid4

from tests.paper_helpers import register_and_login
from tests.question_helpers import answer_events, ask
from tests.retrieval_helpers import authorization, store_passages, vector_at


@pytest.mark.parametrize(
    "dependency",
    [
        "app.services.questions.has_ready_passages",
        "app.services.reader_evidence.lexical_hits",
        "app.services.reader_evidence.neighboring_chunks",
    ],
)
def test_database_retrieval_outages_return_unavailable(
    retrieval_client, test_database_url, chat_gateway, monkeypatch, dependency
):
    """Scenario: Retrieval outage is distinct from insufficient evidence"""
    token = register_and_login(retrieval_client, "reader-outage")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "ready.pdf",
        [(1, "evidence", vector_at())],
    )

    def unavailable(*args, **kwargs):
        raise psycopg.OperationalError("private connection details")

    monkeypatch.setattr(dependency, unavailable)
    response = ask(retrieval_client, token, "evidence")
    assert response.status_code == 503
    assert response.json()["code"] == "unavailable"
    assert response.json()["data"] is None
    assert "private connection details" not in response.text
    assert not chat_gateway.requests


def test_missing_or_invalid_token_cannot_ask(
    retrieval_client, chat_gateway, monkeypatch
):
    """Scenario: Missing or invalid token cannot ask"""
    monkeypatch.setattr(
        "app.services.search.send_embedding",
        lambda *a, **k: pytest.fail("called embedding"),
    )
    for headers in ({}, authorization("invalid")):
        response = retrieval_client.post(
            "/api/v1/questions", headers=headers, content="{"
        )
        assert response.status_code == 401
        assert response.headers["cache-control"] == "private, no-store"
        assert response.json()["code"] == "unauthenticated"
        assert response.json()["data"] is None
    assert not chat_gateway.requests


def test_foreign_and_absent_question_scopes_are_indistinguishable(
    retrieval_client, test_database_url, chat_gateway, monkeypatch
):
    """Scenario: Foreign and absent question scopes are indistinguishable"""
    token = register_and_login(retrieval_client, "scope-reader")
    other = register_and_login(retrieval_client, "scope-owner")
    _, foreign = store_passages(
        retrieval_client,
        test_database_url,
        other,
        "foreign.pdf",
        [(1, "Private", vector_at())],
    )
    removed_file, removed = store_passages(
        retrieval_client,
        test_database_url,
        token,
        "removed.pdf",
        [(1, "Removed", vector_at())],
    )
    assert (
        retrieval_client.delete(
            f"/api/v1/paper-files/{removed_file}", headers=authorization(token)
        ).status_code
        == 200
    )
    monkeypatch.setattr(
        "app.services.search.send_embedding",
        lambda *a, **k: pytest.fail("called embedding"),
    )
    answers = []
    for paper_id in (foreign, removed, str(uuid4())):
        response = ask(retrieval_client, token, "What is written?", paper_id=paper_id)
        assert response.status_code == 404
        answer = response.json()
        assert answer.pop("request_id") == response.headers["x-request-id"]
        answers.append(answer)
    assert answers == [{"code": "not_found", "message": "not found", "data": None}] * 3
    assert not chat_gateway.requests


@pytest.mark.parametrize("fault", ["missing", "request", "invalid"])
def test_retrieval_outage_is_distinct_from_insufficient_evidence(
    retrieval_client, test_database_url, chat_gateway, monkeypatch, fault
):
    """Scenario: Retrieval outage is distinct from insufficient evidence"""
    token = register_and_login(retrieval_client, "outage-reader")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "ready.pdf",
        [(1, "Evidence", vector_at())],
    )

    def embed(*args, **kwargs):
        if fault == "request":
            raise httpx.ReadTimeout("internal connection detail")
        return [1.0]

    monkeypatch.setattr("app.services.search.send_embedding", embed)
    if fault == "missing":
        monkeypatch.delenv("EMBEDDING_API_KEY")
    response = ask(retrieval_client, token, "Question")
    assert response.status_code == 503
    assert response.json()["code"] == "unavailable"
    assert response.json()["data"] is None
    assert "资料里没有相关内容" not in response.text
    assert not chat_gateway.requests


@pytest.mark.parametrize(
    "fault", ["missing", "rejected", "timeout", "truncated", "empty"]
)
def test_gateway_configuration_and_stream_interruptions_are_reported_safely(
    retrieval_client, test_database_url, chat_gateway, monkeypatch, capsys, fault
):
    """Scenario: Gateway configuration and stream interruptions are reported safely"""
    token = register_and_login(retrieval_client, "failure-reader")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "ready.pdf",
        [(1, "Evidence", vector_at())],
    )
    if fault == "missing":
        monkeypatch.delenv("LLM_MODEL")
    if fault == "rejected":
        chat_gateway.status = 502
    if fault == "timeout":
        chat_gateway.timeout = True
    if fault == "truncated":
        chat_gateway.done = False
    if fault == "empty":
        chat_gateway.texts = []
    response = ask(retrieval_client, token, "Confidential question")
    if fault == "missing":
        assert response.status_code == 503
        assert response.json()["code"] == "unavailable"
        assert response.json()["data"] is None
        assert not chat_gateway.requests
    else:
        events = answer_events(response)
        expected = {"rejected": [], "empty": ["sources"]}.get(
            fault, ["sources", "delta", "delta"]
        )
        assert [name for name, _ in events] == [*expected, "error"]
        assert events[-1][1]["code"] == "unavailable"
        assert events[-1][1]["data"] is None
        assert chat_gateway.closed == 1
    logs = capsys.readouterr()
    for private in (
        "chat-private.example",
        "chat-private-key",
        "chat-private-model",
        "private upstream diagnostics",
        "Confidential question",
    ):
        assert private not in response.text + logs.out + logs.err
