"""控制问答测试的网关事件和请求记录。"""

import json

import httpx

from tests.retrieval_helpers import authorization

_HTTP_CLIENT = httpx.AsyncClient


class StubBody(httpx.AsyncByteStream):
    """可观察关闭的模拟 HTTP 响应体。"""

    def __init__(self, gateway):
        self.gateway = gateway

    async def __aiter__(self):
        for text in self.gateway.texts:
            event = {
                "model": "chat-private-model",
                "choices": [{"delta": {"content": text}}],
            }
            packet = (
                "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"
            ).encode()
            # 让解码器跨越任意字节边界。
            cutoff = packet.index(text.encode()) + 1
            yield packet[:cutoff]
            yield packet[cutoff:]
        if self.gateway.timeout:
            raise httpx.ReadTimeout("private upstream diagnostics")
        if self.gateway.done:
            yield b"data: [DONE]\n\n"

    async def aclose(self):
        self.gateway.closed += 1


class ChatGateway:
    """记录实际发送给网关的 JSON，并按场景产生流。"""

    def __init__(self):
        self.requests = []
        self.texts = ["主张 [1]。", "局限。"]
        self.status = 200
        self.timeout = False
        self.done = True
        self.closed = 0

    def client(self, **kwargs):
        return _HTTP_CLIENT(transport=httpx.MockTransport(self._respond), **kwargs)

    def _respond(self, request):
        assert request.url.path == "/chat/completions"
        assert request.headers["Authorization"] == "Bearer chat-private-key"
        self.requests.append(json.loads(request.content))
        return httpx.Response(self.status, stream=StubBody(self))


def ask(client, token, question, **fields):
    return client.post(
        "/api/v1/questions",
        headers=authorization(token),
        json={"question": question, **fields},
    )


def answer_events(response):
    """解包测试客户端捕获的 SSE，核对事件的公共响应约定。"""
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "private, no-store"
    events = []
    for frame in response.text.strip().split("\n\n"):
        name, data = frame.splitlines()
        body = json.loads(data.removeprefix("data: "))
        assert set(body) == {"code", "message", "data", "request_id"}
        assert body["request_id"] == response.headers["x-request-id"]
        events.append((name.removeprefix("event: "), body))
    return events
