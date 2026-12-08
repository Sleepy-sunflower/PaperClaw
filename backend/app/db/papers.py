"""文献、片段和入库任务的数据库访问。"""

from __future__ import annotations

from typing import NotRequired, TypedDict

import psycopg


class TaskRow(TypedDict):
    """ingest_tasks 表中处理一条任务需要的列。"""

    id: str
    user_id: str
    filename: str
    content_sha256: str
    pdf: bytes


class TaskView(TypedDict):
    """任务状态接口返回的列。"""

    status: str
    log: list[str]


class PaperView(TypedDict):
    """文献接口返回的列。"""

    id: str
    filename: str


class PassageHit(TypedDict):
    """检索命中的片段和可用于打开原件的出处。"""

    chunk_id: str
    paper_id: str
    file_id: str
    filename: str
    page: int
    excerpt: str
    cosine_similarity: NotRequired[float]
    matched_keywords: NotRequired[list[str]]


class UploadedFileView(TypedDict):
    """文件管理列表的一条上传记录。"""

    id: str
    filename: str
    size_bytes: int
    page_count: int | None
    created_at: str
    status: str


def insert_task(
    database_url: str,
    user_id: str,
    filename: str,
    content_sha256: str,
    pdf: bytes,
) -> str:
    """插入一条「待处理」任务并返回任务标识。"""
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            """
            INSERT INTO ingest_tasks (user_id, filename, content_sha256, pdf, status)
            VALUES (%s, %s, %s, %s, '待处理')
            RETURNING id
            """,
            (user_id, filename, content_sha256, psycopg.Binary(pdf)),
        ).fetchone()
        connection.commit()
    return str(row[0])


def find_task_by_content(
    database_url: str,
    user_id: str,
    content_sha256: str,
) -> dict[str, str] | None:
    """按用户和内容哈希取出已有任务。没有时返回 None。"""
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            """
            SELECT id, status
            FROM ingest_tasks
            WHERE user_id = %s AND content_sha256 = %s
            """,
            (user_id, content_sha256),
        ).fetchone()
    if row is None:
        return None
    return {"id": str(row[0]), "status": str(row[1])}


def claim_next_task(database_url: str) -> TaskRow | None:
    """领取一条任务并改为「处理中」，同时清空日志。没有可领取时返回 None。"""
    with psycopg.connect(database_url) as connection:
        row = connection.execute("""
            UPDATE ingest_tasks
            SET status = '处理中', log = '{}'
            WHERE id = (
                SELECT id
                FROM ingest_tasks
                WHERE status IN ('待处理', '处理中')
                ORDER BY created_at
                LIMIT 1
                FOR UPDATE SKIP LOCKED
            )
            RETURNING id, user_id, filename, content_sha256, pdf
            """).fetchone()
        connection.commit()
    if row is None:
        return None
    return {
        "id": str(row[0]),
        "user_id": str(row[1]),
        "filename": str(row[2]),
        "content_sha256": str(row[3]),
        "pdf": bytes(row[4]),
    }


def append_task_log(database_url: str, task_id: str, entry: str) -> None:
    """把一步处理记录追加到任务日志。"""
    with psycopg.connect(database_url) as connection:
        connection.execute(
            "UPDATE ingest_tasks SET log = array_append(log, %s) WHERE id = %s",
            (entry, task_id),
        )
        connection.commit()


def set_task_page_count(database_url: str, task_id: str, page_count: int) -> None:
    """记录实际 PDF 页数；任务已删除时不写入。"""
    with psycopg.connect(database_url) as connection:
        connection.execute(
            "UPDATE ingest_tasks SET page_count = %s WHERE id = %s",
            (page_count, task_id),
        )
        connection.commit()


def task_exists(database_url: str, task_id: str) -> bool:
    """处理进程在发出下一次嵌入请求前检查任务是否仍在。"""
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            "SELECT 1 FROM ingest_tasks WHERE id = %s", (task_id,)
        ).fetchone()
    return row is not None


def mark_task_failed(database_url: str, task_id: str) -> None:
    """把任务标为「失败」。"""
    with psycopg.connect(database_url) as connection:
        connection.execute(
            "UPDATE ingest_tasks SET status = '失败' WHERE id = %s",
            (task_id,),
        )
        connection.commit()


def store_paper(
    database_url: str,
    task_id: str,
    user_id: str,
    filename: str,
    content_sha256: str,
    chunks: list[tuple[int, int | None, str, list[float]]],
) -> str | None:
    """在一个事务里写入文献和片段，并把任务改为「已可检索」。

    同一用户同一内容已有文献时不再插第二份，只把任务指向已有文献。
    返回文献标识。任务已删除时不写入，返回 None。
    """
    with psycopg.connect(database_url) as connection:
        task = connection.execute(
            "SELECT 1 FROM ingest_tasks WHERE id = %s AND user_id = %s FOR UPDATE",
            (task_id, user_id),
        ).fetchone()
        if task is None:
            return None
        existing = connection.execute(
            "SELECT id FROM papers WHERE user_id = %s AND content_sha256 = %s",
            (user_id, content_sha256),
        ).fetchone()
        if existing is not None:
            paper_id = str(existing[0])
        else:
            row = connection.execute(
                """
                INSERT INTO papers (user_id, filename, content_sha256)
                VALUES (%s, %s, %s)
                RETURNING id
                """,
                (user_id, filename, content_sha256),
            ).fetchone()
            paper_id = str(row[0])
            for page, offset, content, embedding in chunks:
                connection.execute(
                    """
                    INSERT INTO chunks (paper_id, user_id, page, page_offset, content, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s::vector)
                    """,
                    (paper_id, user_id, page, offset, content, _vector_literal(embedding)),
                )
        connection.execute(
            """
            UPDATE ingest_tasks
            SET status = '已可检索', paper_id = %s, log = array_append(log, '写入')
            WHERE id = %s
            """,
            (paper_id, task_id),
        )
        connection.commit()
    return paper_id


def list_uploaded_files(database_url: str, user_id: str) -> list[UploadedFileView]:
    """只取当前用户上传文件的元数据，不读取 PDF 字节。"""
    with psycopg.connect(database_url) as connection:
        rows = connection.execute(
            """
            SELECT id, filename, octet_length(pdf), page_count, created_at, status
            FROM ingest_tasks
            WHERE user_id = %s
            ORDER BY created_at DESC, id DESC
            """,
            (user_id,),
        ).fetchall()
    return [
        {
            "id": str(row[0]),
            "filename": str(row[1]),
            "size_bytes": int(row[2]),
            "page_count": int(row[3]) if row[3] is not None else None,
            "created_at": row[4].isoformat(),
            "status": str(row[5]),
        }
        for row in rows
    ]


def read_uploaded_pdf(database_url: str, user_id: str, task_id: str) -> bytes | None:
    """只读取当前用户的一份原始 PDF。"""
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            "SELECT pdf FROM ingest_tasks WHERE id = %s AND user_id = %s",
            (task_id, user_id),
        ).fetchone()
    return bytes(row[0]) if row is not None else None


def delete_uploaded_file(database_url: str, user_id: str, task_id: str) -> bool:
    """锁定任务后，原子删除上传及它生成的文献、片段和向量。"""
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            """
            SELECT paper_id FROM ingest_tasks
            WHERE id = %s AND user_id = %s FOR UPDATE
            """,
            (task_id, user_id),
        ).fetchone()
        if row is None:
            return False
        paper_id = row[0]
        connection.execute(
            "DELETE FROM ingest_tasks WHERE id = %s AND user_id = %s",
            (task_id, user_id),
        )
        if paper_id is not None:
            connection.execute(
                "DELETE FROM chunks WHERE paper_id = %s AND user_id = %s",
                (paper_id, user_id),
            )
            connection.execute(
                "DELETE FROM papers WHERE id = %s AND user_id = %s",
                (paper_id, user_id),
            )
        connection.commit()
    return True


def _vector_literal(embedding: list[float]) -> str:
    """把向量写成 pgvector 的字面量。"""
    return "[" + ",".join(repr(float(value)) for value in embedding) + "]"


def find_task_for_user(
    database_url: str,
    task_id: str,
    user_id: str,
) -> TaskView | None:
    """按标识取出属于该用户的任务状态和日志。没有时返回 None。"""
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            """
            SELECT status, log
            FROM ingest_tasks
            WHERE id = %s AND user_id = %s
            """,
            (task_id, user_id),
        ).fetchone()
    if row is None:
        return None
    return {"status": str(row[0]), "log": [str(entry) for entry in row[1]]}


def list_papers(database_url: str, user_id: str) -> list[PaperView]:
    """列出该用户已入库的文献标识和文件名。"""
    with psycopg.connect(database_url) as connection:
        rows = connection.execute(
            """
            SELECT id, filename
            FROM papers
            WHERE user_id = %s
            ORDER BY created_at
            """,
            (user_id,),
        ).fetchall()
    return [{"id": str(row[0]), "filename": str(row[1])} for row in rows]


def find_paper_for_user(
    database_url: str,
    paper_id: str,
    user_id: str,
) -> PaperView | None:
    """按标识取出属于该用户的文献。没有时返回 None。"""
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            """
            SELECT id, filename
            FROM papers
            WHERE id = %s AND user_id = %s
            """,
            (paper_id, user_id),
        ).fetchone()
    if row is None:
        return None
    return {"id": str(row[0]), "filename": str(row[1])}


_READY_PASSAGES = """
    FROM chunks AS c
    JOIN papers AS p ON p.id = c.paper_id
    JOIN ingest_tasks AS t ON t.paper_id = p.id
    WHERE c.user_id = %(user_id)s AND p.user_id = %(user_id)s
      AND t.user_id = %(user_id)s AND t.status = '已可检索'
"""
_PASSAGE_COLUMNS = """
    c.id AS chunk_id, p.id AS paper_id, t.id AS file_id,
    t.filename, c.page, c.content AS excerpt
"""
_PASSAGE_ORDER = "paper_id, page, chunk_id"
_SEARCH_LIMIT = 5
_PASSAGE_SCOPE = (
    "AND (%(paper_ids)s::uuid[] IS NULL OR p.id = ANY(%(paper_ids)s::uuid[]))"
)


def ready_paper_exists(database_url: str, user_id: str, paper_id: str) -> bool:
    """检查指定文献及其可检索的原件都属于当前用户。"""
    with psycopg.connect(database_url) as connection:
        return (
            connection.execute(
                """
            SELECT 1 FROM papers AS p
            JOIN ingest_tasks AS t ON t.paper_id = p.id
            WHERE p.id = %(paper_id)s AND p.user_id = %(user_id)s
              AND t.user_id = %(user_id)s AND t.status = '已可检索'
            LIMIT 1
            """,
                {"user_id": user_id, "paper_id": paper_id},
            ).fetchone()
            is not None
        )


def has_ready_passages(
    database_url: str,
    user_id: str,
    paper_ids: list[str] | None,
) -> bool:
    """判断当前用户所选范围内是否有已入库片段，避免空库进行嵌入。"""
    with psycopg.connect(database_url) as connection:
        return (
            connection.execute(
                f"SELECT 1 {_READY_PASSAGES} {_PASSAGE_SCOPE} LIMIT 1",
                {"user_id": user_id, "paper_ids": paper_ids},
            ).fetchone()
            is not None
        )


def search_keyword_passages(
    database_url: str,
    user_id: str,
    terms: list[str],
) -> list[PassageHit]:
    """在同一个片段内逐词做大小写不敏感的字面匹配。"""
    return _read_passage_hits(database_url, *keyword_passage_query(user_id, terms))


def keyword_passage_query(user_id: str, terms: list[str]) -> tuple[str, dict[str, object]]:
    """返回检索和执行计划共用的参数化语句。"""
    patterns = []
    for term in terms:
        escaped = term.replace("\\", r"\\").replace("%", r"\%").replace("_", r"\_")
        patterns.append(f"%{escaped}%")
    return (
        f"""
        SELECT {_PASSAGE_COLUMNS}
        {_READY_PASSAGES}
          AND c.content ILIKE ALL (%(patterns)s::text[])
        ORDER BY {_PASSAGE_ORDER}
        LIMIT %(limit)s
        """,
        {"user_id": user_id, "patterns": patterns, "limit": _SEARCH_LIMIT},
    )


def search_vector_passages(
    database_url: str,
    user_id: str,
    embedding: list[float],
    *,
    paper_ids: list[str] | None = None,
    limit: int = _SEARCH_LIMIT,
) -> list[PassageHit]:
    """在用户已入库的片段内按余弦距离检索。"""
    query, params = vector_passage_query(user_id, embedding, paper_ids)
    params["limit"] = limit
    return _read_passage_hits(database_url, query, params)


def vector_passage_query(
    user_id: str, embedding: list[float], paper_ids: list[str] | None = None,
) -> tuple[str, dict[str, object]]:
    """保留线上向量检索的筛选、排序和参数。"""
    return (
        f"""
        WITH scored AS (
            SELECT {_PASSAGE_COLUMNS},
                   c.embedding <=> %(embedding)s::vector AS distance
            {_READY_PASSAGES}
            {_PASSAGE_SCOPE}
        )
        SELECT chunk_id, paper_id, file_id, filename, page, excerpt,
               1.0 - distance AS cosine_similarity
        FROM scored
        WHERE distance <= 0.70
        ORDER BY distance, {_PASSAGE_ORDER}
        LIMIT %(limit)s
        """,
        {
            "user_id": user_id,
            "paper_ids": paper_ids,
            "embedding": _vector_literal(embedding),
            "limit": _SEARCH_LIMIT,
        },
    )


def _read_passage_hits(
    database_url: str,
    query: str,
    parameters: dict[str, object],
) -> list[PassageHit]:
    """查询出处字段，并把 UUID 转成接口使用的字符串。"""
    with psycopg.connect(database_url) as connection:
        rows = connection.execute(query, parameters).fetchall()
    hits: list[PassageHit] = []
    for chunk_id, paper_id, file_id, filename, page, excerpt, *similarity in rows:
        hit: PassageHit = {
            "chunk_id": str(chunk_id),
            "paper_id": str(paper_id),
            "file_id": str(file_id),
            "filename": filename,
            "page": page,
            "excerpt": excerpt,
        }
        if similarity:
            hit["cosine_similarity"] = similarity[0]
        hits.append(hit)
    return hits
