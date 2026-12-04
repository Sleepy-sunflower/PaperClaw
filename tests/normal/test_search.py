"""检索结果、稳定排序和用户归属。"""

import psycopg
import pytest

from app.services.papers import process_next_task
from tests.e2e_real_upload import make_pdf
from tests.paper_helpers import register_and_login, upload_pdf
from tests.retrieval_helpers import authorization, search, store_passages, vector_at


@pytest.fixture
def token(retrieval_client, monkeypatch):
    monkeypatch.setattr(
        "app.services.search.send_embedding", lambda *args, **kw: vector_at()
    )
    return register_and_login(retrieval_client, "search-reader")


def test_search_reaches_body_text_in_a_ready_pdf(
    retrieval_client, test_database_url, token
):
    """Scenario: Search reaches body text in a ready PDF"""
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "biology.pdf",
        [(1, "光合作用发生在叶绿体", vector_at())],
    )
    response = search(retrieval_client, token, "光合作用", "keyword")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    assert [hit["excerpt"] for hit in response.json()["data"]] == [
        "光合作用发生在叶绿体"
    ]


def test_pending_failed_and_deleted_files_stay_absent(
    retrieval_client, test_database_url, token
):
    """Scenario: Pending failed and deleted files stay absent"""
    files = [
        store_passages(
            retrieval_client,
            test_database_url,
            token,
            f"{index}.pdf",
            [(1, f"needle {index}", vector_at())],
        )
        for index in range(5)
    ]
    with psycopg.connect(test_database_url) as connection:
        for (file_id, _), state in zip(files, ("待处理", "处理中", "失败")):
            connection.execute(
                "UPDATE ingest_tasks SET status = %s WHERE id = %s", (state, file_id)
            )
    response = retrieval_client.delete(
        f"/api/v1/paper-files/{files[-1][0]}", headers=authorization(token)
    )
    assert response.status_code == 200
    for mode in ("keyword", "vector"):
        result = search(retrieval_client, token, "needle", mode)
        assert result.status_code == 200
        assert [(hit["file_id"], hit["excerpt"]) for hit in result.json()["data"]] == [
            (files[3][0], "needle 3"),
        ]


def test_no_matching_passage_returns_an_empty_list(
    retrieval_client, test_database_url, token
):
    """Scenario: No matching passage returns an empty list"""
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "unrelated.pdf",
        [(1, "arithmetic", vector_at(-1))],
    )
    response = search(retrieval_client, token, "biology")
    assert response.status_code == 200
    assert response.json()["data"] == []


def test_default_and_explicit_vector_modes_agree(
    retrieval_client, test_database_url, token
):
    """Scenario: Default and explicit vector modes agree"""
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "semantics.pdf",
        [(1, "the study of plants", vector_at(0.5)), (2, "botany", vector_at(0.9))],
    )
    default = search(retrieval_client, token, "vegetation")
    explicit = search(retrieval_client, token, "vegetation", "vector")
    assert default.status_code == explicit.status_code == 200
    assert default.json()["data"] == explicit.json()["data"]
    assert [hit["page"] for hit in default.json()["data"]] == [2, 1]


def test_vector_similarity_is_derived_from_the_ranking_distance(
    retrieval_client,
    test_database_url,
    token,
):
    """Scenario: Vector similarity is derived from the ranking distance"""
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "physics.pdf",
        [(2, "Newton gravity", vector_at(0.8))],
    )
    keyword = search(retrieval_client, token, "Newton", "keyword")
    vector = search(retrieval_client, token, "Newton", "vector")
    assert keyword.status_code == vector.status_code == 200
    (keyword_hit,) = keyword.json()["data"]
    (vector_hit,) = vector.json()["data"]
    assert set(keyword_hit) == {
        "chunk_id",
        "paper_id",
        "file_id",
        "filename",
        "page",
        "excerpt",
    }
    similarity = vector_hit.pop("cosine_similarity")
    assert isinstance(similarity, float)
    assert similarity == pytest.approx(0.8)
    assert vector_hit == keyword_hit


def test_distance_threshold_and_result_limit_apply(
    retrieval_client, test_database_url, token
):
    """Scenario: Distance threshold and result limit apply"""
    file_id, _ = store_passages(
        retrieval_client,
        test_database_url,
        token,
        "distances.pdf",
        [
            (page, f"passage {page}", vector_at(cosine))
            for page, cosine in enumerate(
                (0.299, 0.301, 0.9, 1, 0.6, 0.8, 0.9), start=1
            )
        ],
    )
    response = search(retrieval_client, token, "topic")
    assert response.status_code == 200
    assert [hit["page"] for hit in response.json()["data"]] == [4, 3, 7, 6, 5]
    with psycopg.connect(test_database_url) as connection:
        connection.execute(
            "DELETE FROM chunks WHERE paper_id = (SELECT paper_id FROM ingest_tasks WHERE id = %s) AND page <> ALL (%s)",
            (file_id, [1, 2]),
        )
    response = search(retrieval_client, token, "topic")
    assert response.status_code == 200
    assert [hit["page"] for hit in response.json()["data"]] == [2]


def test_all_terms_occur_in_one_excerpt(retrieval_client, test_database_url, token):
    """Scenario: All terms occur in one excerpt"""
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "biology.pdf",
        [
            (1, "光合作用发生在叶绿体", vector_at(-1)),
            (2, "光合作用", vector_at()),
            (3, "叶绿体", vector_at()),
        ],
    )
    response = search(retrieval_client, token, " 光合作用\t叶绿体 ", "keyword")
    assert response.status_code == 200
    assert [hit["page"] for hit in response.json()["data"]] == [1]
    assert (
        search(retrieval_client, token, "光合作用叶绿体", "keyword").json()["data"]
        == []
    )


def test_filename_and_semantic_similarity_do_not_create_keyword_hits(
    retrieval_client,
    test_database_url,
    token,
):
    """Scenario: Filename and semantic similarity do not create keyword hits"""
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "数学.pdf",
        [(1, "算术", vector_at())],
    )
    response = search(retrieval_client, token, "数学", "keyword")
    assert response.status_code == 200
    assert response.json()["data"] == []


@pytest.mark.parametrize("query", ["newton", "100%", "foo_bar", r"C:\root", "'<em>'"])
def test_literal_special_characters_and_english_case_are_respected(
    retrieval_client,
    test_database_url,
    token,
    query,
):
    """Scenario: Literal special characters and English case are respected"""
    store_passages(
        retrieval_client,
        test_database_url,
        token,
        "literal.pdf",
        [
            (1, r"Newton 100% foo_bar C:\root '<em>'", vector_at()),
            (2, "Newtown 1000 fooXbar C:root <em>", vector_at()),
        ],
    )
    response = search(retrieval_client, token, query, "keyword")
    assert response.status_code == 200
    assert [hit["page"] for hit in response.json()["data"]] == [1]


def test_hit_points_to_the_original_pdf_page(
    retrieval_client, test_database_url, token, monkeypatch
):
    """Scenario: Hit points to the original PDF page"""
    monkeypatch.setattr("app.services.papers.send_embedding", lambda *args: vector_at())
    pdf = make_pdf(["First page", "Second page Newton"])
    upload = upload_pdf(retrieval_client, token, pdf, "physics.pdf")
    file_id = upload.json()["data"]["task_id"]
    assert process_next_task(test_database_url)
    with psycopg.connect(test_database_url) as connection:
        chunk_id, paper_id, excerpt = connection.execute(
            "SELECT id, paper_id, content FROM chunks WHERE page = 2"
        ).fetchone()
    response = search(retrieval_client, token, "Newton", "keyword")
    assert response.status_code == 200
    assert response.json()["data"] == [
        {
            "chunk_id": str(chunk_id),
            "paper_id": str(paper_id),
            "file_id": file_id,
            "filename": "physics.pdf",
            "page": 2,
            "excerpt": excerpt,
        }
    ]
    content = retrieval_client.get(
        f"/api/v1/paper-files/{file_id}/content", headers=authorization(token)
    )
    assert content.status_code == 200
    assert content.content == pdf


def test_another_users_identical_text_stays_private(
    retrieval_client, test_database_url, token
):
    """Scenario: Another user's identical text stays private"""
    other = register_and_login(retrieval_client, "another-reader")
    ours = store_passages(
        retrieval_client,
        test_database_url,
        token,
        "mine.pdf",
        [(2, "shared sentence", vector_at(0.6))],
    )
    theirs = store_passages(
        retrieval_client,
        test_database_url,
        other,
        "other.pdf",
        [(1, "shared sentence", vector_at())] * 6,
    )
    for mode in ("keyword", "vector"):
        response = search(retrieval_client, token, "shared sentence", mode)
        assert response.status_code == 200
        results = response.json()["data"]
        assert len(results) == 1
        hit = results[0]
        assert (hit["file_id"], hit["paper_id"]) == ours
        assert (hit["filename"], hit["page"], hit["excerpt"]) == (
            "mine.pdf",
            2,
            "shared sentence",
        )
        for other_id in theirs:
            assert other_id not in response.text
        assert "other.pdf" not in response.text
