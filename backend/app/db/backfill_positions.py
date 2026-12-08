"""从已保存的 PDF 分篇补齐可验证的片段位置，可重复运行。"""

import io
import logging

import psycopg
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.config import load_settings


def backfill_positions(database_url: str) -> int:
    """每次事务处理一份既有文献，删除或同时完成的记录自动跳过。"""
    updated = 0
    cursor = None
    while True:
        with psycopg.connect(database_url) as conn:
            paper = conn.execute(
                """
                SELECT p.id, p.user_id, t.pdf FROM papers p
                JOIN ingest_tasks t ON t.paper_id=p.id AND t.user_id=p.user_id
                WHERE (%s::uuid IS NULL OR p.id > %s::uuid) AND t.status='已可检索'
                AND EXISTS (SELECT 1 FROM chunks c WHERE c.paper_id=p.id
                            AND c.user_id=p.user_id AND c.page_offset IS NULL)
                ORDER BY p.id LIMIT 1
            """,
                (cursor, cursor),
            ).fetchone()
            if not paper:
                return updated
            cursor, owner, pdf = paper
            try:
                reader = PdfReader(io.BytesIO(bytes(pdf)))
                pages = [page.extract_text() or "" for page in reader.pages]
            except (PdfReadError, ValueError, OSError, IndexError):
                logging.warning("已跳过无法重建位置的文献")
                continue
            rows = conn.execute(
                "SELECT id,page,content FROM chunks WHERE paper_id=%s AND user_id=%s AND page_offset IS NULL",
                (cursor, owner),
            ).fetchall()
            for chunk_id, page, content in rows:
                if not content or not 1 <= page <= len(pages):
                    continue
                text = pages[page - 1]
                start = text.find(content)
                if start >= 0 and text.find(content, start + 1) == -1:
                    updated += conn.execute(
                        "UPDATE chunks SET page_offset=%s WHERE id=%s AND user_id=%s AND page_offset IS NULL",
                        (start, chunk_id, owner),
                    ).rowcount


if __name__ == "__main__":
    print(f"已确认位置的片段数：{backfill_positions(load_settings().database_url)}")
