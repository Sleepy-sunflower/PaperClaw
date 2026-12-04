"""Run dependency and tracked-file scans. Never echo scanner input or raw findings."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from collections import Counter
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOCKING = {"high", "critical", "unknown"}


def audit_json(command, cwd):
    result = subprocess.run(command, cwd=cwd, capture_output=True)
    if result.returncode not in (0, 1):
        raise RuntimeError(f"审计未完成，退出码 {result.returncode}")
    try:
        data = json.loads(result.stdout)
    except (ValueError, UnicodeError) as error:
        raise RuntimeError("审计未返回有效 JSON，请检查依赖与网络") from error
    if not isinstance(data, dict) or "error" in data:
        raise RuntimeError("审计服务不可用或返回错误")
    return data, result.returncode


@cache
def python_severity(advisory_ids):
    for advisory in advisory_ids:
        if not re.fullmatch(r"GHSA-[a-z0-9-]+", advisory):
            continue
        url = f"https://api.github.com/advisories/{advisory}"
        with urllib.request.urlopen(url, timeout=20) as response:
            level = json.load(response)["severity"]
        if level in {"low", "medium", "moderate", "high", "critical"}:
            return level
    return "unknown"


def report_findings(findings):
    counts = Counter()
    for package, version, advisory, level in findings:
        counts[level] += 1
        print(f"{package} {version}  {advisory}  {level}")
    print(f"高危 {counts['high']}，严重 {counts['critical']}，等级待判定 {counts['unknown']}")
    if any(counts[level] for level in BLOCKING):
        raise RuntimeError("存在需要处理的依赖漏洞")


def python_dependencies(service):
    data, code = audit_json([sys.executable, "-m", "pip_audit", "--strict", "--format", "json",
                             "-r", f"{service}/requirements.txt"], ROOT)
    if not data.get("dependencies"):
        raise ValueError("未返回已解析的 Python 依赖")
    findings = []
    for package in data["dependencies"]:
        for issue in package["vulns"]:
            ids = (issue["id"], *issue.get("aliases", []))
            findings.append((package["name"], package["version"], issue["id"], python_severity(ids)))
    if code and not findings:
        raise ValueError("Python 依赖审计未完成")
    report_findings(findings)


def frontend_dependencies():
    frontend = ROOT / "frontend"
    npm = shutil.which("npm") or "npm"
    data, code = audit_json([npm, "audit", "--include=dev", "--json", "--package-lock-only"], frontend)
    if data.get("auditReportVersion") != 2 or not data["metadata"]["dependencies"]["total"]:
        raise ValueError("npm 未返回完整依赖审计")
    packages = json.loads((frontend / "package-lock.json").read_bytes())["packages"]
    findings = []
    for name, item in data["vulnerabilities"].items():
        versions = {packages[node]["version"] for node in item["nodes"] if node in packages}
        advisories = [str(v.get("url") or v["source"]) if isinstance(v, dict) else v
                      for v in item["via"]]
        level = item.get("severity")
        if level not in {"info", "low", "moderate", "high", "critical"}:
            level = "unknown"
        findings.append((name, ", ".join(sorted(versions)) or item["range"], ", ".join(advisories), level))
    if code and not findings:
        raise ValueError("前端依赖审计未完成")
    report_findings(findings)


def scan_secrets(root=ROOT):
    scanner = shutil.which("gitleaks")
    if not scanner:
        raise RuntimeError("找不到 gitleaks，请按 README 准备检查工具")
    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "tracked"
        snapshot.mkdir()
        subprocess.run(["git", "checkout-index", "-a", f"--prefix={snapshot.as_posix()}/"],
                       cwd=root, check=True)
        report = Path(directory) / "findings.json"
        def scan_snapshot():
            result = subprocess.run(
                [scanner, "dir", "--redact=100", "--no-banner", "--report-format", "json",
                 "--report-path", str(report), str(snapshot)], cwd=root, capture_output=True,
            )
            if result.returncode == 1 and report.exists():
                for finding in json.loads(report.read_bytes()):
                    print(f"{finding['File']}:{finding['StartLine']}  {finding['RuleID']}")
                raise RuntimeError("密钥扫描有发现，请核对以上位置")
            if result.returncode:
                raise RuntimeError(f"密钥扫描未完成，退出码 {result.returncode}")
        scan_snapshot()
        # The index may differ from tracked working files during local development.
        dirty = subprocess.check_output(["git", "diff", "--name-only", "-z"], cwd=root)
        if dirty:
            for raw in dirty.split(b"\0"):
                if not raw:
                    continue
                relative = raw.decode("utf-8")
                source, target = root / relative, snapshot / relative
                if source.is_file() and not source.is_symlink() and not target.is_symlink():
                    shutil.copyfile(source, target)
                elif target.is_file() or target.is_symlink():
                    target.unlink()
            scan_snapshot()
