"""删除与处理进程并发时不能重新生成已删除的文献。"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.db.migrate import migrate_up
from app.db.papers import delete_uploaded_file
from app.main import create_app
from app.services.papers import process_next_task
from tests.paper_helpers import make_pdf, register_and_login, reset_database, upload_pdf


@pytest.fixture
def setup(monkeypatch, test_database_url: str):  # type: ignore[no-untyped-def]
    """独立数据库与测试嵌入配置。"""
    migrate_up(test_database_url)
    reset_database(test_database_url)
    monkeypatch.setenv("DATABASE_URL", test_database_url)
    monkeypatch.setenv("EMBEDDING_BASE_URL", "https://embed.example")
    monkeypatch.setenv("EMBEDDING_API_KEY", "test-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "test-model")
    monkeypatch.setenv("EMBEDDING_DIM", "2048")
    yield TestClient(create_app()), test_database_url
    reset_database(test_database_url)


def _counts(database_url: str) -> tuple[int, int, int]:
    with psycopg.connect(database_url) as connection:
        return tuple(
            connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            for table in ("ingest_tasks", "papers", "chunks")
        )


def _upload(client: TestClient, database_url: str) -> tuple[str, str]:
    token = register_and_login(client, "race-reader")
    upload = upload_pdf(client, token, make_pdf("race text"))
    file_id = upload.json()["data"]["task_id"]
    with psycopg.connect(database_url) as connection:
        user_id = str(
            connection.execute(
                "SELECT user_id FROM ingest_tasks WHERE id = %s", (file_id,)
            ).fetchone()[0]
        )
    return user_id, file_id


def test_delete_before_worker_write(setup, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Scenario: Delete while processing。先删除，嵌入结果不能写回。"""
    client, database_url = setup
    user_id, file_id = _upload(client, database_url)
    embedding_started = Event()
    continue_embedding = Event()

    def blocked_embedding(
        base_url: str, api_key: str, model: str, text: str
    ) -> list[float]:
        embedding_started.set()
        assert continue_embedding.wait(10)
        return [0.5] * 2048

    monkeypatch.setattr("app.services.papers.send_embedding", blocked_embedding)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(process_next_task, database_url)
        assert embedding_started.wait(10)
        assert delete_uploaded_file(database_url, user_id, file_id) is True
        continue_embedding.set()
        assert future.result(timeout=10) is True
    assert _counts(database_url) == (0, 0, 0)


def test_delete_after_worker_locks_task(setup, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Scenario: Delete while processing。先写入，删除等待后清掉结果。"""
    client, database_url = setup
    user_id, file_id = _upload(client, database_url)
    monkeypatch.setattr(
        "app.services.papers.send_embedding",
        lambda base_url, api_key, model, text: [0.5] * 2048,
    )
    import app.db.papers as paper_db

    original_vector_literal = paper_db._vector_literal
    write_locked = Event()
    continue_write = Event()

    def blocked_vector_literal(values: list[float]) -> str:
        write_locked.set()
        assert continue_write.wait(10)
        return original_vector_literal(values)

    monkeypatch.setattr(paper_db, "_vector_literal", blocked_vector_literal)
    with ThreadPoolExecutor(max_workers=2) as pool:
        worker = pool.submit(process_next_task, database_url)
        assert write_locked.wait(10)
        deletion = pool.submit(delete_uploaded_file, database_url, user_id, file_id)
        continue_write.set()
        assert worker.result(timeout=10) is True
        assert deletion.result(timeout=10) is True
    assert _counts(database_url) == (0, 0, 0)
