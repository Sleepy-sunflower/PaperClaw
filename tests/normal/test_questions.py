"""本地问答的出处、范围和流事件。"""

import asyncio
import json
from contextlib import aclosing

import psycopg

from app.api.questions import _encode_events
from app.services.questions import prepare_answer
from tests.paper_helpers import register_and_login, upload_pdf
from tests.question_helpers import answer_events, ask
from tests.retrieval_helpers import store_passages, vector_at


def test_single_paper_retrieval_filters_before_ranking(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: Single paper retrieval filters before ranking"""
    token = register_and_login(retrieval_client, "single-reader")
    other = register_and_login(retrieval_client, "single-other")
    file_id, selected = store_passages(
        retrieval_client,
        test_database_url,
        token,
        "selected.pdf",
        [(2, "Selected", vector_at(0.55))],
    )
    for owner, name in [(token, "unselected.pdf"), (other, "foreign.pdf")]:
        store_passages(
            retrieval_client,
            test_database_url,
            owner,
            name,
            [(page, name, vector_at()) for page in range(1, 7)],
        )
    events = answer_events(
        ask(retrieval_client, token, "What is supported?", paper_id=selected)
    )
    (source,) = events[0][1]["data"]
    assert source["paper_id"] == selected
    assert source["file_id"] == file_id
    assert source["page"] == 2
    assert json.loads(chat_gateway.requests[0]["messages"][1]["content"])[
        "passages"
    ] == [{"source_index": 1, "excerpt": "Selected"}]


def test_whole_library_retrieves_only_the_current_users_ready_passages(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: Whole library retrieves only the current user's ready passages"""
    token = register_and_login(retrieval_client, "library-reader")
    other = register_and_login(retrieval_client, "library-other")
    _, first = store_passages(
        retrieval_client,
        test_database_url,
        token,
        "first.pdf",
        [(page, f"Own {page}", vector_at(0.9)) for page in range(1, 6)],
    )
    _, second = store_passages(
        retrieval_client,
        test_database_url,
        token,
        "second.pdf",
        [(1, "Best", vector_at(1)), (2, "Too far", vector_at(0.2))],
    )
    store_passages(
        retrieval_client,
        test_database_url,
        other,
        "foreign.pdf",
        [(page, "Private", vector_at(1)) for page in range(1, 7)],
    )
    assert (
        upload_pdf(retrieval_client, token, b"%PDF-pending", "pending.pdf").status_code
        == 202
    )
    for fields in ({}, {"paper_id": None}):
        stream = ask(retrieval_client, token, "Question", **fields)
        for private in ("chat-private.example", "chat-private-key", "chat-private-model"):
            assert private not in stream.text
        response = answer_events(stream)
        assert response[0][0] == "sources"
        sources = response[0][1]["data"]
        assert [source["paper_id"] for source in sources] == [
            second,
            first,
            first,
            first,
            first,
        ]
        assert [source["excerpt"] for source in sources] == [
            "Best",
            "Own 1",
            "Own 2",
            "Own 3",
            "Own 4",
        ]
    assert len(chat_gateway.requests) == 2
    for request in chat_gateway.requests:
        assert "Private" not in request["messages"][1]["content"]
        assert "Too far" not in request["messages"][1]["content"]


def test_no_relevant_passage_skips_the_chat_model(
    retrieval_client, test_database_url, chat_gateway, monkeypatch
):
    """Scenario: No relevant passage skips the chat model"""
    token = register_and_login(retrieval_client, "no-match-reader")
    monkeypatch.delenv("LLM_API_KEY")
    for with_paper in (False, True):
        if with_paper:
            store_passages(
                retrieval_client,
                test_database_url,
                token,
                "off-topic.pdf",
                [(1, "Irrelevant", vector_at(0.1))],
            )
        ((name, body),) = answer_events(ask(retrieval_client, token, "Question"))
        assert name == "done"
        assert body["data"] == {"outcome": "no_match"}
        assert body["message"] == "资料里没有相关内容"
    assert not chat_gateway.requests


def test_role_and_skill_guide_a_bounded_model_request(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: Role and skill guide a bounded model request"""
    token = register_and_login(retrieval_client, "guided-reader")
    text = 'Original <text> with "[1]"'
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "guidance.pdf",
        [(2, text, vector_at())],
    )
    answer_events(ask(retrieval_client, token, "  怎么看证据？  "))
    (request,) = chat_gateway.requests
    assert request["stream"] is True and request["max_tokens"] == 512
    system, user = request["messages"]
    assert system["role"] == "system" and user["role"] == "user"
    assert all(
        term in system["content"]
        for term in ("阅读助手", "主张", "证据", "局限", "[1]")
    )
    assert json.loads(user["content"]) == {
        "question": "怎么看证据？",
        "passages": [{"source_index": 1, "excerpt": text}],
    }


def test_a_second_question_excludes_the_first_exchange(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: A second question excludes the first exchange"""
    token = register_and_login(retrieval_client, "repeat-reader")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "evidence.pdf",
        [(1, "Evidence", vector_at())],
    )
    chat_gateway.texts = ["First supplied answer"]
    answer_events(ask(retrieval_client, token, "First question"))
    chat_gateway.texts = ["Second supplied answer"]
    answer_events(ask(retrieval_client, token, "Second question"))
    assert len(chat_gateway.requests) == 2
    second = chat_gateway.requests[1]["messages"]
    assert len(second) == 2
    assert json.loads(second[1]["content"])["question"] == "Second question"
    assert "First" not in json.dumps(second)
    with psycopg.connect(test_database_url) as conn:
        assert conn.execute(
            "SELECT to_regclass('questions'), to_regclass('answers')"
        ).fetchone() == (None, None)


def test_sources_arrive_before_incrementally_delivered_answer_text(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: Sources arrive before incrementally delivered answer text"""
    token = register_and_login(retrieval_client, "stream-reader")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "stream.pdf",
        [(2, "Source", vector_at())],
    )
    events = answer_events(ask(retrieval_client, token, "Question"))
    assert [name for name, _ in events] == ["sources", "delta", "delta", "done"]
    assert [body["data"]["text"] for _, body in events[1:3]] == chat_gateway.texts
    (source,) = events[0][1]["data"]
    assert source["source_index"] == 1
    assert source["excerpt"] == "Source"
    assert events[-1][1]["data"] == {"outcome": "answered"}
    assert chat_gateway.closed == 1


def test_disconnect_releases_the_upstream_stream(
    retrieval_client, test_database_url, chat_gateway
):
    """Scenario: Disconnect releases the upstream stream"""
    token = register_and_login(retrieval_client, "disconnect-reader")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "disconnect.pdf",
        [(2, "Source", vector_at())],
    )
    with psycopg.connect(test_database_url) as conn:
        (user_id,) = conn.execute(
            "SELECT id FROM users WHERE username = 'disconnect-reader'"
        ).fetchone()
    prepared = prepare_answer(test_database_url, str(user_id), "Question", None)

    async def leave():
        async with aclosing(_encode_events(prepared, "r-id")) as events:
            assert (await anext(events)).startswith("event: sources\n")
            assert (await anext(events)).startswith("event: delta\n")
            assert chat_gateway.closed == 0

    asyncio.run(leave())
    assert chat_gateway.closed == 1
