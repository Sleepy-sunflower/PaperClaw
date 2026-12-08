# 第二阶段验收索引

从文献库选中一条检索结果，读者应能打开自己的原始 PDF、看到命中的那一页。下面七项检查从这个操作一直追到数据库和出错时的表现。历史评审固定在各自的原提交。新增的评审材料见 `eb2219c`，并发、事务和权限用例见 `aefb803`，完整的测试、索引迁移与压测工具见 `249999a7ef2a649d04aaa70f712c7a87f66a069a`。[第二阶段验收计划](../docs/第二阶段验收计划.md)

## 从干净副本开始

2026 年 12 月新增了从干净克隆自动准备依赖、运行门禁与隔离问答、启动日常服务的入口。Windows 与 Linux 的实测和复跑方法见[单命令验收记录](verified-startup.md)。以下命令保留了第二阶段各项检查的手工复查方式。

在待验收分支的项目根目录打开 PowerShell。下面的命令先记下当前提交号，再从完整 Git 历史创建副本，便于同时复查现版和旧版。先准备 GNU Make、Node.js 24、OpenSpec、Gitleaks 和运行中的 Docker。测试会建立自己的数据库和应用，嵌入向量在本地生成。安全检查需要连网查询依赖公告。[环境准备](../README.md#测试)

```powershell
$rev = git rev-parse HEAD
$copy = Join-Path ([IO.Path]::GetTempPath()) ('paperclaw-accept-' + [guid]::NewGuid())
git clone --no-local . $copy
Set-Location $copy
git switch --detach $rev
git rev-parse HEAD
git status --porcelain
$env:PYTHONIOENCODING = 'utf-8'
$py = 'D:/Tools/miniconda3/python.exe'
& $py -m pip install -r tests/requirements.txt
npm.cmd ci --prefix frontend --no-audit --no-fund
make check
if ($LASTEXITCODE -ne 0) { throw '常规检查失败，查看上方日志' }
make check-security
if ($LASTEXITCODE -ne 0) { throw '安全检查失败，查看上方日志' }
```

克隆后的 `git status --porcelain` 应为空，两项目标各自以 0 退出。以下命令均从副本根目录执行。

## 一、接口入口

检索词去除首尾空白后允许 1 至 200 个字符，问答允许 1 至 1,000 个字符。测试分别送入空白、刚好达到上限和超出一字的输入，另查问答字段类型和文献标识。有效输入应被接受，无效输入应返回 HTTP 400、`invalid_argument` 和空的 `data`。无令牌访问见第六项。[检索边界](../tests/boundary/test_search_query.py) · [问答边界](../tests/boundary/test_question_validation.py)

```powershell
& $py -m pytest -q tests/boundary/test_search_query.py tests/boundary/test_question_validation.py
```

## 二、业务逻辑

用同一份两页 PDF 核对命中文件、摘录和页码，再点击「查看原文」，预览应打开第二页。另测后台入库与用户删除相遇的两种顺序。双方结束后，重新连接数据库应查到零条任务、文献和片段，读取原文件返回 404。[原页评审和浏览器截图](review-03.md) · [并发检查](risk-concurrency.md)

```powershell
& $py -m pytest -q tests/normal/test_search.py::test_hit_points_to_the_original_pdf_page tests/normal/test_paper_file_delete_race.py
npm.cmd test --prefix frontend -- src/pages/LibrarySearch.test.tsx -t 'Search result opens the cited page'
```

## 三、数据库

在第二个片段写入时让 PostgreSQL 返回错误，用新连接检查文献和第一段一起回滚。同时检索旧文献作对照。新文献应查不到，旧文献应仍可命中。原上传任务实测停在「处理中」，后续自动重试尚待验证。索引迁移另有升级、降级和恢复后的定义核对。查询计划见第七项。[事务报告](risk-transaction.md) · [索引迁移测试](../tests/normal/test_chunk_index_migration.py)

```powershell
& $py -m pytest -q -s tests/failure/test_paper_ingest_failures.py::test_second_chunk_write_rolls_back_paper_and_first_chunk tests/normal/test_chunk_index_migration.py
```

## 四、公共函数

用完整后端测试采集配置、令牌鉴权、响应封装、密码及令牌处理这四个共用模块的可执行语句行。分母为 76，门槛为 100%。增加配置输入测试后，原来漏测的 5 行全部被执行，四个模块的源文件与统计范围相同。单独运行下面两条命令可生成并检查本次数据。[覆盖率报告及前后数据](coverage.md) · [阈值](../tools/quality-limits.json)

```powershell
make coverage
& $py -m tools.quality_limits coverage test-reports/coverage.json
```

## 五、错误处理

模拟登录请求断网，页面应结束加载、给出重试提示并留在登录页。历史评审还复现了恢复连接后从同一表单成功登录。问答分别检查检索服务不可用、没有相关片段、模型连接或输出中断，核对 HTTP 状态、流事件以及可公开的错误信息。[登录修复前后及重试](review-01.md) · [问答错误用例](../tests/failure/test_question_failures.py)

```powershell
npm.cmd test --prefix frontend -- src/App.test.tsx -t 'Scenario: Login page shows an error when the request fails'
& $py -m pytest -q tests/failure/test_question_failures.py tests/normal/test_questions.py::test_no_relevant_passage_skips_the_chat_model
```

## 六、安全

执行 `make check-security`。未登录时，列表、检索和提问均应返回 401。两个用户上传相同 PDF 后，关键词检索、向量检索和限定问答应各自只返回本人的文件及出处。他人文献和不存在的文献应给出相同的 404 业务响应。服务端的模型设置与密钥应留在服务端。依赖审计的高危、严重和未能分级项须为零，密钥扫描和权限用例均须通过。[权限三查](risk-authz.md) · [依赖修复评审](review-02.md) · [第一阶段 PR 的真实阻断、修复和放行记录](merge-gate.md)

## 七、性能

固定数据含 32 个用户、1,024 份就绪文献和 8,192 个就绪片段，另有待处理对照。四条关键词查询和一条向量查询均要核对出处及执行计划。关键词 HTTP 压测按并发 1 和 10 各测三轮，每轮 200 次。共 1,200 次正式请求，任一错误均阻断。各档取三轮中位数，并发 1 要求 P95 ≤ 100 毫秒且每秒至少 15 个正确请求，并发 10 要求 P95 ≤ 310 毫秒且每秒至少 50 个正确请求。[压测报告及完整查询计划](bench.md) · [已保存的验收原始数据](evidence/bench-acceptance.json)

```powershell
make bench
& $py -m tools.quality_limits bench test-reports/bench.json
```

若要验证门禁确实能拦截旧结果，把最后一条命令的文件换成 `reports/evidence/bench-before.json`，旧计划全表扫描片段表，应退出 1。覆盖率用相同方式检查 `reports/evidence/coverage-before.json`，71/76 应退出 1。[索引优化前的数据](evidence/bench-before.json) · [补测前的覆盖率数据](evidence/coverage-before.json)

## 2026 年 12 月 5 日复跑记录

在 Windows 上从 `249999a7ef2a649d04aaa70f712c7a87f66a069a` 创建独立的完整克隆，核对 Git 工作区为空，按锁文件安装前端依赖后运行两项检查。使用本机 Python 3.14.6、Node.js 24.19.0、GNU Make 4.4.1、Gitleaks 8.30.1 和 Docker Compose 5.5.1。

- **常规检查**用时 219 秒，退出 0。后端 163 项、前端 79 项、OpenSpec 严格校验 15 项通过，TypeScript 类型检查通过。四个公共模块覆盖 76/76 行。`GET /health` 在独立启动测试中返回 200，数据库状态为 `up`。pytest 报一条关于 Starlette 测试客户端使用 HTTPX 的弃用提示。
- **安全检查**用时 102 秒，退出 0。后端、伴随进程与前端的高危、严重及待分级项均为 0。密钥扫描通过，23 项权限与配置保密测试通过。
- **性能实测**共 1,200 次正式请求，六轮均为零错误。并发 1 的三轮中位数为 P95 51.12 毫秒、每秒 28.95 次正确请求。并发 10 为 131.63 毫秒、每秒 90.67 次。五条检索 SQL 的计划均通过检查。用同一阈值复判已保存的基线和验收数据时，旧的全表扫描和 71/76 覆盖率各自退出 1，优化和补测后的数据各自退出 0。
- **三份评审**分别抽查。登录用例在旧版复现卡在“正在登录”，退出 1。修复版通过，断网后在同一表单再次提交也通过。依赖评审核对了两个提交的五项锁文件版本变化，并从 GitHub 读回同一安全任务的失败与通过结果。原页评审重跑了接口和组件用例，并对照已有浏览器截图确认两处都显示同一文件的第 2 页及相同原文。[登录评审](review-01.md) · [依赖评审](review-02.md) · [原页截图](evidence/review-03-source-page-2.png)
- **三项高风险检查**按报告单独复跑，并发 2 项、事务 1 项、权限 8 项，加上原页接口共 12 项通过。事务失败时数据库返回 `22P02`，任务保持「处理中」，新文献和片段均回滚。[并发记录](risk-concurrency.md) · [事务记录](risk-transaction.md) · [权限记录](risk-authz.md)
