"""为需要真实连接的用例启动一个独立的测试数据库。"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.db.migrate import migrate_up
from app.main import create_app
from tests.gate_database import temporary_database
from tests.paper_helpers import reset_database
from tests.question_helpers import ChatGateway
from tests.retrieval_helpers import vector_at

@pytest.fixture(scope="session")
def test_database_url() -> Iterator[str]:
    """启动 paperclaw_test，与 Compose 里的应用库不是同一个。"""
    supplied_url = os.environ.get("PAPERCLAW_TEST_DATABASE_URL")
    if supplied_url:
        yield supplied_url
        return
    with temporary_database() as url:
        yield url


@pytest.fixture
def retrieval_client(monkeypatch, test_database_url: str) -> Iterator[TestClient]:
    """每个检索场景使用独立测试库和受控嵌入配置。"""
    migrate_up(test_database_url)
    reset_database(test_database_url)
    monkeypatch.setenv("DATABASE_URL", test_database_url)
    monkeypatch.setenv("EMBEDDING_BASE_URL", "https://private-embedding.example")
    monkeypatch.setenv("EMBEDDING_API_KEY", "private-embedding-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "private-embedding-model")
    monkeypatch.setenv("EMBEDDING_DIM", "2048")
    try:
        with TestClient(create_app()) as client:
            yield client
    finally:
        reset_database(test_database_url)


@pytest.fixture
def chat_gateway(monkeypatch) -> ChatGateway:
    """注入受控对话流和嵌入配置，测试不访问实际网关。"""
    monkeypatch.setenv("LLM_BASE_URL", "https://chat-private.example")
    monkeypatch.setenv("LLM_API_KEY", "chat-private-key")
    monkeypatch.setenv("LLM_MODEL", "chat-private-model")
    monkeypatch.setattr(
        "app.services.search.send_embedding", lambda *args, **kwargs: vector_at()
    )
    gateway = ChatGateway()
    monkeypatch.setattr("app.adapters.chat.httpx.AsyncClient", gateway.client)
    return gateway
