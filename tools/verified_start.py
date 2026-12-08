"""Verify an isolated checkout, then start and probe its persistent Compose project."""
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlsplit

if __package__:
    from .startup_tools import prepare
else:
    from startup_tools import prepare

ROOT = Path(__file__).resolve().parents[1]
DB_KEYS = ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB", "DATABASE_URL")


def clean_env():
    private = ("LLM_", "EMBEDDING_", "POSTGRES_", "PAPERCLAW_TEST_")
    return {k: v for k, v in os.environ.items()
            if k not in {"DATABASE_URL", "PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"}
            and not k.startswith(private)}


@contextmanager
def installation_lock(cache):
    with (cache / "install.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("同一克隆已有验收进程，请等它结束后重试") from exc
        yield


def output(command, env, *, timeout=30):
    # Compose config / inspect may contain secrets. Never forward their content on failure.
    result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{Path(command[0]).name} 操作失败（退出码 {result.returncode}）")
    return result.stdout.decode("utf-8").strip()


def compose(envfile):
    return ["docker", "compose", "--env-file", str(envfile), "-f", "docker-compose.yml"]


def configuration(path, env):
    return json.loads(output([*compose(path), "config", "--format", "json"], env))


def write_first_env(root, volume_exists):
    path = root / ".env"
    if path.exists():
        return
    if volume_exists:
        raise RuntimeError("发现已有数据库卷，请恢复原 .env 后重试")
    password = secrets.token_urlsafe(32)
    values = dict(POSTGRES_USER="paperclaw", POSTGRES_PASSWORD=password, POSTGRES_DB="paperclaw",
                  DATABASE_URL=f"postgresql://paperclaw:{password}@db:5432/paperclaw")
    lines = (root / ".env.example").read_text(encoding="utf-8").splitlines()
    with tempfile.NamedTemporaryFile(dir=root, prefix=".env.", delete=False, mode="w",
                                     encoding="utf-8", newline="\n") as f:
        tmp = Path(f.name)
        try:
            for line in lines:
                name, sep, _ = line.partition("=")
                f.write((name + "=" + values[name] if sep and name in values else line) + "\n")
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        if os.name == "nt":
            # On Windows rename is atomic and fails if the destination exists.
            tmp.rename(path)
        else:
            os.link(tmp, path)
    except FileExistsError:
        pass
    finally:
        tmp.unlink(missing_ok=True)


def local_settings(env):
    path = ROOT / ".env"
    cfg = configuration(path if path.exists() else ROOT / ".env.example", env)
    project = cfg["name"]
    ids = output(["docker", "ps", "-aq", "--filter", f"label=com.docker.compose.project={project}"], env).split()
    for cid in ids:
        directory = output(["docker", "inspect", "-f",
                            '{{index .Config.Labels "com.docker.compose.project.working_dir"}}', cid], env)
        if Path(directory).resolve() != ROOT:
            raise RuntimeError(f"Compose 项目 {project} 已属于另一克隆，请选择单独的项目名")
    volume = cfg["volumes"]["pgdata"]["name"]
    volumes = output(["docker", "volume", "ls", "--format", "{{.Name}}"], env).splitlines()
    write_first_env(ROOT, volume in volumes)
    cfg = configuration(path, env)
    db = cfg["services"]["db"]["environment"]
    api = cfg["services"]["api"]["environment"]
    missing = [k for k in DB_KEYS if not (api if k == "DATABASE_URL" else db).get(k)]
    if missing:
        raise RuntimeError(".env 缺少数据库字段：" + ", ".join(missing))
    try:
        uri = urlsplit(api["DATABASE_URL"])
        valid = (uri.scheme in {"postgres", "postgresql"} and uri.hostname == "db"
                 and uri.port in (None, 5432) and unquote(uri.username or "") == db["POSTGRES_USER"]
                 and unquote(uri.password or "") == db["POSTGRES_PASSWORD"]
                 and unquote(uri.path[1:]) == db["POSTGRES_DB"])
    except ValueError:
        valid = False
    if not valid:
        raise RuntimeError("请核对 DATABASE_URL 与 POSTGRES_USER、POSTGRES_PASSWORD、POSTGRES_DB")
    for prefix in ("EMBEDDING", "LLM"):
        keys = [f"{prefix}_{part}" for part in ("BASE_URL", "API_KEY", "MODEL")]
        ready = all((api.get(k) or "").strip() for k in keys)
        if prefix == "EMBEDDING":
            ready = ready and api.get("EMBEDDING_DIM") == "2048"
        print(f"{prefix} 配置{'齐全（尚未实测真实服务）' if ready else '待补齐'}", flush=True)
    return int(cfg["services"]["api"]["ports"][0]["published"])


def run_gates(python, env):
    test_env = {k: v for k, v in env.items() if not k.startswith(("COMPOSE_", "PAPERCLAW_HTTP_", "PAPERCLAW_COMPANION_"))}
    for stage, args in [
        ("[3/6] 常规门禁", ["tools.merge_gate", "check"]),
        ("[4/6] 安全门禁", ["tools.merge_gate", "check-security"]),
        ("[5/6] 隔离问答验收", ["tests.e2e_questions"]),
    ]:
        print(stage, flush=True)
        result = subprocess.run([python, "-m", *args], cwd=ROOT, env=test_env)
        if result.returncode:
            raise RuntimeError(f"{stage} 失败（退出码 {result.returncode}），修复后重新运行入口")
        print(f"{stage} 通过", flush=True)


def http_ready(url):
    try:
        with urllib.request.urlopen(url + "/", timeout=3) as page:
            if page.status != 200 or page.headers.get_content_type() != "text/html":
                return False, "首页"
    except OSError:
        return False, "首页"
    try:
        with urllib.request.urlopen(url + "/health", timeout=3) as health:
            body = json.load(health)
            ready = health.status == 200 and body.get("status") == "ok" and body.get("checks", {}).get("database") == "up"
            return ready, "数据库健康检查"
    except (OSError, ValueError):
        return False, "数据库健康检查 /health"


def probe(project, env, url, timeout=90):
    deadline = time.monotonic() + timeout
    reason = "迁移或后台进程"
    while time.monotonic() < deadline:
        states = {}
        for row in output([*project, "ps", "-a", "--format", "json"], env).splitlines():
            for item in (json.loads(row) if row.startswith("[") else [json.loads(row)]):
                states[item["Service"]] = item
        migration = states.get("migrate", {})
        worker = states.get("worker", {})
        if migration.get("State") == "exited" and migration.get("ExitCode") != 0:
            raise RuntimeError("migrate 迁移失败")
        if worker.get("State") in ("dead", "exited"):
            raise RuntimeError("worker 后台入库进程已退出")
        if migration.get("State") == "exited" and worker.get("State") == "running":
            ready, reason = http_ready(url)
            if ready:
                return
        time.sleep(1)
    raise RuntimeError(f"{reason} 等待超时")


def main(cache):
    env = clean_env()
    with installation_lock(cache):
        port = local_settings(env)
        python, env = prepare(ROOT, cache, env)
        run_gates(python, env)
        project = compose(ROOT / ".env")
        print("[6/6] 启动并核对日常部署", flush=True)
        result = subprocess.run([*project, "up", "--build", "-d"], cwd=ROOT, env=env)
        if result.returncode:
            raise RuntimeError("Compose 构建或启动失败，查看 docker compose ps -a 和对应服务日志")
        url = f"http://localhost:{port}"
        probe(project, env, url)
        print(f"验收通过，服务已就绪：{url}/  健康检查：{url}/health", flush=True)


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]).resolve())
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"验收或启动失败：{exc}。部署诊断可用 docker compose ps -a 和 docker compose logs migrate worker api。", file=sys.stderr)
        sys.exit(1)
