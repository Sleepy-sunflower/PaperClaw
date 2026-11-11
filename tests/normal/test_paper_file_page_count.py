"""上传文件页数只在成功解析后出现。"""

from __future__ import annotations

import psycopg
from fastapi.testclient import TestClient

from app.db.migrate import migrate_up
from app.main import create_app
from app.services.papers import process_next_task
from tests.paper_helpers import make_pdf, register_and_login, reset_database, upload_pdf


def test_page_count_after_pdf_parse(monkeypatch, test_database_url: str) -> None:  # type: ignore[no-untyped-def]
    """Scenario: Library lists all upload states。待处理与损坏文件的页数未知。"""
    migrate_up(test_database_url)
    reset_database(test_database_url)
    monkeypatch.setenv("DATABASE_URL", test_database_url)
    monkeypatch.setenv("EMBEDDING_BASE_URL", "https://embed.example")
    monkeypatch.setenv("EMBEDDING_API_KEY", "test-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "test-model")
    monkeypatch.setenv("EMBEDDING_DIM", "2048")
    monkeypatch.setattr(
        "app.services.papers.send_embedding",
        lambda base_url, api_key, model, text: [0.5] * 2048,
    )
    try:
        client = TestClient(create_app())
        token = register_and_login(client, "page-reader")
        good = upload_pdf(client, token, make_pdf("page one"))
        good_id = good.json()["data"]["task_id"]
        bad = upload_pdf(client, token, b"%PDF-corrupt", filename="bad.pdf")
        bad_id = bad.json()["data"]["task_id"]
        with psycopg.connect(test_database_url) as connection:
            pending = connection.execute(
                "SELECT page_count FROM ingest_tasks WHERE id = %s", (good_id,)
            ).fetchone()[0]
        assert pending is None

        assert process_next_task(test_database_url) is True
        assert process_next_task(test_database_url) is True
        with psycopg.connect(test_database_url) as connection:
            rows = connection.execute(
                "SELECT id, page_count, status FROM ingest_tasks WHERE id IN (%s, %s)",
                (good_id, bad_id),
            ).fetchall()
        by_id = {str(row[0]): (row[1], row[2]) for row in rows}
        assert by_id[good_id] == (1, "已可检索")
        assert by_id[bad_id] == (None, "失败")
    finally:
        reset_database(test_database_url)
