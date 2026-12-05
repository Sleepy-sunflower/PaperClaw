"""Scenario: Start from a clean checkout"""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from uuid import uuid4


def test_readme_startup_health_reports_database_up() -> None:
    """Scenario: The development stack stays isolated. Startup must reach the new stack."""
    root = Path(__file__).resolve().parents[2]
    project = f"paperclaw-startup-{uuid4().hex}"
    command = ["docker", "compose", "-p", project, "--env-file", "tests/e2e-compose.env",
               "-f", "docker-compose.yml", "-f", "tests/gate-ports.yml"]
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("COMPOSE_", "POSTGRES_", "LLM_", "EMBEDDING_"))
           and key != "DATABASE_URL"}
    try:
        subprocess.run([*command, "up", "--build", "-d"], cwd=root, env=env, check=True)
        address = subprocess.check_output([*command, "port", "api", "8000"],
                                          cwd=root, env=env, text=True).strip()
        assert address.startswith("127.0.0.1:") and address != "127.0.0.1:8000"
        assert_database_health(f"http://{address}/health")
    finally:
        subprocess.run([*command, "down", "--volumes", "--rmi", "local"],
                       cwd=root, env=env, check=True)


def assert_database_health(url: str) -> None:
    body: dict[str, object] = {}
    status = 0
    last_error = ""
    for _ in range(60):
        try:
            with urllib.request.urlopen(url, timeout=3) as response:
                status = response.status
                body = json.loads(response.read().decode())
            if status == 200 and body.get("checks", {}).get("database") == "up":
                break
        except (urllib.error.URLError, OSError, TimeoutError) as error:
            last_error = str(error)
        time.sleep(2)
    assert status == 200, last_error
    assert body["status"] == "ok"
    assert body["checks"]["database"] == "up"
