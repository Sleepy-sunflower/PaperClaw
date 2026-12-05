"""PostgreSQL with pgvector, private to one test run."""

import subprocess
import time
from contextlib import contextmanager
from uuid import uuid4

import psycopg


@contextmanager
def temporary_database():
    name = f"paperclaw-check-{uuid4().hex}"
    subprocess.run(
        ["docker", "create", "--name", name, "-p", "127.0.0.1::5432",
         "-e", "POSTGRES_USER=paperclaw", "-e", "POSTGRES_PASSWORD=pytest-only-password",
         "-e", "POSTGRES_DB=paperclaw_test", "pgvector/pgvector:pg16"],
        check=True,
    )
    try:
        subprocess.run(["docker", "start", name], check=True)
        address = subprocess.check_output(["docker", "port", name, "5432/tcp"], text=True).strip()
        url = f"postgresql://paperclaw:pytest-only-password@{address}/paperclaw_test"
        for _ in range(60):
            try:
                with psycopg.connect(url, connect_timeout=2) as connection:
                    connection.execute("SELECT 1")
                break
            except psycopg.OperationalError:
                time.sleep(1)
        else:
            raise RuntimeError("专属测试数据库未就绪")
        yield url
    finally:
        subprocess.run(["docker", "rm", "-f", "-v", name], check=True)
