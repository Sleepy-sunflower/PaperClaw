"""阅读引导的迁移与回滚保留已有业务数据。"""

import psycopg

from app.db.migrate import migrate_down, migrate_up
from tests.paper_helpers import register_and_login
from tests.retrieval_helpers import store_passages, vector_at


def load_reader_guidance(database_url):
    with psycopg.connect(database_url) as connection:
        return connection.execute("""
            SELECT a.role_prompt, s.instructions
            FROM agents AS a JOIN skills AS s ON s.id = a.skill_id
            WHERE a.id = 'local-reader'
            """).fetchone()


def test_reader_guidance_migration_round_trip(retrieval_client, test_database_url):
    token = register_and_login(retrieval_client, "migration-reader")
    file_id, paper_id = store_passages(
        retrieval_client,
        test_database_url,
        token,
        "preserved.pdf",
        [(1, "Original", vector_at())],
    )
    initial = load_reader_guidance(test_database_url)
    assert initial and all(initial)
    migrate_up(test_database_url)
    try:
        migrate_down(test_database_url, "007_reader_evidence")
        migrate_down(test_database_url, "005_reader_configurations")
        with psycopg.connect(test_database_url) as conn:
            assert conn.execute("SELECT count(*) FROM agents").fetchone() == (1,)
            assert conn.execute("SELECT count(*) FROM skills").fetchone() == (1,)
        migrate_down(test_database_url, "004_reader_guidance")
        with psycopg.connect(test_database_url) as conn:
            assert conn.execute(
                "SELECT to_regclass('agents'), to_regclass('skills')"
            ).fetchone() == (None, None)
            assert (
                conn.execute(
                    """
                SELECT users.username, papers.filename, chunks.content
                FROM papers JOIN users ON users.id = papers.user_id
                JOIN chunks ON chunks.paper_id = papers.id
                JOIN ingest_tasks ON ingest_tasks.paper_id = papers.id
                WHERE papers.id = %s AND ingest_tasks.id = %s
                """,
                    (paper_id, file_id),
                ).fetchone()
                == ("migration-reader", "preserved.pdf", "Original")
            )
    finally:
        migrate_up(test_database_url)
    assert load_reader_guidance(test_database_url) == initial
