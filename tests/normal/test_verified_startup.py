"""Scenarios for the single-command entry, with isolated files and failing dependencies."""
import hashlib
import json
import subprocess
import zipfile
from types import SimpleNamespace

import pytest

from tools import startup_tools, verified_start as start


def test_first_configuration_and_existing_volume(tmp_path):
    (tmp_path / ".env.example").write_bytes((start.ROOT / ".env.example").read_bytes())
    with pytest.raises(RuntimeError, match="恢复原 .env"):
        start.write_first_env(tmp_path, True)
    path = tmp_path / ".env"
    assert not path.exists()
    start.write_first_env(tmp_path, False)
    original = path.read_bytes()
    config = dict(line.split("=", 1) for line in original.decode().splitlines())
    assert len(config["POSTGRES_PASSWORD"]) >= 32
    assert config["DATABASE_URL"] == f"postgresql://paperclaw:{config['POSTGRES_PASSWORD']}@db:5432/paperclaw"
    assert not any(v for k, v in config.items() if k.startswith(("LLM_", "EMBEDDING_")))
    start.write_first_env(tmp_path, True)
    assert path.read_bytes() == original


def test_checked_cache_recovers_after_failed_download(tmp_path):
    archive = tmp_path / "dist.zip"
    cache = tmp_path / "cache"
    cache.mkdir()
    with zipfile.ZipFile(archive, "w") as f:
        f.writestr("bin/tool", "valid payload")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    args = cache, "demo", archive.as_uri(), digest, "bin/tool"
    original = archive.read_bytes()
    archive.write_bytes(b"truncated")
    with pytest.raises(RuntimeError, match="校验失败"):
        startup_tools.install_archive(*args)
    assert list(cache.iterdir()) == []
    archive.write_bytes(original)
    installed = startup_tools.install_archive(*args)
    archive.unlink()
    assert startup_tools.install_archive(*args) == installed
    assert (installed / "bin/tool").read_text() == "valid payload"


def test_dependency_change_and_retry(monkeypatch, tmp_path):
    manifest, marker, tool = [tmp_path / name for name in ("manifest", "stamp", "tool")]
    manifest.write_text("first")
    calls = []
    def install(command, **kwargs):
        calls.append(command)
        tool.touch()
    monkeypatch.setattr(subprocess, "run", install)
    args = marker, [manifest], [tool], ["install"], tmp_path, {}
    startup_tools.ensure_dependencies(*args)
    startup_tools.ensure_dependencies(*args)
    assert len(calls) == 1
    manifest.write_text("changed")
    startup_tools.ensure_dependencies(*args)
    assert len(calls) == 2
    tool.unlink()
    startup_tools.ensure_dependencies(*args)
    assert len(calls) == 3


@pytest.mark.parametrize("failed", [0, 1, 2])
def test_acceptance_stops_before_deployment(monkeypatch, tmp_path, failed):
    monkeypatch.setenv("LLM_API_KEY", "synthetic-private")
    monkeypatch.setenv("DATABASE_URL", "synthetic-db")
    monkeypatch.setenv("PAPERCLAW_TEST_DATABASE_URL", "synthetic-test-db")
    monkeypatch.setenv("COMPOSE_PROJECT_NAME", "daily")
    monkeypatch.setattr(start, "local_settings", lambda env: 8000)
    monkeypatch.setattr(start, "prepare", lambda root, cache, env: ("python", env))
    seen = []
    def run(command, cwd, env):
        assert all(k not in env for k in ("COMPOSE_PROJECT_NAME", "DATABASE_URL", "LLM_API_KEY", "PAPERCLAW_TEST_DATABASE_URL"))
        seen.append(command[-1])
        return SimpleNamespace(returncode=17 if len(seen) == failed + 1 else 0)
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(RuntimeError, match="退出码 17"):
        start.main(tmp_path)
    assert seen == ["check", "check-security", "tests.e2e_questions"][:failed + 1]


@pytest.mark.parametrize("migration,worker,health,error", [
    (0, "running", True, None), (1, "running", True, "migrate"),
    (0, "exited", True, "worker"), (0, "running", False, "数据库"),
])
def test_deployment_readiness(monkeypatch, migration, worker, health, error):
    rows = [{"Service": "migrate", "State": "exited", "ExitCode": migration},
            {"Service": "worker", "State": worker}]
    monkeypatch.setattr(start, "output", lambda *args: "\n".join(json.dumps(row) for row in rows))
    monkeypatch.setattr(start, "http_ready", lambda url: (health, "数据库健康检查"))
    ticks = iter([0, 0, 2])
    monkeypatch.setattr(start.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(start.time, "sleep", lambda seconds: None)
    if error:
        with pytest.raises(RuntimeError, match=error):
            start.probe([], {}, "http://localhost", timeout=1)
    else:
        start.probe([], {}, "http://localhost", timeout=1)
