"""文件列表与原 PDF 读取的正常路径。"""

from __future__ import annotations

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


def test_empty_file_library(client: TestClient) -> None:
    """Scenario: Empty file library。接口返回明确空数组。"""
    token = register_and_login(client, "empty-reader")
    response = client.get(
        "/api/v1/paper-files", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["data"] == []


def test_library_lists_all_upload_states(
    client: TestClient, test_database_url: str
) -> None:
    """Scenario: Library lists all upload states。元数据不包含 PDF 字节。"""
    token = register_and_login(client, "four-states")
    ids: list[str] = []
    for number, status in enumerate(("待处理", "处理中", "已可检索", "失败")):
        response = upload_pdf(
            client, token, f"%PDF-file-{number}".encode(), f"file-{number}.pdf"
        )
        assert response.status_code == 202
        task_id = response.json()["data"]["task_id"]
        ids.append(task_id)
        with psycopg.connect(test_database_url) as connection:
            connection.execute(
                "UPDATE ingest_tasks SET status = %s, page_count = %s WHERE id = %s",
                (status, number + 1 if number == 2 else None, task_id),
            )
            connection.commit()

    listing = client.get(
        "/api/v1/paper-files", headers={"Authorization": f"Bearer {token}"}
    )
    assert listing.status_code == 200
    assert listing.json()["code"] == "ok"
    files = listing.json()["data"]
    assert len(files) == 4
    assert {item["status"] for item in files} == {
        "待处理",
        "处理中",
        "已可检索",
        "失败",
    }
    assert {item["id"] for item in files} == set(ids)
    assert all(item["size_bytes"] == len(b"%PDF-file-0") for item in files)
    assert all("created_at" in item and "page_count" in item for item in files)
    assert all("pdf" not in item for item in files)
    assert "%PDF-file" not in listing.text
    assert (
        client.get(
            "/api/v1/papers", headers={"Authorization": f"Bearer {token}"}
        ).json()["data"]
        == []
    )


def test_download_preserves_original_bytes(client: TestClient) -> None:
    """Scenario: Download preserves the original file。接口原样返回 PDF 字节。"""
    token = register_and_login(client, "download-reader")
    content = b"%PDF-1.4\nprivate original bytes\n%%EOF"
    upload = upload_pdf(client, token, content, "original.pdf")
    file_id = upload.json()["data"]["task_id"]
    response = client.get(
        f"/api/v1/paper-files/{file_id}/content",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.content == content
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["x-content-type-options"] == "nosniff"


def test_content_available_in_every_status(
    client: TestClient, test_database_url: str
) -> None:
    """Scenario: Preview an uploaded PDF。四种状态均可读取原件。"""
    token = register_and_login(client, "status-reader")
    headers = {"Authorization": f"Bearer {token}"}
    for number, status in enumerate(("待处理", "处理中", "已可检索", "失败")):
        content = f"%PDF-content-{number}".encode()
        upload = upload_pdf(client, token, content, f"status-{number}.pdf")
        file_id = upload.json()["data"]["task_id"]
        with psycopg.connect(test_database_url) as connection:
            connection.execute(
                "UPDATE ingest_tasks SET status = %s WHERE id = %s", (status, file_id)
            )
            connection.commit()
        response = client.get(f"/api/v1/paper-files/{file_id}/content", headers=headers)
        assert response.status_code == 200
        assert response.content == content
