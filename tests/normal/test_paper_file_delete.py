"""用户删除上传时清除原文件和派生数据。"""

from __future__ import annotations

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.db.migrate import migrate_up
from app.main import create_app
from app.services.papers import process_next_task
from tests.paper_helpers import make_pdf, register_and_login, reset_database, upload_pdf


@pytest.fixture
def client(monkeypatch, test_database_url: str):  # type: ignore[no-untyped-def]
    """独立测试库与桩嵌入。"""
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
    yield TestClient(create_app())
    reset_database(test_database_url)


def test_delete_ready_file_completely(
    client: TestClient, test_database_url: str
) -> None:
    """Scenario: Delete a ready file completely。原件、任务、文献和向量一起删除。"""
    token = register_and_login(client, "delete-ready")
    headers = {"Authorization": f"Bearer {token}"}
    content = make_pdf("ready paper text")
    upload = upload_pdf(client, token, content)
    file_id = upload.json()["data"]["task_id"]
    assert process_next_task(test_database_url) is True
    paper_id = client.get("/api/v1/papers", headers=headers).json()["data"][0]["id"]

    deletion = client.delete(f"/api/v1/paper-files/{file_id}", headers=headers)
    assert deletion.status_code == 200
    assert deletion.json()["code"] == "ok"
    assert deletion.json()["data"] is None
    assert set(deletion.json()) == {"code", "message", "data", "request_id"}
    assert client.get("/api/v1/paper-files", headers=headers).json()["data"] == []
    assert client.get("/api/v1/papers", headers=headers).json()["data"] == []
    assert (
        client.get(
            f"/api/v1/paper-files/{file_id}/content", headers=headers
        ).status_code
        == 404
    )
    assert (
        client.get(f"/api/v1/paper-tasks/{file_id}", headers=headers).status_code == 404
    )
    assert client.get(f"/api/v1/papers/{paper_id}", headers=headers).status_code == 404
    with psycopg.connect(test_database_url) as connection:
        for table in ("ingest_tasks", "papers", "chunks"):
            assert (
                connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
            )

    again = upload_pdf(client, token, content)
    assert again.status_code == 202
    assert again.json()["data"]["task_id"] != file_id


@pytest.mark.parametrize("status", ["待处理", "处理中", "失败"])
def test_delete_pending_processing_or_failed(
    client: TestClient, test_database_url: str, status: str
) -> None:
    """Scenario: Delete a pending or failed upload；处理中也可删除。"""
    token = register_and_login(client, "delete-state")
    headers = {"Authorization": f"Bearer {token}"}
    content = f"%PDF-{status}".encode()
    upload = upload_pdf(client, token, content)
    file_id = upload.json()["data"]["task_id"]
    with psycopg.connect(test_database_url) as connection:
        connection.execute(
            "UPDATE ingest_tasks SET status = %s WHERE id = %s", (status, file_id)
        )
        connection.commit()
    deletion = client.delete(f"/api/v1/paper-files/{file_id}", headers=headers)
    assert deletion.status_code == 200
    assert (
        client.get(
            f"/api/v1/paper-files/{file_id}/content", headers=headers
        ).status_code
        == 404
    )
    assert (
        client.get(f"/api/v1/paper-tasks/{file_id}", headers=headers).status_code == 404
    )
    again = upload_pdf(client, token, content)
    assert again.status_code == 202
    assert again.json()["data"]["task_id"] != file_id
