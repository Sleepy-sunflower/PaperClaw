"""融合阅读助手的两路检索，围绕命中构造有界的原文窗口。"""

from concurrent.futures import ThreadPoolExecutor

from app.db.papers import PassageHit
from app.db.reader_retrieval import lexical_hits, neighboring_chunks
from app.services.reader_terms import question_topics
from app.services.search import search_vector


def join_text(left: tuple[int, str], right: tuple[int, str]) -> tuple[int, str] | None:
    """只在连续且重叠正文完全相同时合并位置区间。"""
    (start, text), (other_start, other) = sorted(
        (left, right), key=lambda part: part[0]
    )
    offset = other_start - start
    if offset > len(text):
        return None
    overlap = min(len(other), len(text) - offset)
    if text[offset : offset + overlap] != other[:overlap]:
        return None
    return start, text + other[overlap:]


def evidence_windows(ranked: list[PassageHit], neighbors: dict) -> list[PassageHit]:
    """按排名合并同页的可校验原文；字符和窗口预算均在合并后计数。"""
    selected: list[tuple[PassageHit, int | None]] = []
    for hit in ranked:
        parts = neighbors.get(hit["chunk_id"])
        if not parts:
            continue
        anchor = parts[0]
        expanded = anchor
        for neighbor in parts[1:]:
            combined = join_text(expanded, neighbor)
            if combined is not None:
                expanded = combined
        for offset, text in dict.fromkeys((expanded, anchor)):
            overlaps = []
            for i, (old, start) in enumerate(selected):
                if (
                    start is None
                    or offset is None
                    or (old["paper_id"], old["page"]) != (hit["paper_id"], hit["page"])
                ):
                    continue
                merged = join_text((start, old["excerpt"]), (offset, text))
                if merged is not None:
                    overlaps.append(i)
                    offset, text = merged
            keep = [
                (row, pos) for i, (row, pos) in enumerate(selected) if i not in overlaps
            ]
            if (
                len(keep) >= 10
                or len(text) + sum(len(row["excerpt"]) for row, _ in keep) > 8000
            ):
                continue
            at = overlaps[0] if overlaps else len(keep)
            contributors = [selected[i][0] for i in overlaps] + [hit]
            window: PassageHit = {**contributors[0], "excerpt": text}
            similarities = [
                row["cosine_similarity"]
                for row in contributors
                if "cosine_similarity" in row
            ]
            if similarities:
                window["cosine_similarity"] = max(similarities)
            matched = dict.fromkeys(
                term for row in contributors for term in row.get("matched_keywords", [])
            )
            if matched:
                window["matched_keywords"] = list(matched)
            keep.insert(at, (window, offset))
            selected = keep
            break
    return [hit for hit, _ in selected]


def retrieve_evidence(
    database_url: str, user_id: str, question: str, paper_ids: list[str] | None
) -> tuple[list[PassageHit], list[str]]:
    """并行取得词法、向量排名，再按 RRF 排序，优先覆盖不同子问题。"""
    topics = question_topics(question)
    with ThreadPoolExecutor(max_workers=1) as worker:
        lexical = worker.submit(lexical_hits, database_url, user_id, paper_ids, topics)
        vectors = search_vector(
            database_url, user_id, question, paper_ids=paper_ids, limit=15
        )
        words, keywords, representatives = lexical.result()
    scores: dict[str, float] = {}
    hits: dict[str, PassageHit] = {}
    for ranking in (vectors, words):
        for rank, hit in enumerate(ranking, 1):
            cid = hit["chunk_id"]
            if cid in hits:
                hits[cid].update(hit)
            else:
                hits[cid] = hit.copy()
            scores[cid] = scores.get(cid, 0) + 1 / (60 + rank)
    ordered = sorted(
        hits.values(),
        key=lambda hit: (
            -scores[hit["chunk_id"]],
            hit["paper_id"],
            hit["page"],
            hit["chunk_id"],
        ),
    )
    if len(topics) > 1:
        preferred = [hits[cid] for cid in representatives]
        ordered = preferred + [
            hit for hit in ordered if hit["chunk_id"] not in representatives
        ]
    if not ordered:
        return [], keywords
    return (
        evidence_windows(
            ordered, neighboring_chunks(database_url, user_id, paper_ids, ordered)
        ),
        keywords,
    )
