"""在当前账号及 Agent 可用范围内查找词法证据和原文邻段。"""

import re

import psycopg

from app.db.papers import PassageHit, _PASSAGE_COLUMNS, _PASSAGE_SCOPE, _READY_PASSAGES


def term_pattern(term: str) -> str:
    """构造参数化的 PostgreSQL 字面词匹配，英文术语使用词边界。"""
    escaped = re.sub(r"([\\.^$|?*+(){}\[\]])", r"\\\1", term)
    pattern = r"\s+".join(escaped.split())
    if term.isascii() and term[0].isalnum():
        pattern = r"\m" + pattern
    if term.isascii() and term[-1].isalnum():
        pattern += r"\M"
    return pattern


def lexical_hits(
    database_url: str,
    user_id: str,
    paper_ids: list[str] | None,
    topics: list[list[str]],
) -> tuple[list[PassageHit], list[str], list[str]]:
    """按范围内的词频、主题覆盖和短语匹配给候选排序，至多保留十五段。"""
    terms = {}
    for topic in topics:
        for term in topic:
            terms.setdefault(term.casefold(), term)
    words = list(terms.values())
    if not words:
        return [], [], []
    params = dict(
        user_id=user_id, paper_ids=paper_ids, patterns=[term_pattern(x) for x in words]
    )
    query = f"""
        WITH eligible AS MATERIALIZED (
            SELECT {_PASSAGE_COLUMNS}, lower(normalize(c.content, NFKC)) AS searchable
            {_READY_PASSAGES} {_PASSAGE_SCOPE}
        ), matches AS (
            SELECT chunk_id, term, count(*) OVER (PARTITION BY term) AS frequency
            FROM eligible JOIN unnest(%(patterns)s::text[]) WITH ORDINALITY AS t(pattern, term)
            ON searchable ~* t.pattern
        )
        SELECT e.chunk_id,e.paper_id,e.file_id,e.filename,e.page,e.excerpt,
               array_agg(m.term ORDER BY m.term) AS matched,
               sum((1 + ln(1.0 + (SELECT count(*) FROM eligible)::float / m.frequency))
                   * (CASE WHEN strpos((%(patterns)s::text[])[m.term], '\\s+') > 0 THEN 2 ELSE 1 END)) AS score
        FROM matches m JOIN eligible e USING (chunk_id)
        GROUP BY e.chunk_id,e.paper_id,e.file_id,e.filename,e.page,e.excerpt
        ORDER BY score DESC, e.paper_id,e.page,e.chunk_id
    """
    # Take a best representative per subquestion before imposing the global limit.
    groups = [{term.casefold() for term in topic} for topic in topics]
    ranked: list[PassageHit] = []
    best: dict[int, str] = {}
    representatives = {}
    with psycopg.connect(database_url) as conn, conn.cursor(name="reader_terms") as cur:
        cur.execute(query, params)
        for cid, pid, fid, filename, page, excerpt, indices, _ in cur:
            hit = PassageHit(
                chunk_id=str(cid),
                paper_id=str(pid),
                file_id=str(fid),
                filename=filename,
                page=page,
                excerpt=excerpt,
                matched_keywords=[words[index - 1] for index in indices],
            )
            matched = {term.casefold() for term in hit["matched_keywords"]}
            if len(ranked) < 15:
                ranked.append(hit)
            for i, group in enumerate(groups):
                if i not in best and matched & group:
                    best[i] = str(cid)
                    representatives[str(cid)] = hit
            if len(ranked) == 15 and len(best) == len(groups):
                break
    chosen = {hit["chunk_id"]: hit for hit in ranked}
    for cid, hit in representatives.items():
        if cid not in chosen:
            removable = next(
                key for key in reversed(chosen) if key not in representatives
            )
            del chosen[removable]
            chosen[cid] = hit
    return list(chosen.values()), words, list(dict.fromkeys(best.values()))


def neighboring_chunks(
    database_url: str, user_id: str, paper_ids: list[str] | None, hits: list[PassageHit]
) -> dict[str, list[tuple[int | None, str]]]:
    """按同篇同页的真实偏移查找左右邻段，最终再次校验可读范围。"""
    query = f"""
        WITH anchors AS (
            SELECT c.id,c.paper_id,c.user_id,c.page,c.page_offset,c.content
            {_READY_PASSAGES} {_PASSAGE_SCOPE} AND c.id=ANY(%(anchors)s::uuid[])
        )
        SELECT a.id,a.page_offset,a.content,l.page_offset,l.content,r.page_offset,r.content
        FROM anchors a
        LEFT JOIN LATERAL (SELECT page_offset,content FROM chunks
            WHERE user_id=a.user_id AND paper_id=a.paper_id AND page=a.page
            AND page_offset<a.page_offset AND page_offset+length(content)>=a.page_offset
            ORDER BY page_offset DESC,id LIMIT 1) l ON true
        LEFT JOIN LATERAL (SELECT page_offset,content FROM chunks
            WHERE user_id=a.user_id AND paper_id=a.paper_id AND page=a.page
            AND page_offset>a.page_offset AND page_offset<=a.page_offset+length(a.content)
            ORDER BY page_offset,id LIMIT 1) r ON true
    """
    params = dict(
        user_id=user_id, paper_ids=paper_ids, anchors=[h["chunk_id"] for h in hits]
    )
    with psycopg.connect(database_url) as conn:
        rows = conn.execute(query, params).fetchall()
    return {
        str(cid): [
            (o, t)
            for o, t in ((offset, body), (lo, left), (ro, right))
            if t is not None
        ]
        for cid, offset, body, lo, left, ro, right in rows
    }
