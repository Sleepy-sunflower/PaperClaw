"""Validate calculations and the boundary where a measured gate should pass."""

import httpx
from coverage import CoverageData

from tools import quality_limits as limits
from tools.benchmark import measure_request, summarize_round
from tools.shared_coverage import MODULES, ROOT, summarize


def test_nearest_rank_and_successful_throughput():
    samples = [(i / 1000, i != 20) for i in range(1, 21)]
    assert summarize_round(samples, 2) == {
        "count": 20, "seconds": 2, "rps": 9.5, "errors": 1, "error_rate": 0.05, "p95_ms": 19,
    }


def test_success_status_with_wrong_source_counts_as_error():
    def response(request):
        return httpx.Response(200, json={"code": "ok", "data": [{"file_id": "other"}], "request_id": "id"},
                              headers={"x-request-id": "id"})
    with httpx.Client(transport=httpx.MockTransport(response), base_url="http://test") as client:
        assert not measure_request(client, ({}, "term", [{"file_id": "own"}]))[1]


def test_unexecuted_modules_still_count_in_coverage(tmp_path):
    path = tmp_path / "measurement"
    data = CoverageData(basename=str(path))
    data.add_lines({str(ROOT / MODULES[0]): {1}})
    data.write()
    result = summarize(path)
    assert set(result) == set(MODULES)
    for name in MODULES[1:]:
        assert result[name]["covered"] == 0
        assert result[name]["total"] == len(result[name]["missing"]) > 0


def test_coverage_exactly_at_threshold_passes():
    result = {name: {"covered": 1, "total": 2, "missing": [2]} for name in MODULES}
    limits.check_coverage(result, 50)
