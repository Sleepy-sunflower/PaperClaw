"""隔离 Compose 栈内的嵌入与流式问答桩。"""

from __future__ import annotations

import json
import select
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

KEY = "qa-stub-key"
MODEL = "qa-stub-model"
FIRST = "证据见 [1]。"
SECOND = "这些片段仍有局限。"
_lock = threading.Lock()
_attempts: dict[str, int] = {}


class Handler(BaseHTTPRequestHandler):
    scratch: Path

    def do_POST(self) -> None:
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if (
            self.headers.get("Authorization") != f"Bearer {KEY}"
            or payload["model"] != MODEL
        ):
            self.send_error(401)
            return
        if self.path == "/embeddings":
            text = payload["input"].lower()
            if "embedding fault" in text:
                self.send_error(502)
                return
            values = [0.0] * 2048
            axis = 2 if "irrelevant question" in text else 0 if "gravity" in text else 1
            values[axis] = 1.0
            data = json.dumps({"data": [{"embedding": values}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/chat/completions":
            self.chat(payload)
        else:
            self.send_error(404)

    def chat(self, payload: dict) -> None:
        prompt = json.loads(payload["messages"][1]["content"])
        question = prompt["question"]
        with _lock:
            attempt = _attempts.get(question, 0) + 1
            _attempts[question] = attempt
            with (self.scratch / "requests.jsonl").open("a", encoding="utf-8") as log:
                record = {**prompt, "system": payload["messages"][0]["content"]}
                log.write(json.dumps(record, ensure_ascii=False) + "\n")
        if "gateway reject" in question:
            self.send_error(502)
            return
        if payload.get("stream") is not True or payload.get("max_tokens") != 512:
            self.send_error(400)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        if question == "gravity browser progressive":
            (self.scratch / "browser-sources.ready").touch()
            until = time.monotonic() + 15
            while not (self.scratch / "browser-first-delta.release").exists():
                if time.monotonic() >= until:
                    return
                time.sleep(0.05)
        self.delta(FIRST)
        if question == "gravity second turn":
            self.delta(
                "\n\n## 实验方法\n\n**校准** [1]\n\n"
                "```text\n  " + "measurement " * 30 + "\n```\n\n"
                "![仪器示意](/markdown-preview-image.png)\n\n"
            )
        if "interrupt" in question and attempt == 1:
            return
        if question in (
            "gravity progressive",
            "gravity browser progressive",
            "gravity disconnect",
        ):
            marker = self.scratch / (question.replace(" ", "-") + ".release")
            until = time.monotonic() + 25
            while not marker.exists() and time.monotonic() < until:
                readable, _, _ = select.select([self.connection], [], [], 0.1)
                if readable and not self.connection.recv(1, socket.MSG_PEEK):
                    (self.scratch / "disconnected").touch()
                    return
        self.delta(SECOND)
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()

    def delta(self, text: str) -> None:
        payload = {"model": MODEL, "choices": [{"delta": {"content": text}}]}
        self.wfile.write(
            ("data: " + json.dumps(payload, ensure_ascii=False) + "\n\n").encode()
        )
        self.wfile.flush()

    def log_message(self, *args: object) -> None:
        """桩的请求记录仅存隔离流程使用的合成输入。"""


if __name__ == "__main__":
    Handler.scratch = Path(sys.argv[1])
    ThreadingHTTPServer(("0.0.0.0", 8100), Handler).serve_forever()
