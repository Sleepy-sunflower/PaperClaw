# 评审 03　文献库的检索结果能否打开对应 PDF 原页

**结论。** 2026 年 12 月 4 日，在提交 `c4fff3b644fe73a4173f95c06c6a87b7ea5edaea` 的独立环境中，从文献库上传两页 PDF，按关键词 `Newton` 检索，点击「查看原文」。检索结果和预览均显示 `review-source.pdf` 第 2 页，预览正文与原件第二页一致。此样本未发现文件或页码偏差。[检索规约](../openspec/specs/paper-retrieval/spec.md)

## 样本与判据

测试账号使用独立数据库和受控嵌入服务。复跑脚本现场生成 `review-source.pdf`，并在上传前逐页读回文字。第 1 页是 `Archive overview on page one.`，第 2 页是 `Newton measured gravity on page two.`。关键词只出现在第二页。通过条件是命中指向同一文件、返回第二页的原句，点击结果后浏览器实际渲染该页。下载接口返回的字节也应与上传样本相同。[复跑脚本](evidence/review_source_page.py)

## 三处观察

1. **接口回归。** `test_hit_points_to_the_original_pdf_page` 通过，退出码 0。此用例有自己的 `physics.pdf`：第 2 页含 `Second page Newton`。真实测试库中的片段与接口的文件标识、页码和原文逐项吻合，带令牌读取的 PDF 内容与上传字节一致。[接口用例](../tests/normal/test_search.py)
2. **前端组件。** `Search result opens the cited page` 通过，退出码 0，另 10 条按名称跳过。点击「查看原文」会带授权请求命中文件，模拟渲染器收到页号 2，工具栏显示第 2 / 2 页。这个结果证明组件把命中页码传给了预览。[组件用例](../frontend/src/pages/LibrarySearch.test.tsx)
3. **真实浏览器。** Edge 158 在隔离 Compose 栈的文献库实际上传样本、等待入库、选择关键词方式并检索。同账号对同一查询的 HTTP 响应只有 1 条命中，`file_id` 为 `ed8068d6-d3ae-42a8-8788-c2ac5229f2c9`，`page` 为 2，`excerpt` 为第二页的整句。打开预览后，浏览器资源记录包含该标识的原件请求，画布标签为“review-source.pdf 第 2 页”。核读下方截图，结果中的文字与 PDF 页面上实际绘出的原句一致。下载字节与本次上传样本逐字节相等，SHA-256 为 `92e1b790df3bd1d839a20ea672af6428de12322a7506075554d6917da4ca0753`。新一轮运行会分配新的文件标识。

![关键词 Newton 命中 review-source.pdf 的第二页，下方 PDF 预览显示相同原句和第 2 / 2 页](evidence/review-03-source-page-2.png)

## 从项目根目录复跑

需要 Git、Node.js、运行中的 Docker、Edge、项目的 Python 测试依赖（`tests/requirements.txt`）和 `websocket-client`。项目现有端到端脚本共用 18000、18001，请在这两个测试端口空闲时执行。以下 PowerShell 命令创建历史版本的独立副本，并只带入本次评审脚本。执行完成后，脚本会打印命中字段、样本摘要和新截图的路径。

```powershell
$src = Join-Path ([IO.Path]::GetTempPath()) ("paperclaw-source-" + [guid]::NewGuid())
git clone --quiet --no-hardlinks . $src
git -C $src switch --detach c4fff3b
Copy-Item reports/evidence/review_source_page.py "$src/reports/evidence/"
Push-Location $src
try {
    $env:PYTHONIOENCODING = 'utf-8'
    $py = 'D:\Tools\miniconda3\python.exe'
    npm.cmd ci --prefix frontend --no-audit --no-fund
    & $py -m pytest -q tests/normal/test_search.py::test_hit_points_to_the_original_pdf_page
    npm.cmd test --prefix frontend -- src/pages/LibrarySearch.test.tsx -t 'Search result opens the cited page'
    & $py -m reports.evidence.review_source_page
} finally { Pop-Location }
```

在新截图中对照结果文件名、命中页码、工具栏总页数和 PDF 正文。按上面命令从干净副本复跑时，新分配的文件标识是 `ce55d21f-70c0-4b21-8404-3db29f233708`，三个检查均通过，截图再次显示相同文件、第二页及对应原句。本次实测覆盖已登录账号的关键词检索及同一文件的原页预览。向量排序和跨账号权限各有独立测试。
