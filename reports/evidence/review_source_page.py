"""从项目根目录执行 python -m reports.evidence.review_source_page。"""

import hashlib
import json
from contextlib import closing
from io import BytesIO

from pypdf import PdfReader

from tests.e2e_questions import isolated_stack, register
from tests.e2e_reader_workspace import Browser, wait_for
from tests.e2e_real_upload import make_pdf


def review(client, browser, scratch, headers):
    filename = "review-source.pdf"
    pages = ["Archive overview on page one.", "Newton measured gravity on page two."]
    pdf = make_pdf(pages)
    sample = scratch / filename
    sample.write_bytes(pdf)
    assert [p.extract_text().strip() for p in PdfReader(BytesIO(pdf)).pages] == pages

    def wait(expression, description):
        return wait_for(lambda: browser.run(expression), description)

    wait("location.pathname === '/login'", "隔离账号的登录页面")
    session = headers["Authorization"].removeprefix("Bearer ")
    browser.run(
        f"localStorage.setItem('paperclaw.token', {json.dumps(session)});"
        "location.href='/library'; true"
    )
    wait("!!document.querySelector('#pdf-file')", "文献库上传入口")
    root = browser.send("DOM.getDocument")["root"]["nodeId"]
    picker = browser.send("DOM.querySelector", nodeId=root, selector="#pdf-file")
    browser.send("DOM.setFileInputFiles", nodeId=picker["nodeId"], files=[str(sample)])
    browser.click("上传")
    wait("document.querySelector('.task-panel')?.innerText.includes('已可检索')", "上传入库")

    browser.run("""
        const mode = document.querySelector('.search-controls select');
        mode.value = 'keyword';
        mode.dispatchEvent(new Event('change', {bubbles: true}));
    """)
    browser.run("""
        const input = document.querySelector('input[type=search]');
        Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')
            .set.call(input, 'Newton');
        input.dispatchEvent(new Event('input', {bubbles: true}));
    """)
    browser.click("检索")
    result = wait("document.querySelector('.search-results li')?.innerText", "关键词命中")
    assert all(value in result for value in [filename, "第 2 页", pages[1]]), result
    hits = client.get(
        "/api/v1/search", params={"q": "Newton", "mode": "keyword"}, headers=headers
    ).raise_for_status().json()["data"]
    assert len(hits) == 1, hits
    hit = hits[0]
    assert (hit["filename"], hit["page"], hit["excerpt"].strip()) == (filename, 2, pages[1])
    original_path = f"/api/v1/paper-files/{hit['file_id']}/content"
    assert client.get(original_path, headers=headers).raise_for_status().content == pdf
    browser.click("查看原文")
    wait("!!document.querySelector('canvas:not([hidden])')", "PDF 预览渲染完成")
    canvas = browser.run("document.querySelector('canvas').getAttribute('aria-label')")
    indicator = browser.run("document.querySelector('.preview-toolbar p').innerText")
    assert canvas == f"{filename} 第 2 页" and "第 2 / 2 页" in indicator
    paths = browser.run("performance.getEntriesByType('resource').map(e => new URL(e.name).pathname)")
    assert original_path in paths
    browser.run("document.querySelector('.preview-toolbar').scrollIntoView({block:'center'})")
    browser.screenshot("source-page-2.png")
    print(json.dumps({
        "hit": hit, "matched_original_sha256": hashlib.sha256(pdf).hexdigest(),
        "canvas": canvas, "page_indicator": indicator,
        "screenshot": str(scratch / "source-page-2.png"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    with isolated_stack() as (client, scratch):
        headers = register(client, "source-review")
        with closing(Browser(client, str(client.base_url.join("/library")), scratch)) as browser:
            review(client, browser, scratch, headers)
