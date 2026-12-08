"""检索当前用户的已入库正文片段。"""

from __future__ import annotations

import math

import httpx

from app.adapters.embeddings import send_embedding
from app.config import EMBEDDING_DIMENSION, load_embedding_settings
from app.db.papers import PassageHit, search_keyword_passages, search_vector_passages


class EmbeddingUnavailable(Exception):
    """向量检索所需的嵌入服务未配置或没有返回有效向量。"""


def search_passages(
    database_url: str,
    user_id: str,
    query: str,
    mode: str,
) -> list[PassageHit]:
    """按选定方式检索，关键词方式不依赖嵌入服务。"""
    if mode == "keyword":
        # PostgreSQL 正文不能包含 NUL，因此带 NUL 的查询不可能命中。
        if "\x00" in query:
            return []
        return search_keyword_passages(database_url, user_id, query.split())

    return search_vector(database_url, user_id, query)


def search_vector(
    database_url: str,
    user_id: str,
    query: str,
    *,
    paper_ids: list[str] | None = None,
    limit: int = 5,
) -> list[PassageHit]:
    """用相同的嵌入配置搜索全部或指定的已授权文献。"""
    settings = load_embedding_settings()
    if settings is None:
        raise EmbeddingUnavailable("向量检索不可用。嵌入服务尚未配置。")
    try:
        vector = send_embedding(*settings, query, timeout=10)
    except (
        httpx.HTTPError,
        httpx.InvalidURL,
        KeyError,
        IndexError,
        TypeError,
        ValueError,
        OverflowError,
    ):
        raise EmbeddingUnavailable("向量检索失败。嵌入服务未能返回有效结果。") from None
    if len(vector) != EMBEDDING_DIMENSION or not all(map(math.isfinite, vector)):
        raise EmbeddingUnavailable("向量检索失败。嵌入服务未能返回有效结果。")
    # 极端数值先缩放再写入单精度向量，保持余弦方向。
    magnitude = max(map(abs, vector))
    if magnitude > 1e16 or 0 < magnitude < 1e-16:
        vector = [value / magnitude for value in vector]
    return search_vector_passages(database_url, user_id, vector, paper_ids=paper_ids, limit=limit)
