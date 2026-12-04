"""认证、检索方式和嵌入服务的失败场景。"""

import httpx
import pytest

from tests.paper_helpers import register_and_login
from tests.retrieval_helpers import search, store_passages, vector_at


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid"}])
def test_missing_or_invalid_token_cannot_search(retrieval_client, headers):
    """Scenario: Missing or invalid token cannot search"""
    response = retrieval_client.get("/api/v1/search?mode=fuzzy", headers=headers)
    assert response.status_code == 401
    assert response.json() == {
        "code": "unauthenticated",
        "message": "未登录",
        "data": None,
        "request_id": response.headers["x-request-id"],
    }
    assert response.headers["cache-control"] == "private, no-store"


@pytest.mark.parametrize("mode", ["fuzzy", ""])
def test_unknown_mode_is_rejected(retrieval_client, monkeypatch, mode):
    """Scenario: Unknown mode is rejected"""
    monkeypatch.setattr("app.services.search.send_embedding", fail_if_called)
    token = register_and_login(retrieval_client, "invalid-mode-reader")
    response = search(retrieval_client, token, "正文", mode)
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_argument"
    assert response.json()["data"] is None


@pytest.mark.parametrize(
    "fault", ["missing", "timeout", "upstream", "short", "nonfinite", "nonnumeric"]
)
def test_embedding_failure_is_not_an_empty_result(
    retrieval_client,
    test_database_url,
    monkeypatch,
    capsys,
    fault,
):
    """Scenario: Embedding failure is not an empty result"""
    token = register_and_login(retrieval_client, "embedding-failure-reader")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "private.pdf",
        [(1, "private keyword query", vector_at())],
    )

    def post(url, *, headers, json, timeout):
        assert timeout == 10
        request = httpx.Request("POST", url, headers=headers, json=json)
        if fault == "timeout":
            raise httpx.ReadTimeout(url, request=request)
        if fault == "upstream":
            return httpx.Response(502, request=request, text=url)
        if fault == "nonfinite":
            return httpx.Response(
                200,
                request=request,
                content='{"data":[{"embedding":[' + ",".join(["1e999"] * 2048) + "]}]}",
            )
        values = [0.2] if fault == "short" else ["bad value"] * 2048
        return httpx.Response(
            200, request=request, json={"data": [{"embedding": values}]}
        )

    monkeypatch.setattr("app.adapters.embeddings.httpx.post", post)
    if fault == "missing":
        monkeypatch.delenv("EMBEDDING_API_KEY")
        monkeypatch.setattr("app.services.search.send_embedding", fail_if_called)
    response = search(retrieval_client, token, "private keyword query")
    assert response.status_code == 503
    assert response.json()["code"] == "unavailable"
    assert response.json()["data"] is None
    assert (
        "尚未配置" if fault == "missing" else "未能返回有效结果"
    ) in response.json()["message"]
    assert response.headers["cache-control"] == "private, no-store"
    logs = capsys.readouterr()
    output = response.text + logs.out + logs.err
    for private in (
        "private-embedding.example",
        "private-embedding-key",
        "private-embedding-model",
        "private keyword query",
        "private.pdf",
    ):
        assert private not in output


def test_keyword_search_survives_embedding_outage(
    retrieval_client, test_database_url, monkeypatch
):
    """Scenario: Keyword search survives embedding outage"""
    monkeypatch.setattr("app.services.search.send_embedding", fail_if_called)
    monkeypatch.setattr("app.services.search.load_embedding_settings", fail_if_called)
    token = register_and_login(retrieval_client, "offline-reader")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "study.pdf",
        [(1, "数学", vector_at(-1))],
    )
    response = search(retrieval_client, token, "数学", "keyword")
    assert response.status_code == 200
    assert [hit["excerpt"] for hit in response.json()["data"]] == ["数学"]


def fail_if_called(*args, **kwargs):
    pytest.fail("该请求不应调用嵌入服务或读取其配置")
