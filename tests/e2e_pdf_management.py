"""在独立 Compose 栈验证 PDF 文件管理。

在仓库根目录运行 python -m tests.e2e_pdf_management。
脚本使用 tests/e2e-compose.env 与 tests/e2e-ports.yml 启动独立栈及受控桩，
完成后自动拆栈并停止桩，不读取或修改本机 .env。
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx

from tests.paper_helpers import make_pdf
from tests.e2e_real_upload import STUB, STUB_PORT, compose, wait_http_ok, wait_tcp_open

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "tmp"
PDF_PATH = TMP / "management-sample.pdf"
BLOCK_FILE = TMP / "stub-block"
STUB_LOG = TMP / "stub_embeddings.log"
REPORT = TMP / "pdf-management-e2e.txt"
BASE = os.environ.get("PAPERCLAW_E2E_BASE_URL", "http://127.0.0.1:18000")


def check(condition: bool, message: str) -> None:
    """让失败位置直接出现在验证输出中。"""
    if not condition:
        raise AssertionError(message)
    print(f"[PASS] {message}", flush=True)


def wait_until(predicate, message: str, seconds: int = 60) -> None:  # type: ignore[no-untyped-def]
    """等待异步处理进程完成一个可观察的状态。"""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.2)
    raise AssertionError(f"等待超时：{message}")


def run_flow() -> None:
    """通过真实 HTTP 验证原件读取、用户隔离、删除和并发处理。"""
    TMP.mkdir(exist_ok=True)
    PDF_PATH.write_bytes(make_pdf("management original text " * 20))
    first_pdf = PDF_PATH.read_bytes()
    second_pdf = make_pdf("processing deletion text " * 20)
    if BLOCK_FILE.exists():
        BLOCK_FILE.unlink()
    report_lines: list[str] = []
    try:
        with httpx.Client(base_url=BASE, timeout=15) as client:
            wait_until(lambda: client.get("/health").status_code == 200, "独立栈就绪")
            suffix = uuid.uuid4().hex[:8]
            name_a = f"file-a-{suffix}"
            name_b = f"file-b-{suffix}"
            for name in (name_a, name_b):
                response = client.post(
                    "/api/v1/users", json={"username": name, "password": "password1"}
                )
                check(response.status_code in (200, 201), f"注册 {name}")
            token_a = client.post(
                "/api/v1/sessions", json={"username": name_a, "password": "password1"}
            ).json()["data"]["token"]
            token_b = client.post(
                "/api/v1/sessions", json={"username": name_b, "password": "password1"}
            ).json()["data"]["token"]
            headers_a = {"Authorization": f"Bearer {token_a}"}
            headers_b = {"Authorization": f"Bearer {token_b}"}

            upload = client.post(
                "/api/v1/papers",
                headers=headers_a,
                files={"file": ("management-sample.pdf", first_pdf, "application/pdf")},
            )
            check(upload.status_code == 202, "上传立即返回任务")
            first_id = upload.json()["data"]["task_id"]
            wait_until(
                lambda: client.get(
                    f"/api/v1/paper-tasks/{first_id}", headers=headers_a
                ).json()["data"]["status"]
                == "已可检索",
                "首份 PDF 入库",
            )
            rows = client.get("/api/v1/paper-files", headers=headers_a).json()["data"]
            listed = next(row for row in rows if row["id"] == first_id)
            check(
                listed["size_bytes"] == len(first_pdf) and listed["page_count"] == 1,
                "列表包含原文件大小与页数",
            )
            content = client.get(
                f"/api/v1/paper-files/{first_id}/content", headers=headers_a
            )
            check(
                content.status_code == 200 and content.content == first_pdf,
                "预览和下载接口返回原始 PDF 字节",
            )
            check(
                client.get("/api/v1/paper-files", headers=headers_b).json()["data"]
                == [],
                "另一用户看不到文件列表",
            )
            check(
                client.get(
                    f"/api/v1/paper-files/{first_id}/content", headers=headers_b
                ).status_code
                == 404,
                "另一用户读不到原文件",
            )
            paper_id = client.get("/api/v1/papers", headers=headers_a).json()["data"][
                0
            ]["id"]
            deletion = client.delete(
                f"/api/v1/paper-files/{first_id}", headers=headers_a
            )
            check(deletion.status_code == 200, "已入库文件删除成功")
            check(
                client.get(
                    f"/api/v1/paper-files/{first_id}/content", headers=headers_a
                ).status_code
                == 404
                and client.get(
                    f"/api/v1/paper-tasks/{first_id}", headers=headers_a
                ).status_code
                == 404
                and client.get(
                    f"/api/v1/papers/{paper_id}", headers=headers_a
                ).status_code
                == 404,
                "删除后原件、任务和文献均不可读取",
            )
            repeated = client.post(
                "/api/v1/papers",
                headers=headers_a,
                files={"file": ("management-sample.pdf", first_pdf, "application/pdf")},
            )
            repeated_id = repeated.json()["data"]["task_id"]
            check(
                repeated.status_code == 202 and repeated_id != first_id,
                "同一 PDF 重新上传生成新任务",
            )
            wait_until(
                lambda: client.get(
                    f"/api/v1/paper-tasks/{repeated_id}", headers=headers_a
                ).json()["data"]["status"]
                == "已可检索",
                "重新上传入库",
            )

            before_log = (
                STUB_LOG.read_text(encoding="utf-8").count("\n")
                if STUB_LOG.exists()
                else 0
            )
            BLOCK_FILE.write_text("block", encoding="utf-8")
            pending = client.post(
                "/api/v1/papers",
                headers=headers_a,
                files={"file": ("processing.pdf", second_pdf, "application/pdf")},
            )
            processing_id = pending.json()["data"]["task_id"]
            wait_until(
                lambda: STUB_LOG.exists()
                and STUB_LOG.read_text(encoding="utf-8").count("\n") > before_log
                and client.get(
                    f"/api/v1/paper-tasks/{processing_id}", headers=headers_a
                ).json()["data"]["status"]
                == "处理中",
                "处理进程进入受控嵌入调用",
            )
            check(
                client.delete(
                    f"/api/v1/paper-files/{processing_id}", headers=headers_a
                ).status_code
                == 200,
                "处理中删除成功",
            )
            BLOCK_FILE.unlink()
            time.sleep(2)
            check(
                client.get(
                    f"/api/v1/paper-tasks/{processing_id}", headers=headers_a
                ).status_code
                == 404
                and all(
                    row["id"] != processing_id
                    for row in client.get(
                        "/api/v1/paper-files", headers=headers_a
                    ).json()["data"]
                )
                and all(
                    row["filename"] != "processing.pdf"
                    for row in client.get("/api/v1/papers", headers=headers_a).json()[
                        "data"
                    ]
                ),
                "处理进程没有重新写入已删除文件",
            )
            report_lines.append("PDF 文件管理真实栈验证通过。")
    finally:
        if BLOCK_FILE.exists():
            BLOCK_FILE.unlink()
        REPORT.write_text("\n".join(report_lines) + "\n", encoding="utf-8")


def main() -> None:
    """管理独立测试栈和受控桩的完整生命周期。"""
    TMP.mkdir(exist_ok=True)
    REPORT.write_text("PDF 文件管理验证尚未通过。\n", encoding="utf-8")
    BLOCK_FILE.unlink(missing_ok=True)
    STUB_LOG.unlink(missing_ok=True)
    environment = os.environ.copy()
    environment["PAPERCLAW_STUB_BLOCK_FILE"] = str(BLOCK_FILE)
    compose("down", "-v")
    stub = subprocess.Popen(
        [sys.executable, str(STUB), str(STUB_PORT)], env=environment
    )
    try:
        if not wait_tcp_open(STUB_PORT, attempts=10):
            raise RuntimeError("桩嵌入端点没有就绪")
        up = compose("up", "--build", "-d")
        if up.returncode != 0:
            raise RuntimeError(f"独立栈启动失败：{up.stdout}\n{up.stderr}")
        if not wait_http_ok(f"{BASE}/health", attempts=60, delay=2):
            raise RuntimeError("独立栈健康检查没有通过")
        run_flow()
    finally:
        BLOCK_FILE.unlink(missing_ok=True)
        compose("down", "-v")
        stub.terminate()
        try:
            stub.wait(timeout=5)
        except subprocess.TimeoutExpired:
            stub.kill()
            stub.wait(timeout=5)


if __name__ == "__main__":
    main()
