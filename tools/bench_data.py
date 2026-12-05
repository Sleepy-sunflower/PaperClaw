"""Fixed synthetic corpus and independent expected results for the retrieval benchmark."""

import hashlib
from uuid import NAMESPACE_URL, uuid5

import psycopg

SEED = "paperclaw-bench-v1"
USERS = 32
PAPERS = 32
PAGES = 8


def identifier(*parts):
    return str(uuid5(NAMESPACE_URL, "/".join(map(str, (SEED, *parts)))))


def username(owner):
    return f"bench-reader-{owner:02d}"


def unit_vector(page):
    vector = [0.0] * 2048
    vector[page - 1] = 1.0
    return vector


def queries(owner):
    return (f"owner{owner:02d} doc07", "shared quartz", "tide basalt", "missingterm")


def passages(owner, doc):
    paper = identifier("paper", owner, doc)
    for page in range(1, PAGES + 1):
        subject = "shared quartz" if page == 1 else "tide basalt" if page == 4 else "soil"
        yield {"paper_id": paper, "file_id": identifier("file", owner, doc),
               "chunk_id": identifier("chunk", owner, doc, page), "page": page,
               "filename": f"reader-{owner}-paper-{doc}.pdf",
               "excerpt": f"owner{owner:02d} doc{doc:02d} page{page} {subject}"}


def expected(owner):
    rows = [hit for doc in range(PAPERS) for hit in passages(owner, doc)]
    rows.sort(key=lambda hit: (hit["paper_id"], hit["page"], hit["chunk_id"]))
    keywords = {query: [row for row in rows if all(term in row["excerpt"]
                for term in query.split())][:5] for query in queries(owner)}
    vectors = [dict(row, cosine_similarity=1.0) for row in rows if row["page"] == 1][:5]
    return keywords, vectors


def seed_database(url, password):
    """Only called with the freshly created temporary database."""
    from app.services.passwords import hash_password

    synthetic_hash = hash_password(password)
    vectors = {page: "[" + ",".join(map(str, unit_vector(page))) + "]" for page in range(1, PAGES + 1)}
    with psycopg.connect(url) as db:
        with db.cursor().copy("COPY users (id,username,password_hash) FROM STDIN") as copy:
            for owner in range(USERS):
                copy.write_row((identifier("user", owner), username(owner), synthetic_hash))
        # A pending control for reader 0 has matching text and a stored chunk.
        documents = [(owner, doc) for owner in range(USERS) for doc in range(PAPERS)]
        documents.append((0, PAPERS))
        with db.cursor().copy("COPY papers (id,user_id,filename,content_sha256) FROM STDIN") as copy:
            for owner, doc in documents:
                hit = next(passages(owner, doc))
                digest = hashlib.sha256(hit["filename"].encode()).hexdigest()
                copy.write_row((hit["paper_id"], identifier("user", owner), hit["filename"], digest))
        with db.cursor().copy("""
            COPY ingest_tasks (id,user_id,filename,content_sha256,pdf,status,paper_id,page_count)
            FROM STDIN""") as copy:
            for owner, doc in documents:
                hit = next(passages(owner, doc))
                digest = hashlib.sha256(hit["filename"].encode()).hexdigest()
                copy.write_row((hit["file_id"], identifier("user", owner), hit["filename"],
                                digest, b"%PDF-1.4 synthetic", "待处理" if doc == PAPERS else "已可检索",
                                hit["paper_id"], 1 if doc == PAPERS else PAGES))
        with db.cursor().copy("COPY chunks (id,paper_id,user_id,page,content,embedding) FROM STDIN") as copy:
            for owner, doc in documents:
                for hit in passages(owner, doc):
                    copy.write_row((hit["chunk_id"], hit["paper_id"], identifier("user", owner),
                                    hit["page"], hit["excerpt"], vectors[hit["page"]]))
                    if doc == PAPERS:
                        break
        counts = db.execute("""
            SELECT (SELECT count(*) FROM users), count(DISTINCT p.id), count(c.id),
                   count(c.id) FILTER (WHERE t.status <> '已可检索')
            FROM papers p JOIN chunks c ON c.paper_id=p.id JOIN ingest_tasks t ON t.paper_id=p.id
        """).fetchone()
        if counts != (USERS, USERS * PAPERS + 1, USERS * PAPERS * PAGES + 1, 1):
            raise ValueError(f"造数不完整 {counts}")
        fingerprint = hashlib.sha256()
        for row in db.execute("""
            SELECT t.user_id,t.id,t.paper_id,c.id,c.page,c.content,t.status
            FROM ingest_tasks t JOIN chunks c ON c.paper_id=t.paper_id ORDER BY c.id
        """):
            fingerprint.update(("|".join(map(str, row)) + "\n").encode())
        db.execute("ANALYZE")
        version = db.execute("SHOW server_version").fetchone()[0]
        vector_version = db.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()[0]
    return {"seed": SEED, "users": counts[0], "ready_papers": counts[1] - 1,
            "ready_chunks": counts[2] - counts[3], "pending_chunks": counts[3],
            "fingerprint": fingerprint.hexdigest(), "postgres": version, "pgvector": vector_version}
