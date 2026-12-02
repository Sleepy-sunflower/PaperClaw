"""为需要真实连接的用例启动一个独立的测试数据库。"""

from __future__ import annotations

import os
import subprocess
import time
from collections.abc import Iterator

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.db.migrate import migrate_up
from app.main import create_app
from tests.paper_helpers import reset_database
from tests.question_helpers import ChatGateway
from tests.retrieval_helpers import vector_at

_CONTAINER = "paperclaw-pytest-pg"
_PORT = "54329"
_PASSWORD = "pytest-only-password"
_URL = f"postgresql://paperclaw:{_PASSWORD}@127.0.0.1:{_PORT}/paperclaw_test"


@pytest.fixture(scope="session")
def test_database_url() -> Iterator[str]:
    """启动 paperclaw_test，与 Compose 里的应用库不是同一个。"""
    supplied_url = os.environ.get("PAPERCLAW_TEST_DATABASE_URL")
    if supplied_url:
        yield supplied_url
        return
    subprocess.run(["docker", "rm", "-f", _CONTAINER], check=False, capture_output=True)
    subprocess.run(
        [
            "docker",
            "run",
            "-d",
            "--name",
            _CONTAINER,
            "-e",
            "POSTGRES_USER=paperclaw",
            "-e",
            f"POSTGRES_PASSWORD={_PASSWORD}",
            "-e",
            "POSTGRES_DB=paperclaw_test",
            "-p",
            f"{_PORT}:5432",
            "pgvector/pgvector:pg16",
        ],
        check=True,
    )
    ready = False
    for _ in range(30):
        try:
            with psycopg.connect(_URL, connect_timeout=2) as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
            ready = True
            break
        except Exception:
            time.sleep(1)
    if not ready:
        subprocess.run(
            ["docker", "rm", "-f", _CONTAINER], check=False, capture_output=True
        )
        raise RuntimeError("测试数据库没有在 30 秒内就绪")
    yield _URL
    subprocess.run(["docker", "rm", "-f", _CONTAINER], check=False, capture_output=True)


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
