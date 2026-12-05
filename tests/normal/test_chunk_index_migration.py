"""Scenario: Actual queries meet the scan criterion。核对索引的升级与回滚。"""

import psycopg

from app.db.migrate import migrate_down, migrate_up


def test_chunk_owner_index_round_trip(test_database_url):
    migrate_up(test_database_url)
    def definition():
        with psycopg.connect(test_database_url) as db:
            return db.execute("SELECT pg_get_indexdef(to_regclass('chunks_user_id_idx'))").fetchone()[0]
    original = definition()
    assert original and "btree (user_id)" in original
    try:
        migrate_down(test_database_url, "006_chunks_user_index")
        assert definition() is None
    finally:
        migrate_up(test_database_url)
    assert definition() == original
