"""Measure only the dedicated loopback API and the database created for this run."""

import argparse
import math
import multiprocessing
import os
import secrets
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, redirect_stdout
from pathlib import Path

import httpx
import psycopg
import uvicorn

from app.db.migrate import migrate_up
from app.db.papers import (keyword_passage_query, search_keyword_passages,
                           search_vector_passages, vector_passage_query)
from tests.gate_database import temporary_database
from tools import bench_data as data
from tools.measurement_output import save_result
from tools.quality_limits import LEVELS, ROUNDS, SAMPLES, plan_nodes, verify

OUTPUT = Path("test-reports/bench.json")


def serve(listener, database):
    for key in tuple(os.environ):
        if key.startswith(("LLM_", "EMBEDDING_")):
            del os.environ[key]
    os.environ["DATABASE_URL"] = database
    config = uvicorn.Config("app.main:create_app", factory=True, access_log=False, log_level="error")
    with open(os.devnull, "w") as quiet, redirect_stdout(quiet):
        uvicorn.Server(config).run(sockets=[listener])


@contextmanager
def local_api(database):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = multiprocessing.get_context("spawn").Process(target=serve, args=(listener, database))
        server.start()
        try:
            with httpx.Client(base_url=url, trust_env=False, timeout=10) as client:
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and server.is_alive():
                    try:
                        if client.get("/health", timeout=1).status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(0.1)
                else:
                    raise RuntimeError("临时检索 API 启动失败")
                yield client
        finally:
            server.terminate()
            server.join(10)
            if server.is_alive():
                server.kill()
                server.join()
            server.close()


def query_plans(database):
    keywords, vectors = data.expected(0)
    owner = data.identifier("user", 0)
    plans = {}
    with psycopg.connect(database) as db:
        for words, hits in keywords.items():
            query, params = keyword_passage_query(owner, words.split())
            if search_keyword_passages(database, owner, words.split()) != hits:
                raise ValueError(f"关键词出处不符 {words}")
            plans[words] = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query, params).fetchone()[0][0]
        vector = data.unit_vector(1)
        if search_vector_passages(database, owner, vector) != vectors:
            raise ValueError("向量排序或出处不符")
        query, params = vector_passage_query(owner, vector)
        plans["vector"] = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query, params).fetchone()[0][0]
    return plans


def requests_for(client, password):
    cases = []
    for owner in (0, 1):
        login = client.post("/api/v1/sessions", json={"username": data.username(owner), "password": password})
        login.raise_for_status()
        headers = {"Authorization": "Bearer " + login.json()["data"]["token"]}
        keywords, _ = data.expected(owner)
        for query, expected in keywords.items():
            cases.append((headers, query, expected))
    return cases


def measure_request(client, case):
    headers, query, expected = case
    start = time.perf_counter()
    try:
        response = client.get("/api/v1/search", params={"mode": "keyword", "q": query}, headers=headers)
        elapsed = time.perf_counter() - start
        body = response.json()
        correct = (response.status_code == 200 and isinstance(body, dict)
                   and body.get("code") == "ok" and body.get("data") == expected
                   and bool(response.headers.get("x-request-id"))
                   and body.get("request_id") == response.headers["x-request-id"])
    except (httpx.RequestError, ValueError):
        return time.perf_counter() - start, False
    return elapsed, correct


def summarize_round(samples, seconds):
    durations = sorted(duration * 1000 for duration, _ in samples)
    successful = sum(ok for _, ok in samples)
    count = len(samples)
    return {"count": count, "seconds": seconds, "rps": successful / seconds,
            "errors": count - successful, "error_rate": (count - successful) / count,
            "p95_ms": durations[math.ceil(0.95 * count) - 1]}


def measure(client, cases, level):
    def request(index):
        return measure_request(client, cases[index % len(cases)])

    with ThreadPoolExecutor(max_workers=level) as pool:
        if not all(ok for _, ok in pool.map(request, range(20))):
            raise ValueError(f"并发 {level} 预热响应错误")
        rows = []
        for _ in range(ROUNDS):
            start = time.perf_counter()
            samples = list(pool.map(request, range(SAMPLES)))
            row = summarize_round(samples, time.perf_counter() - start)
            rows.append(row)
            print(f"并发 {level} 第 {len(rows)} 轮 {row}", flush=True)
        return rows


def collect():
    password = secrets.token_urlsafe(24)
    with temporary_database() as database:
        migrate_up(database)
        corpus = data.seed_database(database, password)
        plans = query_plans(database)
        for query, plan in plans.items():
            print(f"{query} 计划 {plan['Planning Time']} ms，执行 {plan['Execution Time']} ms")
            for node in plan_nodes(plan["Plan"]):
                if "Relation Name" in node or "Sort Method" in node:
                    print(" ", node["Node Type"], node.get("Relation Name", node.get("Sort Method")),
                          f"实际行 {node['Actual Rows']} × {node['Actual Loops']}，"
                          f"过滤 {node.get('Rows Removed by Filter', 0)}，"
                          f"缓冲命中/读取 {node['Shared Hit Blocks']}/{node['Shared Read Blocks']}")
        with local_api(database) as client:
            cases = requests_for(client, password)
            if not all(measure_request(client, case)[1] for case in cases):
                raise ValueError("造数后账号归属预检失败")
            rounds = {str(level): measure(client, cases, level) for level in LEVELS}
    result = {"corpus": corpus, "plans": plans, "rounds": rounds}
    save_result(OUTPUT, result)
    print(f"执行计划及各轮指标已保存于 {OUTPUT}")
    if any(row["errors"] for rows in rounds.values() for row in rows):
        raise ValueError("正式轮次有错误请求，详见各轮指标")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", action="store_true", help="apply the repository thresholds")
    args = parser.parse_args()
    result = collect()
    if args.gate:
        verify("bench", result)
