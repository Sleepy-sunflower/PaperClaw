"""文件管理接口的认证、归属和标识失败路径。"""

from __future__ import annotations

import uuid

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.db.migrate import migrate_up
from app.main import create_app
from tests.paper_helpers import register_and_login, reset_database, upload_pdf


@pytest.fixture
def client(monkeypatch, test_database_url: str):  # type: ignore[no-untyped-def]
    """使用独立测试库。"""
    migrate_up(test_database_url)
    reset_database(test_database_url)
    monkeypatch.setenv("DATABASE_URL", test_database_url)
    yield TestClient(create_app())
    reset_database(test_database_url)


def _without_request_id(body: dict[str, object]) -> dict[str, object]:
    copied = dict(body)
    copied.pop("request_id", None)
    return copied


def test_file_list_stays_private(client: TestClient) -> None:
    """Scenario: File list stays private。另一用户的上传不会出现在列表。"""
    token_a = register_and_login(client, "owner-a")
    upload = upload_pdf(client, token_a, b"%PDF-secret-a", "secret-a.pdf")
    file_id = upload.json()["data"]["task_id"]
    token_b = register_and_login(client, "owner-b")
    response = client.get(
        "/api/v1/paper-files", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert response.status_code == 200
    assert response.json()["data"] == []
    assert file_id not in response.text
    assert "secret-a" not in response.text


def test_content_read_stays_private(client: TestClient) -> None:
    """Scenario: Content read stays private。他人的文件与不存在的文件相同。"""
    token_a = register_and_login(client, "content-a")
    upload = upload_pdf(client, token_a, b"%PDF-secret-content", "private-a.pdf")
    file_id = upload.json()["data"]["task_id"]
    token_b = register_and_login(client, "content-b")
    headers = {"Authorization": f"Bearer {token_b}"}
    stolen = client.get(f"/api/v1/paper-files/{file_id}/content", headers=headers)
    missing = client.get(f"/api/v1/paper-files/{uuid.uuid4()}/content", headers=headers)
    assert stolen.status_code == missing.status_code == 404
    assert _without_request_id(stolen.json()) == _without_request_id(missing.json())
    assert "private-a" not in stolen.text
    assert b"%PDF-secret-content" not in stolen.content


def test_missing_token_cannot_manage_files(
    client: TestClient, test_database_url: str
) -> None:
    """Scenario: Missing token cannot manage files。三种操作均为 401。"""
    token = register_and_login(client, "token-owner")
    upload = upload_pdf(client, token, b"%PDF-token-secret", "token.pdf")
    file_id = upload.json()["data"]["task_id"]
    for response in (
        client.get("/api/v1/paper-files"),
        client.get(f"/api/v1/paper-files/{file_id}/content"),
        client.delete(f"/api/v1/paper-files/{file_id}"),
    ):
        assert response.status_code == 401
        assert response.json()["code"] == "unauthenticated"
        assert "token.pdf" not in response.text
    with psycopg.connect(test_database_url) as connection:
        assert (
            connection.execute(
                "SELECT count(*) FROM ingest_tasks WHERE id = %s", (file_id,)
            ).fetchone()[0]
            == 1
        )


def test_invalid_file_identifier_is_rejected(client: TestClient) -> None:
    """Scenario: Invalid file identifier is rejected。格式错误先于数据访问被拒。"""
    token = register_and_login(client, "invalid-owner")
    headers = {"Authorization": f"Bearer {token}"}
    for response in (
        client.get("/api/v1/paper-files/not-a-uuid/content", headers=headers),
        client.delete("/api/v1/paper-files/not-a-uuid", headers=headers),
    ):
        assert response.status_code == 400
        assert response.json()["code"] == "invalid_argument"


def test_another_user_cannot_delete_file(
    client: TestClient, test_database_url: str
) -> None:
    """Scenario: Another user cannot delete a file。他人和不存在的文件同样返回 404。"""
    token_a = register_and_login(client, "delete-owner-a")
    upload = upload_pdf(client, token_a, b"%PDF-private-delete", "owner-a.pdf")
    file_id = upload.json()["data"]["task_id"]
    token_b = register_and_login(client, "delete-owner-b")
    headers_b = {"Authorization": f"Bearer {token_b}"}
    stolen = client.delete(f"/api/v1/paper-files/{file_id}", headers=headers_b)
    missing = client.delete(f"/api/v1/paper-files/{uuid.uuid4()}", headers=headers_b)
    assert stolen.status_code == missing.status_code == 404
    assert _without_request_id(stolen.json()) == _without_request_id(missing.json())
    assert "owner-a.pdf" not in stolen.text
    with psycopg.connect(test_database_url) as connection:
        assert (
            connection.execute(
                "SELECT count(*) FROM ingest_tasks WHERE id = %s", (file_id,)
            ).fetchone()[0]
            == 1
        )
