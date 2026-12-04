"""检索输入边界。"""

import pytest

from tests.paper_helpers import register_and_login
from tests.retrieval_helpers import search, vector_at


@pytest.mark.parametrize("mode", ["keyword", "vector"])
@pytest.mark.parametrize(
    ("query", "status"),
    [(None, 400), (" \t ", 400), (" z ", 200), ("界" * 200, 200), ("界" * 201, 400)],
)
def test_query_length_boundaries(retrieval_client, monkeypatch, mode, query, status):
    """Scenario: Query length boundaries"""
    calls = []

    def embed(*args, timeout):
        calls.append(args[-1])
        return vector_at()

    monkeypatch.setattr("app.services.search.send_embedding", embed)
    token = register_and_login(retrieval_client, "boundary-reader")
    response = search(retrieval_client, token, query, mode)
    assert response.status_code == status
    assert response.headers["cache-control"] == "private, no-store"
    assert response.json()["code"] == ("ok" if status == 200 else "invalid_argument")
    assert response.json()["data"] == ([] if status == 200 else None)
    assert calls == ([query.strip()] if status == 200 and mode == "vector" else [])
