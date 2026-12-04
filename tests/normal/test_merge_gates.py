import json
import subprocess

import pytest

from tools import merge_gate, review_record, security_audit


def test_clean_checkout_passes_all_stages(monkeypatch):
    """Scenario: Clean checkout passes all stages"""
    calls = []
    monkeypatch.setattr(merge_gate, "pytest_gate", lambda: calls.append("pytest"))
    monkeypatch.setattr(merge_gate, "run", lambda *args, **kwargs: calls.append(args[0]))
    assert merge_gate.main("check") == 0
    assert calls == ["pytest", "npm", "node", "openspec"]


def test_all_security_checks_pass(monkeypatch):
    """Scenario: All security checks pass"""
    calls = []
    monkeypatch.setattr(security_audit, "python_dependencies", calls.append)
    monkeypatch.setattr(security_audit, "frontend_dependencies", lambda: calls.append("frontend"))
    monkeypatch.setattr(security_audit, "scan_secrets", lambda: calls.append("secrets"))
    monkeypatch.setattr(merge_gate, "pytest_gate", lambda *args: calls.extend(args))
    assert merge_gate.main("check-security") == 0
    assert calls == ["backend", "companion", "frontend", "secrets", *merge_gate.AUTH_TESTS]
    security_audit.report_findings([])


HEAD = "a" * 40
RECORD = f"""## 验收审核
审核提交 = {HEAD}
核查对象 = 检索接口
核查方法 = 两账号同文检索
实测结果 = 仅返回本账号文件
审核结论 = 通过
"""


def test_the_reviewed_revision_becomes_eligible():
    """Scenario: The reviewed revision becomes eligible"""
    review_record.verify(RECORD, HEAD, "admin")


@pytest.mark.parametrize("body,head,permission", [
    ("", HEAD, "admin"),
    (RECORD, "b" * 40, "admin"),
    (RECORD, HEAD, "read"),
    (RECORD.replace("通过", "待修"), HEAD, "write"),
])
def test_a_new_revision_requires_fresh_evidence(body, head, permission):
    """Scenario: A new revision requires fresh evidence"""
    with pytest.raises(ValueError):
        review_record.verify(body, head, permission)


def test_a_failed_or_unavailable_stage_stops_the_gate():
    """Scenario: A failed or unavailable stage stops the gate"""
    def unavailable():
        raise FileNotFoundError("工具未安装")
    assert merge_gate.run_stages([("测试", unavailable)]) != 0


@pytest.mark.parametrize("level", ["high", "critical", "unknown"])
def test_security_findings_block_delivery(level):
    """Scenario: Security findings and incomplete scans block delivery"""
    with pytest.raises(RuntimeError):
        security_audit.report_findings([("sample", "1.0", "sample-advisory", level)])


@pytest.mark.parametrize("data", [b"", json.dumps({"error": "registry unavailable"}).encode()])
def test_an_incomplete_scan_never_looks_clean(monkeypatch, data):
    result = subprocess.CompletedProcess(["audit"], 1, stdout=data)
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: result)
    with pytest.raises(RuntimeError):
        security_audit.audit_json(["audit"], ".")
