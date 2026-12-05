"""Gate fresh measurements and replay recorded evidence with identical verdicts."""

import json
import math
import statistics
import sys
from collections.abc import Mapping
from pathlib import Path

from tools.bench_data import PAGES, PAPERS, SEED, USERS, queries
from tools.shared_coverage import MODULES

LIMITS = Path(__file__).with_name("quality-limits.json")
TABLES = {"papers", "chunks", "ingest_tasks"}
LEVELS = (1, 10)
ROUNDS = 3
SAMPLES = 200


def number(value, label, *, minimum=0):
    if type(value) not in (int, float) or not math.isfinite(value) or value < minimum:
        raise ValueError(f"{label} 缺少有效数值")
    return value


def positive(value, label):
    if number(value, label) == 0:
        raise ValueError(f"{label} 必须大于零")
    return value


def plan_nodes(node):
    yield node
    for child in node.get("Plans", []):
        yield from plan_nodes(child)


def check_plans(plans):
    if set(plans) != {*queries(0), "vector"}:
        raise ValueError("检索执行计划缺失或不匹配")
    for query, plan in plans.items():
        for name in ("Planning Time", "Execution Time"):
            number(plan.get(name), f"{query} {name}")
        tables = set()
        for node in plan_nodes(plan["Plan"]):
            relation = node.get("Relation Name")
            if relation not in TABLES:
                continue
            tables.add(relation)
            kind = node["Node Type"]
            if kind in {"Seq Scan", "Parallel Seq Scan"}:
                raise ValueError(f"{query} 全表扫描 {relation}")
            for metric in ("Actual Rows", "Actual Loops", "Shared Hit Blocks", "Shared Read Blocks"):
                number(node.get(metric), f"{query} {relation} {metric}")
        if tables != TABLES:
            raise ValueError(f"{query} 执行计划缺少业务表 {TABLES - tables}")


def check_bench(result, limits):
    corpus = result["corpus"]
    expected = {"seed": SEED, "users": USERS, "ready_papers": USERS * PAPERS,
                "ready_chunks": USERS * PAPERS * PAGES, "pending_chunks": 1}
    if any(corpus.get(k) != v for k, v in expected.items()):
        raise ValueError("检索数据规模与固定负载不符")
    check_plans(result["plans"])
    if set(result["rounds"]) != {str(level) for level in LEVELS}:
        raise ValueError("并发档位不完整")
    for level in LEVELS:
        label = f"并发 {level}"
        rounds = result["rounds"].get(str(level), [])
        if len(rounds) != ROUNDS:
            raise ValueError(f"{label} 正式轮次不完整")
        for row in rounds:
            if row["count"] != SAMPLES or row["errors"] != 0 or row["error_rate"] != 0:
                raise ValueError(f"{label} 请求样本不完整或有错误 {row}")
            seconds = positive(row["seconds"], label + " 时长")
            rps = positive(row["rps"], label + " 吞吐")
            if not math.isclose(SAMPLES / seconds, rps):
                raise ValueError(f"{label} 吞吐与轮次计数不符")
            positive(row["p95_ms"], label + " P95")
        p95 = statistics.median(row["p95_ms"] for row in rounds)
        throughput = statistics.median(row["rps"] for row in rounds)
        floor = positive(limits[str(level)]["min_rps"], label + " 吞吐下限")
        ceiling = positive(limits[str(level)]["max_p95_ms"], label + " P95 上限")
        print(f"{label} P95 {p95:.2f} ms（上限 {ceiling}），吞吐 {throughput:.2f} req/s（下限 {floor}）")
        if p95 > ceiling:
            raise ValueError(f"{label} P95 {p95:.2f} ms 高于上限 {ceiling}")
        if throughput < floor:
            raise ValueError(f"{label} 吞吐 {throughput:.2f} req/s 低于下限 {floor}")


def check_coverage(result, minimum):
    if not isinstance(result, Mapping) or set(result) != set(MODULES):
        raise ValueError("覆盖率数据缺少预定模块或范围变动")
    positive(minimum, "覆盖率下限")
    if minimum > 100:
        raise ValueError("覆盖率下限超过 100%")
    covered = total = 0
    for name, row in result.items():
        good, size, missing = row["covered"], row["total"], row["missing"]
        if (type(size) is not int or type(good) is not int or not 0 <= good <= size or size == 0
                or not isinstance(missing, list) or len(set(missing)) != size - good
                or len(missing) != size - good or any(type(line) is not int or line <= 0 for line in missing)):
            raise ValueError(f"{name} 覆盖率数据无效")
        covered += good
        total += size
    print(f"公共函数 {covered}/{total} = {100 * covered / total:.2f}%（下限 {minimum}%）")
    if 100 * covered < minimum * total:
        raise ValueError("公共函数覆盖率低于下限")


def verify(kind, result):
    limits = json.loads(LIMITS.read_text(encoding="utf-8"))
    if kind == "bench":
        check_bench(result, limits["bench"])
    elif kind == "coverage":
        check_coverage(result, limits["min_coverage_percent"])
    else:
        raise ValueError(f"未知指标 {kind}")


if __name__ == "__main__":
    try:
        kind, path = sys.argv[1:]
        verify(kind, json.loads(Path(path).read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"质量门禁失败 {error}")
