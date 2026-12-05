"""门禁拒绝缺失的检查和不可用的扫描。"""

import subprocess

import pytest

from tools import merge_gate, security_audit


def test_a_failed_or_unavailable_stage_stops_the_gate():
    """Scenario: A failed or unavailable stage stops the gate"""
    def unavailable():
        raise FileNotFoundError("工具未安装")
    assert merge_gate.run_stages([("测试", unavailable)]) != 0


@pytest.mark.parametrize("data", [b"", b'{"error":"registry unavailable"}'])
def test_an_incomplete_scan_never_looks_clean(monkeypatch, data):
    """Scenario: Security findings and incomplete scans block delivery"""
    result = subprocess.CompletedProcess(["audit"], 1, stdout=data)
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: result)
    with pytest.raises(RuntimeError):
        security_audit.audit_json(["audit"], ".")
