"""文件管理数据访问只返回当前用户的上传。"""

from __future__ import annotations

import psycopg

from app.db.migrate import migrate_up
from app.db.papers import list_uploaded_files, read_uploaded_pdf, task_exists
from tests.paper_helpers import reset_database


def test_file_metadata_is_private_and_sorted(test_database_url: str) -> None:
    """Scenario: File list stays private；四种状态的元数据稳定排序。"""
    migrate_up(test_database_url)
    reset_database(test_database_url)
    try:
        with psycopg.connect(test_database_url) as connection:
            user_a = connection.execute(
                "INSERT INTO users (username, password_hash) VALUES ('file-a', 'hash') RETURNING id"
            ).fetchone()[0]
            user_b = connection.execute(
                "INSERT INTO users (username, password_hash) VALUES ('file-b', 'hash') RETURNING id"
            ).fetchone()[0]
            uploaded: list[tuple[str, bytes]] = []
            for number, status in enumerate(("待处理", "处理中", "已可检索", "失败")):
                content = f"%PDF-private-{number}".encode()
                row = connection.execute(
                    """
                    INSERT INTO ingest_tasks
                        (user_id, filename, content_sha256, pdf, status, created_at)
                    VALUES (%s, %s, %s, %s, %s, '2026-01-01 00:00:00+00')
                    RETURNING id
                    """,
                    (user_a, f"a-{number}.pdf", f"hash-a-{number}", content, status),
                ).fetchone()
                uploaded.append((str(row[0]), content))
            connection.execute(
                """
                INSERT INTO ingest_tasks (user_id, filename, content_sha256, pdf, status)
                VALUES (%s, 'secret-b.pdf', 'hash-b', %s, '待处理')
                """,
                (user_b, b"%PDF-other-user"),
            )
            connection.commit()

        rows = list_uploaded_files(test_database_url, str(user_a))
        assert len(rows) == 4
        assert [row["id"] for row in rows] == sorted(
            [row["id"] for row in rows], reverse=True
        )
        assert {row["status"] for row in rows} == {
            "待处理",
            "处理中",
            "已可检索",
            "失败",
        }
        assert all(row["page_count"] is None for row in rows)
        assert all(row["size_bytes"] == len(dict(uploaded)[row["id"]]) for row in rows)
        assert all("pdf" not in row for row in rows)
        assert all("secret-b" not in str(row) for row in rows)
        assert (
            read_uploaded_pdf(test_database_url, str(user_a), uploaded[0][0])
            == uploaded[0][1]
        )
        assert read_uploaded_pdf(test_database_url, str(user_b), uploaded[0][0]) is None
        assert task_exists(test_database_url, uploaded[0][0]) is True
    finally:
        reset_database(test_database_url)
