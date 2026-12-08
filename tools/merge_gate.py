"""Entry points shared by GNU Make and GitHub Actions."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

from tools import security_audit

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
AUTH_TESTS = [
    "tests/failure/test_paper_ingest_failures.py::test_missing_token_is_rejected",
    "tests/failure/test_paper_ingest_failures.py::test_another_user_cannot_read_the_paper",
    "tests/failure/test_paper_file_api_failures.py",
    "tests/failure/test_search_failures.py::test_missing_or_invalid_token_cannot_search",
    "tests/normal/test_search.py::test_another_users_identical_text_stays_private",
    "tests/failure/test_question_failures.py",
    "tests/normal/test_questions.py::test_whole_library_retrieves_only_the_current_users_ready_passages",
    "tests/normal/test_questions.py::test_identical_uploads_keep_each_readers_search_and_question_sources_private",
    "tests/normal/test_index_html.py",
]


def run(*args, cwd=ROOT, env=None):
    executable = shutil.which(str(args[0]))
    if not executable:
        raise RuntimeError(f"缺少工具 {args[0]}")
    subprocess.run([executable, *args[1:]], cwd=cwd, env=env, check=True)


def pytest_gate(*selectors):
    from tests.gate_database import temporary_database

    with temporary_database() as database:
        environment = {**os.environ, "PAPERCLAW_TEST_DATABASE_URL": database}
        run(sys.executable, "-m", "pytest", "-q", *selectors, env=environment)


def run_stages(stages):
    failed = []
    for name, check in stages:
        print(f"\n>>> {name}", flush=True)
        try:
            check()
        except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError, ImportError) as error:
            print(f"失败 {name} — {error}", file=sys.stderr, flush=True)
            failed.append(name)
        else:
            print(f"通过 {name}", flush=True)
    if failed:
        print("未通过：" + "、".join(failed), file=sys.stderr)
    return int(bool(failed))


def bench(*options):
    run(sys.executable, "-m", "tools.benchmark", *options,
        env={**os.environ, "PYTHONPATH": str(ROOT / "backend")})


def coverage_gate():
    from tools.quality_limits import verify
    from tools.shared_coverage import collect
    verify("coverage", collect())


def main(target):
    if target == "bench":
        return run_stages([("检索执行计划与 HTTP 压测", bench)])
    if target == "coverage":
        from tools.shared_coverage import collect
        return run_stages([("pytest 与公共函数覆盖率", collect)])
    if target == "check":
        return run_stages([
            ("pytest 与公共函数覆盖率", coverage_gate),
            ("检索查询计划与性能", lambda: bench("--gate")),
            ("Vitest", lambda: run("npm", "test", cwd=FRONTEND)),
            ("TypeScript", lambda: run("node", "node_modules/typescript/bin/tsc", "--noEmit", cwd=FRONTEND)),
            ("OpenSpec", lambda: run("openspec", "validate", "--all", "--strict")),
        ])
    if target == "check-security":
        return run_stages([
            ("后端依赖", lambda: security_audit.python_dependencies("backend")),
            ("伴随进程依赖", lambda: security_audit.python_dependencies("companion")),
            ("前端依赖", security_audit.frontend_dependencies),
            ("密钥扫描", security_audit.scan_secrets),
            ("权限与配置保密", lambda: pytest_gate(*AUTH_TESTS)),
        ])
    raise ValueError(f"未知检查 {target}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
