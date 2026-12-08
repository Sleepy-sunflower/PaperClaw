"""Measured gates reject incomplete data, whole-table scans, and real regressions."""

import pytest

from tools import bench_data, merge_gate
from tools import quality_limits as gate


@pytest.fixture
def measurement():
    scans = [
        {"Node Type": "Index Scan", "Relation Name": table, "Actual Rows": 1,
         "Actual Loops": 1, "Shared Hit Blocks": 1, "Shared Read Blocks": 0}
        for table in sorted(gate.TABLES)
    ]
    plan = {"Planning Time": 1, "Execution Time": 2, "Plan": {"Node Type": "Nested Loop", "Plans": scans}}
    row = {"count": 200, "seconds": 2, "rps": 100, "p95_ms": 20, "errors": 0, "error_rate": 0}
    return {
        "corpus": {"seed": bench_data.SEED, "users": 32, "ready_papers": 1024,
                   "ready_chunks": 8192, "pending_chunks": 1},
        "plans": {key: plan for key in (*bench_data.queries(0), "vector")},
        "rounds": {str(level): [dict(row) for _ in range(3)] for level in (1, 10)},
    }


@pytest.fixture
def thresholds():
    return {str(level): {"max_p95_ms": 20, "min_rps": 100} for level in (1, 10)}


def test_latency_and_throughput_at_limits_pass(measurement, thresholds):
    """Scenario: Authenticated keyword requests meet latency and throughput thresholds."""
    gate.check_bench(measurement, thresholds)


@pytest.mark.parametrize(("field", "limit", "message"), [
    ("max_p95_ms", 19, "P95"), ("min_rps", 101, "吞吐"),
    ("max_p95_ms", float("nan"), "有效数值"),
])
def test_each_performance_threshold_blocks(measurement, thresholds, field, limit, message):
    """Scenario: A regression or incomplete measurement blocks the check."""
    thresholds["10"][field] = limit
    with pytest.raises(ValueError, match=message):
        gate.check_bench(measurement, thresholds)


@pytest.mark.parametrize("node_type", ["Seq Scan", "Parallel Seq Scan"])
def test_actual_queries_with_full_scan_block(measurement, thresholds, node_type):
    """Scenario: Actual queries meet the scan criterion."""
    node = measurement["plans"]["vector"]["Plan"]["Plans"][0]
    node.update({"Node Type": node_type, "Parallel Aware": True})
    with pytest.raises(ValueError, match="全表扫描"):
        gate.check_bench(measurement, thresholds)


def test_missing_plan_or_round_is_not_green(measurement, thresholds):
    vector = measurement["plans"].pop("vector")
    with pytest.raises(ValueError, match="计划缺失"):
        gate.check_bench(measurement, thresholds)
    measurement["plans"]["vector"] = vector
    measurement["rounds"]["1"].pop()
    with pytest.raises(ValueError, match="轮次不完整"):
        gate.check_bench(measurement, thresholds)


@pytest.mark.parametrize(("field", "bad"), [("errors", 1), ("count", 199), ("seconds", 0),
                                             ("p95_ms", float("inf")), ("rps", 200)])
def test_bad_or_incomplete_round_blocks(measurement, thresholds, field, bad):
    measurement["rounds"]["1"][0][field] = bad
    with pytest.raises(ValueError):
        gate.check_bench(measurement, thresholds)


def test_missing_coverage_or_a_shortfall_blocks_check():
    """Scenario: Missing coverage or a shortfall blocks the check."""
    result = {name: {"covered": 1, "total": 2, "missing": [2]} for name in gate.MODULES}
    with pytest.raises(ValueError, match="低于下限"):
        gate.check_coverage(result, 51)
    result.pop(gate.MODULES[0])
    with pytest.raises(ValueError, match="缺少预定模块"):
        gate.check_coverage(result, 50)


@pytest.mark.parametrize("failing_stage", ["coverage_gate", "bench"])
def test_new_stage_failure_reaches_make_check(monkeypatch, failing_stage):
    def fail(*args):
        raise ValueError("模拟本轮指标超限")

    monkeypatch.setattr(merge_gate, "run", lambda *args, **kwargs: None)
    monkeypatch.setattr(merge_gate, "coverage_gate", lambda: None)
    monkeypatch.setattr(merge_gate, "bench", lambda *args: None)
    monkeypatch.setattr(merge_gate, failing_stage, fail)
    assert merge_gate.main("check") != 0
