from tools import merge_gate, security_audit


def test_clean_checkout_passes_all_stages(monkeypatch):
    """Scenario: Clean checkout passes all stages"""
    calls = []
    monkeypatch.setattr(merge_gate, "coverage_gate", lambda: calls.append("pytest+coverage"))
    monkeypatch.setattr(merge_gate, "bench", lambda flag: calls.append(("bench", flag)))
    monkeypatch.setattr(merge_gate, "run", lambda *args, **kwargs: calls.append(args[0]))
    assert merge_gate.main("check") == 0
    assert calls == ["pytest+coverage", ("bench", "--gate"), "npm", "node", "openspec"]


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
