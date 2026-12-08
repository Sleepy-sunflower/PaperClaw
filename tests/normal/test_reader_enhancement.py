"""混合检索、老片段定位、证据统计以及问题模板回归。"""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import psycopg

from app.db.backfill_positions import backfill_positions
from app.db.migrate import migrate_down, migrate_up
from app.services.reader_evidence import evidence_windows
from app.services.reader_terms import question_topics
from app.services.papers import process_next_task
from tests.paper_helpers import make_pdf, register_and_login, sample_text, upload_pdf
from tests.question_helpers import answer_events, ask
from tests.reader_config_helpers import configurations
from tests.retrieval_helpers import authorization, store_passages, vector_at


def test_lexical_and_semantic_evidence_complement_each_other(
    retrieval_client, test_database_url, chat_gateway
):
    client = retrieval_client
    owner = register_and_login(client, "hybrid-reader")
    other = register_and_login(client, "hybrid-other")
    pieces = [
        (1, "lunar semantic", vector_at()),
        (2, "Precise QXYZ-9", vector_at(0.1)),
        (3, "QXYZ-9 repeated", vector_at()),
    ]
    _, selected = store_passages(client, test_database_url, owner, "sample.pdf", pieces)
    store_passages(client, test_database_url, other, "foreign.pdf", pieces)
    events = answer_events(
        ask(client, owner, "QXYZ-9 qxyz-9 missing", paper_id=selected)
    )
    sources = events[0][1]["data"]
    assert len(sources) == 3 and {s["paper_id"] for s in sources} == {selected}
    assert {s["excerpt"] for s in sources} == {p[1] for p in pieces}
    semantic, lexical, both = sorted(sources, key=lambda s: s["page"])
    assert semantic["cosine_similarity"] == 1.0 and "matched_keywords" not in semantic
    assert (
        lexical["matched_keywords"] == ["QXYZ-9"] and "cosine_similarity" not in lexical
    )
    assert both["cosine_similarity"] == 1.0 and both["matched_keywords"] == ["QXYZ-9"]
    assert events[-1][1]["data"]["keywords"] == ["QXYZ-9", "missing"]
    assert [
        p["excerpt"]
        for p in json.loads(chat_gateway.requests[0]["messages"][1]["content"])[
            "passages"
        ]
    ] == [s["excerpt"] for s in sources]


def test_no_match_reports_executed_keywords(
    retrieval_client, test_database_url, chat_gateway
):
    token = register_and_login(retrieval_client, "empty-keywords")
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "other.pdf",
        [(1, "Different", vector_at(0.05))],
    )
    events = answer_events(ask(retrieval_client, token, "alpha beta"))
    assert [x[0] for x in events] == ["done"]
    assert events[0][1]["data"] == {
        "outcome": "no_match",
        "keywords": ["alpha", "beta"],
    }
    assert not chat_gateway.requests


def test_expanded_context_respects_page_and_legacy_positions():
    def hit(i, page, excerpt):
        return dict(
            chunk_id=i,
            paper_id="p",
            file_id="f",
            filename="file",
            page=page,
            excerpt=excerpt,
        )

    hits = [
        hit("a", 1, "size 30"),
        hit("b", 1, "300,000"),
        hit("c", 2, "next"),
        hit("d", 1, "unknown"),
    ]
    hits[0].update(cosine_similarity=0.56, matched_keywords=["size"])
    hits[1].update(cosine_similarity=0.87, matched_keywords=["size", "300"])
    hits[2].update(matched_keywords=["next"])
    neighbors = {
        "a": [(0, "size 30"), (5, "300,000")],
        "b": [(5, "300,000"), (0, "size 30")],
        "c": [(0, "next")],
        "d": [(None, "unknown")],
    }
    (expanded,) = evidence_windows([hits[0]], neighbors)
    assert expanded["excerpt"] == "size 300,000"
    assert expanded["matched_keywords"] == ["size"]
    rows = evidence_windows(hits, neighbors)
    assert [(h["chunk_id"], h["page"], h["excerpt"]) for h in rows] == [
        ("a", 1, "size 300,000"),
        ("c", 2, "next"),
        ("d", 1, "unknown"),
    ]
    assert rows[0]["cosine_similarity"] == 0.87
    assert rows[0]["matched_keywords"] == ["size", "300"]
    assert "cosine_similarity" not in rows[1]
    assert rows[1]["matched_keywords"] == ["next"]


def test_legacy_position_backfill_is_repeatable(retrieval_client, test_database_url):
    token = register_and_login(retrieval_client, "backfill")
    _, pid = store_passages(
        retrieval_client,
        test_database_url,
        token,
        "repeat-repeat.pdf",
        [
            (1, "repeat", vector_at()),
            (1, ".pdf", vector_at()),
            (2, "absent", vector_at()),
        ],
    )
    with psycopg.connect(test_database_url) as conn:
        before = conn.execute(
            "SELECT id,embedding::text FROM chunks WHERE paper_id=%s ORDER BY id",
            (pid,),
        ).fetchall()
    assert backfill_positions(test_database_url) == 1
    assert backfill_positions(test_database_url) == 0
    with psycopg.connect(test_database_url) as conn:
        assert dict(
            conn.execute(
                "SELECT content,page_offset FROM chunks WHERE paper_id=%s", (pid,)
            ).fetchall()
        ) == {"repeat": None, ".pdf": 13, "absent": None}
        assert (
            conn.execute(
                "SELECT id,embedding::text FROM chunks WHERE paper_id=%s ORDER BY id",
                (pid,),
            ).fetchall()
            == before
        )


def test_backfill_can_resume_while_a_new_paper_is_ingested(
    retrieval_client, test_database_url, monkeypatch
):
    owner = register_and_login(retrieval_client, "concurrent-backfill")
    _, old_id = store_passages(
        retrieval_client,
        test_database_url,
        owner,
        "first-second.pdf",
        [(1, word, vector_at()) for word in ("first", "second")],
    )
    # 模拟前一批已经提交，下一批需要在另一个文件入库期间续跑。
    with psycopg.connect(test_database_url) as conn:
        conn.execute(
            "UPDATE chunks SET page_offset=0 WHERE paper_id=%s AND content='first'",
            (old_id,),
        )
    started, release = Event(), Event()

    def embed(*args):
        started.set()
        assert release.wait(15)
        return vector_at()

    monkeypatch.setattr("app.services.papers.send_embedding", embed)
    assert (
        upload_pdf(retrieval_client, owner, make_pdf(sample_text())).status_code == 202
    )
    with ThreadPoolExecutor(max_workers=1) as pool:
        upload = pool.submit(process_next_task, test_database_url)
        try:
            assert started.wait(15)
            assert backfill_positions(test_database_url) == 1
        finally:
            release.set()
        assert upload.result()
    assert backfill_positions(test_database_url) == 0
    with psycopg.connect(test_database_url) as conn:
        assert conn.execute(
            "SELECT content,page_offset FROM chunks WHERE paper_id=%s ORDER BY page_offset",
            (old_id,),
        ).fetchall() == [("first", 0), ("second", 6)]
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM chunks WHERE paper_id<>%s AND page_offset IS NOT NULL",
                (old_id,),
            ).fetchone()[0]
            > 1
        )


def test_templates_migrate_validate_and_round_trip(retrieval_client, test_database_url):
    c = retrieval_client
    t = register_and_login(c, "template-owner")
    other = register_and_login(c, "template-other")
    original = configurations(c, t, "agents")[0]
    url = "/api/v1/agents/" + original["id"]
    auth = authorization(t)
    try:
        migrate_down(test_database_url, "007_reader_evidence")
    finally:
        migrate_up(test_database_url)
    assert c.get(url, headers=auth).json()["data"] == original
    assert original["question_templates"] == []
    templates = ["a", "b", "c", "d", "<tag>\n续"]
    assert (
        c.patch(url, headers=auth, json={"question_templates": templates}).json()[
            "data"
        ]["question_templates"]
        == templates
    )
    assert (
        c.patch(url, headers=auth, json={"name": "Saved"}).json()["data"][
            "question_templates"
        ]
        == templates
    )
    for bad in (templates + ["f"], ["   "], [9], ["字" * 1001], None):
        assert (
            c.patch(
                url,
                headers=auth,
                json={"role_prompt": "unused", "question_templates": bad},
            ).status_code
            == 400
        )
    saved = c.get(url, headers=auth).json()["data"]
    assert (
        saved["question_templates"] == templates
        and saved["role_prompt"] == original["role_prompt"]
    )
    assert (
        c.patch(
            url, headers=authorization(other), json={"question_templates": []}
        ).status_code
        == 404
    )
    assert c.get(url).status_code == 401
    assert (
        c.patch(url, headers=auth, json={"question_templates": []}).json()["data"][
            "question_templates"
        ]
        == []
    )


def test_multilingual_scientific_terms_and_literals():
    topics = question_topics("强化学习用了什么算法？比较 “X_Y%” 和 RL。")
    flat = [term for group in topics for term in group]
    assert {"强化学习", "reinforcement learning", "algorithm", "X_Y%", "RL"} <= set(
        flat
    )
    assert not question_topics("what is the question?")
