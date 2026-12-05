"""删除与处理进程并发时不能重新生成已删除的文献。"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic, sleep

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import make_conninfo

from app.db.migrate import migrate_up
from app.db.papers import delete_uploaded_file
from app.main import create_app
from app.services.papers import process_next_task
from tests.paper_helpers import make_pdf, register_and_login, reset_database, upload_pdf
from tests.retrieval_helpers import authorization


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


def _assert_deleted(client, database_url, token, file_id):
    with psycopg.connect(database_url) as connection:
        for table in ("ingest_tasks", "papers", "chunks"):
            assert connection.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,), table
    response = client.get(f"/api/v1/paper-files/{file_id}/content", headers=authorization(token))
    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def _upload(client: TestClient, database_url: str) -> tuple[str, str, str]:
    token = register_and_login(client, "race-reader")
    pdf = make_pdf("race text")
    upload = upload_pdf(client, token, pdf)
    assert upload.status_code == 202
    file_id = upload.json()["data"]["task_id"]
    original = client.get(f"/api/v1/paper-files/{file_id}/content", headers=authorization(token))
    assert original.status_code == 200
    assert original.content == pdf
    with psycopg.connect(database_url) as connection:
        user_id = str(
            connection.execute(
                "SELECT user_id FROM ingest_tasks WHERE id = %s", (file_id,)
            ).fetchone()[0]
        )
    return token, user_id, file_id


def test_delete_before_worker_write(setup, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Scenario: Delete while processing。先删除，嵌入结果不能写回。"""
    client, database_url = setup
    token, user_id, file_id = _upload(client, database_url)
    embedding_started = Event()
    continue_embedding = Event()
    embedding_returned = Event()

    def blocked_embedding(
        base_url: str, api_key: str, model: str, text: str
    ) -> list[float]:
        embedding_started.set()
        assert continue_embedding.wait(10)
        embedding_returned.set()
        return [0.5] * 2048

    monkeypatch.setattr("app.services.papers.send_embedding", blocked_embedding)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(process_next_task, database_url)
        try:
            assert embedding_started.wait(10)
            assert delete_uploaded_file(database_url, user_id, file_id) is True
        finally:
            continue_embedding.set()
        assert future.result(timeout=10) is True
    assert embedding_returned.is_set()
    _assert_deleted(client, database_url, token, file_id)


def _wait_for_delete_lock(database_url):
    """独立连接逐次读取锁关系，确认等待者和持锁者均属本用例。"""
    with psycopg.connect(database_url, autocommit=True) as observer:
        deadline = monotonic() + 10
        while monotonic() < deadline:
            blocked = observer.execute(
                """
                SELECT 1 FROM pg_stat_activity AS deletion
                JOIN pg_stat_activity AS worker ON worker.pid = ANY(pg_blocking_pids(deletion.pid))
                WHERE deletion.datname = current_database() AND worker.datname = current_database()
                  AND deletion.application_name = 'race-delete'
                  AND worker.application_name = 'race-worker'
                """
            ).fetchone()
            if blocked:
                return
            sleep(0.02)
    pytest.fail("未观察到删除连接等待入库连接所持的锁")


def test_delete_after_worker_locks_task(setup, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Scenario: Delete while processing。先写入，删除等待后清掉结果。"""
    client, database_url = setup
    token, user_id, file_id = _upload(client, database_url)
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
        assert continue_write.wait(20)
        return original_vector_literal(values)

    monkeypatch.setattr(paper_db, "_vector_literal", blocked_vector_literal)
    worker_url = make_conninfo(database_url, application_name="race-worker")
    deletion_url = make_conninfo(database_url, application_name="race-delete")
    with ThreadPoolExecutor(max_workers=2) as pool:
        worker = pool.submit(process_next_task, worker_url)
        try:
            assert write_locked.wait(10)
            deletion = pool.submit(delete_uploaded_file, deletion_url, user_id, file_id)
            _wait_for_delete_lock(database_url)
        finally:
            continue_write.set()
        assert worker.result(timeout=10) is True
        assert deletion.result(timeout=10) is True
    _assert_deleted(client, database_url, token, file_id)
