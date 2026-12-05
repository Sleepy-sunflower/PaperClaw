"""Measure complete shared modules, including files with no recorded execution."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from coverage import Coverage

from tests.gate_database import temporary_database
from tools.measurement_output import save_result

ROOT = Path(__file__).resolve().parents[1]
MODULES = (
    "backend/app/config.py",
    "backend/app/api/auth.py",
    "backend/app/api/responses.py",
    "backend/app/services/passwords.py",
)


def summarize(data_file):
    coverage = Coverage(data_file=str(data_file))
    coverage.load()
    if not coverage.get_data().measured_files():
        raise ValueError("本轮没有覆盖率数据")
    modules = {}
    for name in MODULES:
        path = ROOT / name
        if not path.is_file():
            raise ValueError(f"覆盖率模块缺失 {name}")
        _, statements, _, missing, _ = coverage.analysis2(str(path))
        if not statements:
            raise ValueError(f"覆盖率分母为空 {name}")
        modules[name] = {"covered": len(statements) - len(missing),
                         "total": len(statements), "missing": missing}
    return modules


def collect():
    output = ROOT / "test-reports/coverage.json"
    with TemporaryDirectory() as directory, temporary_database() as database:
        data = Path(directory) / "measurements"
        env = {**os.environ, "COVERAGE_FILE": str(data), "PAPERCLAW_TEST_DATABASE_URL": database}
        subprocess.run([sys.executable, "-m", "coverage", "run", "-m", "pytest", "-q"],
                       env=env, cwd=ROOT, check=True)
        result = summarize(data)
    save_result(output, result)
    for name, metrics in result.items():
        print(f"{name} {metrics['covered']}/{metrics['total']} 漏测 {metrics['missing']}")
    return result
