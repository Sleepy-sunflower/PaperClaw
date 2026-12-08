"""在隔离 Compose 栈用真实 HTTP 验收本地文献问答。"""

from __future__ import annotations

import json
import os
import subprocess
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx

from tests.e2e_real_upload import (
    ENV_FILE,
    ROOT,
    TMP,
    make_pdf,
    wait_http_ok,
)
from tests.stub_qa_gateway import FIRST, KEY, MODEL, SECOND

PASSWORD = "qa-test-password"


@contextmanager
def isolated_stack() -> Iterator[tuple[httpx.Client, Path]]:
    """创建独立数据库、网关和 API，测试结束后清理容器数据卷。"""
    name = "paperclaw-qa-" + uuid.uuid4().hex[:8]
    scratch = TMP / name
    scratch.mkdir(parents=True)
    override = scratch / "gateway.json"
    gateway = "http://qa-gateway:8100"
    embedding = {
        "EMBEDDING_BASE_URL": gateway,
        "EMBEDDING_API_KEY": KEY,
        "EMBEDDING_MODEL": MODEL,
        "EMBEDDING_DIM": "2048",
    }
    override.write_text(
        json.dumps(
            {
                "services": {
                    "db": {
                        "healthcheck": {
                            "test": [
                                "CMD-SHELL",
                                "pg_isready -h 127.0.0.1 -U $$POSTGRES_USER -d $$POSTGRES_DB",
                            ]
                        }
                    },
                    "api": {
                        "environment": {
                            **embedding,
                            "LLM_BASE_URL": gateway,
                            "LLM_API_KEY": KEY,
                            "LLM_MODEL": MODEL,
                        }
                    },
                    "worker": {"environment": embedding},
                    "qa-gateway": {
                        "image": "python:3.12-slim",
                        "command": ["python", "/gateway.py", "/verification"],
                        "volumes": [
                            {
                                "type": "bind",
                                "source": str(ROOT / "tests/stub_qa_gateway.py"),
                                "target": "/gateway.py",
                                "read_only": True,
                            },
                            {
                                "type": "bind",
                                "source": str(scratch),
                                "target": "/verification",
                            },
                        ],
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    compose = [
        "docker",
        "compose",
        "-p",
        name,
        "--env-file",
        str(ENV_FILE),
        "-f",
        str(ROOT / "docker-compose.yml"),
        "-f",
        str(ROOT / "tests/gate-ports.yml"),
        "-f",
        str(override),
    ]
    env = {key: value for key, value in os.environ.items()
           if key != "DATABASE_URL" and not key.startswith(
               ("COMPOSE_", "POSTGRES_", "LLM_", "EMBEDDING_", "PAPERCLAW_TEST_")
           )}
    try:
        subprocess.run(
            [*compose, "up", "--build", "-d", "api", "worker", "qa-gateway"],
            cwd=ROOT,
            env=env,
            check=True,
        )
        address = subprocess.check_output([*compose, "port", "api", "8000"], cwd=ROOT, env=env, text=True).strip()
        if not address.startswith("127.0.0.1:"):
            raise RuntimeError("问答验收栈未绑定回环地址")
        base = "http://" + address
        assert wait_http_ok(base + "/health", attempts=35), "测试 API 未就绪"
        with httpx.Client(base_url=base, timeout=15) as client:
            yield client, scratch
    finally:
        subprocess.run([*compose, "down", "-v", "--rmi", "local"], cwd=ROOT, env=env, check=True)


def register(client: httpx.Client, username: str) -> dict[str, str]:
    account = {"username": username, "password": PASSWORD}
    client.post("/api/v1/users", json=account).raise_for_status()
    login = client.post("/api/v1/sessions", json=account).raise_for_status()
    return {"Authorization": "Bearer " + login.json()["data"]["token"]}


def upload_ready(
    client: httpx.Client, headers: dict[str, str], filename: str, evidence: str
) -> dict:
    upload = client.post(
        "/api/v1/papers",
        headers=headers,
        files={
            "file": (
                filename,
                make_pdf(["Background on page one", evidence]),
                "application/pdf",
            ),
        },
    ).raise_for_status()
    file_id = upload.json()["data"]["task_id"]
    for _ in range(75):
        result = client.get(
            "/api/v1/paper-tasks/" + file_id, headers=headers
        ).raise_for_status()
        status = result.json()["data"]["status"]
        if status == "已可检索":
            papers = client.get("/api/v1/papers", headers=headers).raise_for_status()
            paper = next(
                item for item in papers.json()["data"] if item["filename"] == filename
            )
            return {"file_id": file_id, **paper}
        assert status != "失败", f"处理失败：{filename}"
        time.sleep(0.25)
    raise AssertionError(f"处理超时：{filename}")


def events(response: httpx.Response) -> Iterator[tuple[str, dict]]:
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "private, no-store"
    event = ""
    for line in response.iter_lines():
        if line.startswith("event: "):
            event = line[7:]
        elif line.startswith("data: "):
            yield event, json.loads(line[6:])


def run_api_checks(client: httpx.Client, scratch: Path) -> None:
    owner = register(client, "qa-owner")
    other = register(client, "qa-other")
    first = upload_ready(
        client, owner, "measurement.pdf", "Measured gravity on page two"
    )
    second = upload_ready(
        client, owner, "comparison.pdf", "Compared gravity on page two"
    )
    foreign = upload_ready(client, other, "private.pdf", "Private gravity evidence")

    def ask(question, **fields):
        return client.post(
            "/api/v1/questions", json={"question": question, **fields}, headers=owner
        )

    rejected = ask("gravity", paper_id=foreign["id"])
    assert rejected.status_code == 404 and rejected.json()["data"] is None
    assert (
        client.post("/api/v1/questions", json={"question": "gravity"}).status_code
        == 401
    )
    assert not (scratch / "requests.jsonl").exists()
    notes = ["未登录与跨账号请求拒绝，未调用对话桩。"]

    all_events = list(events(ask("gravity")))
    assert all_events[0][0] == "sources"
    assert {source["paper_id"] for source in all_events[0][1]["data"]} == {
        first["id"],
        second["id"],
    }
    assert all(source["page"] == 2 for source in all_events[0][1]["data"])
    assert all_events[-1][1]["data"] == {"outcome": "answered", "keywords": ["gravity"]}
    notes.append("全库检索仅包含账号本人的两篇 PDF，出处均为第 2 页。")

    body = {"question": "gravity progressive", "paper_id": first["id"]}
    release = scratch / "gravity-progressive.release"
    with client.stream(
        "POST", "/api/v1/questions", headers=owner, json=body
    ) as response:
        reading = events(response)
        name, data = next(reading)
        assert name == "sources" and len(data["data"]) == 1
        source = data["data"][0]
        assert (source["file_id"], source["page"]) == (first["file_id"], 2)
        assert next(reading)[1]["data"] == {"text": FIRST}
        assert not release.exists()
        release.touch()
        assert next(reading)[1]["data"] == {"text": SECOND}
        assert next(reading)[1]["data"] == {"outcome": "answered", "keywords": ["gravity", "progressive"]}
        assert list(reading) == []
    notes.append("指定单篇后，首段在释放第二段的信号之前已通过 HTTP 到达。")

    log = scratch / "requests.jsonl"
    count = len(log.read_text(encoding="utf-8").splitlines())
    no_match = list(events(ask("irrelevant question")))
    assert len(no_match) == 1 and no_match[0][1]["data"] == {"outcome": "no_match", "keywords": ["irrelevant"]}
    embed_error = ask("embedding fault")
    assert (
        embed_error.status_code == 503 and embed_error.json()["code"] == "unavailable"
    )
    assert len(log.read_text(encoding="utf-8").splitlines()) == count
    assert [name for name, _ in events(ask("gravity gateway reject"))] == ["error"]
    assert [name for name, _ in events(ask("gravity interrupt"))] == [
        "sources",
        "delta",
        "error",
    ]
    notes.append("无命中、嵌入故障、对话拒绝、部分流中断分别返回预期结果。")

    with client.stream(
        "POST",
        "/api/v1/questions",
        headers=owner,
        json={"question": "gravity disconnect"},
    ) as response:
        reading = events(response)
        assert next(reading)[0] == "sources"
        assert next(reading)[0] == "delta"
    for _ in range(50):
        if (scratch / "disconnected").exists():
            break
        time.sleep(0.1)
    assert (scratch / "disconnected").is_file(), "客户端关闭后网关连接仍未关闭"
    notes.append("客户端断开后，网关观察到上游连接关闭。")

    contents = log.read_text(encoding="utf-8")
    assert "Private gravity" not in contents
    for note in notes:
        print("[PASS]", note, flush=True)
    (scratch / "api-results.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    with isolated_stack() as (client, scratch):
        run_api_checks(client, scratch)
