"""准备可检索片段并通过真实接口发起查询。"""

import math

import psycopg

from app.db.papers import store_paper
from tests.paper_helpers import make_pdf, upload_pdf


def vector_at(similarity=1.0):
    """构造与第一坐标轴余弦相似度已知的单位向量。"""
    return [similarity, math.sqrt(1 - similarity**2), *([0.0] * 2046)]


def authorization(token):
    return {"Authorization": f"Bearer {token}"}


def search(client, token, query=None, mode=None):
    params = {}
    if query is not None:
        params["q"] = query
    if mode is not None:
        params["mode"] = mode
    return client.get("/api/v1/search", params=params, headers=authorization(token))


def store_passages(client, database_url, token, filename, chunks):
    """经上传和业务层使用的持久化入口准备受控片段。"""
    content = filename.encode("ascii", errors="backslashreplace").decode("ascii")
    upload = upload_pdf(client, token, make_pdf(content), filename)
    assert upload.status_code == 202
    file_id = upload.json()["data"]["task_id"]
    with psycopg.connect(database_url) as connection:
        user_id, digest = connection.execute(
            "SELECT user_id, content_sha256 FROM ingest_tasks WHERE id = %s", (file_id,)
        ).fetchone()
    paper_id = store_paper(
        database_url,
        file_id,
        str(user_id),
        filename,
        digest,
        [(p, None, text, v) for p, text, v in chunks],
    )
    assert paper_id
    return file_id, paper_id
