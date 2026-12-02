"""用独立 Compose 栈、Edge 和合成 PDF 验收阅读助手工作区。"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import httpx
import websocket

from tests.e2e_questions import BASE, isolated_stack, register, upload_ready
from tests.stub_qa_gateway import FIRST, SECOND


def edge_executable() -> str:
    configured = os.environ.get("PAPERCLAW_E2E_EDGE")
    if configured:
        return configured
    for executable in ("msedge", "microsoft-edge"):
        found = shutil.which(executable)
        if found:
            return found
    for folder in ("ProgramFiles(x86)", "ProgramFiles"):
        location = os.environ.get(folder)
        if location:
            edge = Path(location) / "Microsoft/Edge/Application/msedge.exe"
            if edge.is_file():
                return str(edge)
    raise RuntimeError("未找到 Edge。可用 PAPERCLAW_E2E_EDGE 指定浏览器程序路径。")


def check(label, condition):
    print(f"{'PASS' if condition else 'FAIL'} {label}", flush=True)
    assert condition, label


def wait_for(predicate, label, timeout=45):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            value = predicate()
            if value:
                return value
        except (httpx.TransportError, FileNotFoundError, ValueError):
            pass
        time.sleep(0.2)
    raise TimeoutError(label)


class Browser:
    def __init__(self, client, base, folder):
        self.folder = folder
        profile = folder / "edge-profile"
        self.counter = 0
        self.connection = None
        self.process = subprocess.Popen(
            [
                edge_executable(),
                "--headless=new",
                "--disable-background-networking",
                "--disable-extensions",
                "--no-first-run",
                "--no-default-browser-check",
                "--window-size=1280,960",
                "--remote-debugging-address=127.0.0.1",
                "--remote-debugging-port=0",
                f"--user-data-dir={profile}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            port = wait_for(
                lambda: int(
                    (profile / "DevToolsActivePort").read_text().splitlines()[0]
                ),
                "Edge DevTools",
            )
            targets = client.get(f"http://127.0.0.1:{port}/json/list").json()
            target = next(item for item in targets if item["type"] == "page")
            print(
                f"Browser {client.get(f'http://127.0.0.1:{port}/json/version').json()['Browser']}",
                flush=True,
            )
            self.connection = websocket.create_connection(
                target["webSocketDebuggerUrl"], timeout=15, suppress_origin=True
            )
            self.send("Page.navigate", url=base)
        except Exception:
            self.close()
            raise

    def close(self):
        if self.connection:
            try:
                self.send("Browser.close")
            except websocket.WebSocketException:
                pass
            self.connection.close()
        if self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=10)

    def send(self, method, **params):
        self.counter += 1
        self.connection.send(
            json.dumps({"id": self.counter, "method": method, "params": params})
        )
        while True:
            message = json.loads(self.connection.recv())
            if message.get("id") == self.counter:
                if "error" in message:
                    raise RuntimeError(message["error"])
                return message.get("result", {})

    def run(self, expression):
        result = self.send(
            "Runtime.evaluate",
            expression=expression,
            returnByValue=True,
            awaitPromise=True,
        )
        if "exceptionDetails" in result:
            raise ValueError(result["result"].get("description"))
        return result["result"].get("value")

    def screenshot(self, name):
        shot = self.send("Page.captureScreenshot", format="png")
        (self.folder / name).write_bytes(base64.b64decode(shot["data"]))

    def click(self, name):
        result = self.run("""
        (() => {
            const button = [...document.querySelectorAll('button')].find(
                button => button.textContent.trim() === BUTTON
            );
            if (!button || button.disabled) return false;
            button.click();
            return true;
        })()
        """.replace("BUTTON", json.dumps(name)))
        assert result, name

    def canvas(self, page):
        return self.run("""
        (() => {
            const canvas = document.querySelector('canvas[aria-label$="第 PAGE 页"]:not([hidden])');
            if (!canvas) return false;
            const {data} = canvas.getContext('2d').getImageData(0, 0, canvas.width, 100);
            let ink = 0;
            for (let i = 0; i < data.length; i += 4) {
                if (data[i+3] === 255 && data[i] < 200 && data[i+1] < 200 && data[i+2] < 200) ink += 1;
            }
            return {ink, uri: canvas.toDataURL()};
        })()
        """.replace("PAGE", str(page)))


def review(client, scratch):
    owner = register(client, "workspace-owner")
    first = upload_ready(
        client, owner, "Field-method.pdf", "Measured gravity by field methods"
    )
    second = upload_ready(
        client, owner, "Calibration.pdf", "Compared gravity calibration on page two"
    )
    skill = (
        client.get("/api/v1/skills", headers=owner)
        .raise_for_status()
        .json()["data"][0]["id"]
    )

    def make_agent(name, papers=None):
        return (
            client.post(
                "/api/v1/agents",
                headers=owner,
                json={
                    "name": name,
                    "role_prompt": "Review evidence",
                    "scope_mode": "selected" if papers else "library",
                    "paper_ids": papers or [],
                    "skill_ids": [skill],
                },
            )
            .raise_for_status()
            .json()["data"]["id"]
        )

    agent = make_agent("专题阅读")
    calibration = make_agent("仪器校准", [second["id"]])
    profile = scratch / "edge-profile"
    browser = Browser(client, BASE + "/reader/manage", scratch)

    def wait(expression, label):
        return wait_for(lambda: browser.run(expression), label, timeout=12)

    def click(selector):
        quoted = json.dumps(selector)
        wait(f"!!document.querySelector({quoted})", selector)
        browser.run(f"document.querySelector({quoted}).click()")

    def fill(selector, value):
        browser.run(
            """
            (() => {
                const field = document.querySelector(SELECTOR);
                const setter = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(field), 'value').set;
                setter.call(field, VALUE);
                field.dispatchEvent(new Event('input', {bubbles:true}));
            })()
        """.replace("SELECTOR", json.dumps(selector)).replace(
                "VALUE", json.dumps(value)
            )
        )

    def select(value):
        browser.run(f"""(() => {{
            const field = document.querySelector('.reader-composer select');
            field.value = {json.dumps(value)};
            field.dispatchEvent(new Event('change', {{bubbles:true}}));
        }})()""")

    def enter():
        browser.run("document.querySelector('.reader-composer textarea').focus()")
        for event in ("keyDown", "keyUp"):
            browser.send(
                "Input.dispatchKeyEvent",
                type=event,
                key="Enter",
                code="Enter",
                windowsVirtualKeyCode=13,
            )

    def visible(text):
        return f"document.body.innerText.includes({json.dumps(text)})"

    def screenshot(name):
        browser.screenshot(name)

    def geometry():
        return browser.run("""(() => {
            const rect = (selector) => {
                const {x, y, width, height} = document.querySelector(selector).getBoundingClientRect();
                return [x, y, width, height];
            };
            const log = document.querySelector('.reader-messages');
            return {sidebar: rect('.sidebar'), logout: rect('.sidebar-footer button'), user: rect('.user-label'),
                compose: rect('.reader-composer'), message: rect('.reader-messages'),
                button: rect('.reader-composer button[type=submit]'), section: rect('main'),
                top: log.scrollTop, max: log.scrollHeight-log.clientHeight, outer: window.scrollY,
                width: innerWidth, height: innerHeight, scrollWidth: document.documentElement.scrollWidth};
        })()""")

    try:
        browser.send(
            "Emulation.setDeviceMetricsOverride",
            width=1440,
            height=900,
            deviceScaleFactor=1,
            mobile=False,
        )
        wait("location.pathname === '/login'", "management route authentication")
        token = owner["Authorization"].removeprefix("Bearer ")
        browser.run(
            f"localStorage.setItem('paperclaw.token', {json.dumps(token)}); location.href='/reader/manage'; true"
        )
        wait(
            "document.querySelector('.reader-tabs [aria-current=page]').pathname === '/reader/manage'",
            "direct management tab",
        )
        check(
            "Two sidebar destinations and active reader group",
            browser.run("""
            Array.from(document.querySelectorAll('.main-navigation a'), a=>a.pathname).join() === '/library,/reader'
              && document.querySelector('.main-navigation [aria-current=location]').pathname === '/reader'
        """),
        )
        click('.main-navigation a[href="/reader"]')
        wait("!!document.querySelector('.reader-composer textarea')", "question tab")
        select(agent)
        fill(".reader-composer textarea", "gravity browser progressive")
        click('.reader-tabs a[href="/reader/manage"]')
        click('[aria-label="编辑 Agent 专题阅读"]')
        check(
            "Scenario: The chosen agent expands above the skill list",
            browser.run("""
            (() => {
                const editor = document.querySelector('.management-form');
                const row = document.querySelector('[aria-label="编辑 Agent 专题阅读"]').closest('li');
                const skills = document.querySelector('[aria-label="Skill 列表"]');
                return row.contains(editor) && Boolean(editor.compareDocumentPosition(skills) & 4)
                    && editor.contains(document.activeElement);
            })()
        """),
        )
        check(
            "Scenario: The agent editor uses the available width",
            browser.run("""
            (() => {
                const editor = document.querySelector('.management-form');
                return editor.offsetWidth / editor.closest('li').offsetWidth > 0.95
                    && editor.querySelector('textarea').offsetWidth / editor.offsetWidth > 0.9;
            })()
        """),
        )
        screenshot("workspace-agent-editor-desktop.png")
        fill(".management-form input[required]", "专题阅读（已更新）")
        for label in ("指定文献", "Field-method.pdf"):
            browser.run("""
                [...document.querySelectorAll('.management-form label')]
                    .find(label=>label.textContent.trim()===LABEL).querySelector('input').click()
            """.replace("LABEL", json.dumps(label)))
        browser.click("保存 Agent")
        wait(visible("Agent 已保存。"), "agent changes stored")
        click('.reader-tabs a[href="/reader"]')
        wait(
            "document.querySelector('.reader-composer select').selectedOptions[0].text === '专题阅读（已更新）'",
            "refreshed agent name",
        )
        check(
            "Scenario: Returning from management preserves the draft and refreshes the agent",
            browser.run("""
            document.querySelector('.reader-composer textarea').value === 'gravity browser progressive'
            && document.querySelector('.reader-scope summary').textContent === '1 篇指定文献'
        """),
        )

        release = scratch / "gravity-browser-progressive.release"
        enter()
        wait(visible(FIRST), "first delta before releasing second")
        assert not browser.run(visible(SECOND))
        click('.reader-tabs a[href="/reader/manage"]')
        release.touch()
        click('.reader-tabs a[href="/reader"]')
        wait(visible(SECOND), "stream survived tab switching")
        wait(
            "!document.querySelector('.reader-composer button[type=submit]').disabled",
            "first stream ended and configuration refreshed",
        )
        records = [
            json.loads(line)
            for line in (scratch / "requests.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        ]
        assert records[-1]["question"] == "gravity browser progressive"
        assert {item["excerpt"] for item in records[-1]["passages"]} == {
            "Measured gravity by field methods"
        }

        select(calibration)
        fill(".reader-composer textarea", "gravity second turn")
        enter()
        wait(
            "document.querySelectorAll('.reader-answer').length === 2 && !document.querySelector('.reader-composer button[type=submit]').disabled",
            "second answered turn",
        )
        check(
            "Scenario: Consecutive turns keep their messages and sources separate",
            browser.run("""
            (() => {
                const [first, second] = document.querySelectorAll('.reader-turn');
                const right = first.querySelector('.reader-question').getBoundingClientRect().left;
                const left = first.querySelector('.reader-reply').getBoundingClientRect().left;
                return right > left && first.innerText.includes('Field-method.pdf') && second.innerText.includes('Calibration.pdf')
                    && !second.innerText.includes('Field-method.pdf');
            })()
        """),
        )
        citation = ".reader-turn:nth-child(2) .reader-citation-toggle"
        click(citation)
        check(
            "Scenario: Citation opens and collapses its own excerpt",
            browser.run("""
            document.querySelectorAll('.reader-citation-excerpt:not([hidden])').length === 1
            && document.querySelector('.reader-citation-excerpt:not([hidden])').innerText.includes('Compared gravity calibration')
            && performance.getEntriesByType('resource').every(item=>!item.name.includes('/paper-files/'))
        """),
        )
        screenshot("workspace-chat-desktop.png")
        click(citation)
        assert not browser.run(
            "!!document.querySelector('.reader-citation-excerpt:not([hidden])')"
        )
        click(citation)
        browser.click("查看 PDF 第 2 页")
        page = wait_for(lambda: browser.canvas(2), "PDF page 2", timeout=15)
        check("Actual cited PDF page is rendered", page["ink"] > 40)
        screenshot("workspace-citation-pdf.png")
        browser.click("关闭预览")

        for index in range(3):
            fill(
                ".reader-composer textarea",
                f"gravity {index} " + "请分析研究方法及其适用条件。" * 31,
            )
            enter()
            wait(
                f"document.querySelectorAll('.reader-answer').length === {index + 3} && !document.querySelector('.reader-composer button[type=submit]').disabled",
                "long conversation grows",
            )
        release.unlink()
        fill(".reader-composer textarea", "gravity browser progressive")
        enter()
        wait(
            "document.querySelectorAll('.reader-answer').length === 6",
            "second progressive stream",
        )
        browser.run("document.querySelector('.reader-messages').scrollTop = 15")
        wait("document.querySelector('.reader-messages').scrollTop === 15", "scroll up")
        before = geometry()
        release.touch()
        wait(
            "!document.querySelector('.reader-composer button[type=submit]').disabled",
            "long progressive stream done",
        )
        after = geometry()
        assert before["max"] > 200 and after["top"] == before["top"] == 15
        assert (
            before["sidebar"] == after["sidebar"]
            and before["logout"] == after["logout"]
        )
        assert (
            after["outer"] == 0
            and after["button"][1] + after["button"][3] <= after["height"]
        )
        assert (
            0
            <= after["compose"][0]
            + after["compose"][2]
            - after["button"][0]
            - after["button"][2]
            <= 16
        )
        check("Scenario: The composer remains reachable in a long conversation", True)
        check(
            "Scenario: Long workspace content scrolls independently of the sidebar",
            before["user"] == after["user"],
        )
        (scratch / "workspace-scroll.json").write_text(
            json.dumps({"before": before, "after": after}, indent=2), encoding="utf-8"
        )

        for height in (680, 440):
            browser.send(
                "Emulation.setDeviceMetricsOverride",
                width=320,
                height=height,
                deviceScaleFactor=1,
                mobile=True,
            )
            value = geometry()
            check(
                f"320px composer reachable at {height}px",
                value["scrollWidth"] <= value["width"]
                and value["button"][1] + value["button"][3] <= value["height"],
            )
            assert (
                0
                <= value["compose"][0]
                + value["compose"][2]
                - value["button"][0]
                - value["button"][2]
                <= 16
            )
            browser.run(
                "document.querySelector('.reader-messages').scrollTop = document.querySelector('.reader-messages').scrollHeight"
            )
            if height == 680:
                screenshot("workspace-chat-narrow.png")
        browser.send(
            "Emulation.setDeviceMetricsOverride",
            width=320,
            height=680,
            deviceScaleFactor=1,
            mobile=True,
        )
        click('.reader-tabs a[href="/reader/manage"]')
        click('[aria-label="编辑 Agent 专题阅读（已更新）"]')
        browser.run(
            "document.querySelector('.management-form button[type=submit]').scrollIntoView({block:'center'})"
        )
        check(
            "Scenario: Narrow workspace keeps management controls reachable",
            browser.run("""
            document.documentElement.scrollWidth <= innerWidth
            && document.querySelector('.management-form button[type=submit]').getBoundingClientRect().bottom <= innerHeight
            && !!document.querySelector('.sidebar-footer button')
        """),
        )
        screenshot("workspace-editor-narrow.png")
    finally:
        browser.close()
        if profile.exists() and profile.resolve().parent == scratch.resolve():

            def cleanup():
                try:
                    shutil.rmtree(profile)
                except FileNotFoundError:
                    return True
                except OSError:
                    return False
                return True

            wait_for(cleanup, "test profile released", timeout=12)


if __name__ == "__main__":
    with isolated_stack() as (client, scratch):
        review(client, scratch)
        print(f"[PASS] 验收截图与滚动数据位于 {scratch}", flush=True)
