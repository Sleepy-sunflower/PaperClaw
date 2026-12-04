"""页数字段迁移保留已经上传的文件。"""

from __future__ import annotations

import psycopg

from app.db.migrate import migrate_down, migrate_up
from tests.paper_helpers import reset_database


def test_page_count_migration_preserves_existing_rows(test_database_url: str) -> None:
    """升级和撤回页数字段都不删除原有上传。"""
    migrate_up(test_database_url)
    reset_database(test_database_url)
    migrate_down(test_database_url, "003_paper_file_page_count")
    try:
        with psycopg.connect(test_database_url) as connection:
            user_id = connection.execute(
                "INSERT INTO users (username, password_hash) VALUES (%s, %s) RETURNING id",
                ("migration-reader", "hash"),
            ).fetchone()[0]
            task_id = connection.execute(
                """
                INSERT INTO ingest_tasks (user_id, filename, content_sha256, pdf, status)
                VALUES (%s, %s, %s, %s, '待处理') RETURNING id
                """,
                (user_id, "before.pdf", "before-hash", b"%PDF-before"),
            ).fetchone()[0]
            connection.commit()

        migrate_up(test_database_url)
        with psycopg.connect(test_database_url) as connection:
            row = connection.execute(
                "SELECT filename, pdf, page_count FROM ingest_tasks WHERE id = %s",
                (task_id,),
            ).fetchone()
        assert row == ("before.pdf", b"%PDF-before", None)

        migrate_down(test_database_url, "003_paper_file_page_count")
        with psycopg.connect(test_database_url) as connection:
            row = connection.execute(
                "SELECT filename, pdf FROM ingest_tasks WHERE id = %s", (task_id,)
            ).fetchone()
        assert row == ("before.pdf", b"%PDF-before")
    finally:
        migrate_up(test_database_url)
        reset_database(test_database_url)
