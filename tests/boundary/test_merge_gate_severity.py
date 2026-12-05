"""记录等级与阻断等级的边界。"""

import pytest

from tools.security_audit import report_findings


@pytest.mark.parametrize("level,blocked", [
    ("moderate", False), ("high", True), ("critical", True), ("unknown", True)
])
def test_security_findings_block_delivery(level, blocked):
    """Scenario: Security findings and incomplete scans block delivery"""
    result = [("sample", "1.0", "sample-advisory", level)]
    if blocked:
        with pytest.raises(RuntimeError):
            report_findings(result)
    else:
        report_findings(result)
