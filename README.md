# 文献引路

面向个人研究的文献阅读助手。用户上传自己的论文并向阅读助手提问，助手只依据该用户的文献库和本次检索到的出处回答。


## 本机运行

需要已安装 Git 与 Docker Desktop（含 Docker Compose）。

```powershell
git clone <仓库地址>
cd paperclaw
Copy-Item .env.example .env
docker compose up --build
```

macOS 或 Linux 把复制环境文件的那一行换成 `cp .env.example .env`。

填写 `POSTGRES_USER`、`POSTGRES_PASSWORD`、`POSTGRES_DB`。`DATABASE_URL` 使用同一套账号，主机名为 `db`，端口为 `5432`。`LLM_*` 和 `EMBEDDING_*` 可以留空。

启动后访问 [http://localhost:8000/health](http://localhost:8000/health)。返回应用与数据库的连通状态即表示启动成功。

密钥只写在本机的 `.env` 里。`.env.example` 只保留键名。

## 数据保存

数据库数据保存在 Docker 卷 `pgdata` 里。`docker compose down` 之后再 `docker compose up -d`，用户、会话、文献、片段和迁移记录都还在，用原先的用户名和密码仍能登录。只有 `docker compose down -v` 会删掉这个卷，把库清空；下一次启动重新执行 `db/init` 和迁移。数据文件不进仓库工作区，`git status` 保持干净。数据库端口不对宿主机发布。

启动顺序是 db 就绪 → 一次性 `migrate` 容器执行迁移并退出 → api 与 worker 启动。`docker compose ps` 里看到 `migrate` 是 `Exited (0)` 属于正常。

改了 `.env` 里的 `POSTGRES_PASSWORD` 之后，卷里存的仍是首次初始化时的口令，`GET /health` 会把数据库报成不可达。两条路：`docker compose down -v` 重新起（会清空数据），或者在容器里执行 `ALTER ROLE <数据库用户名> PASSWORD '<新口令>'` 让两边一致。

## 查看数据库内容

在仓库根目录执行，不需要手动进容器，也不需要知道数据库口令。

```powershell
python tools/db_inspect.py
```

输出会打印到终端，同时写进 `tmp/db-inspect.txt`（终端把中文显示成乱码时打开这个文件看）。它分节显示用户、会话、文献、入库任务和片段正文摘要，只显示白名单字段：不含 `password_hash`、`token_hash`、PDF 字节和向量数值。脚本只读，不改数据，不读取也不修改 `.env`。栈没有启动时会写明原因并以非 0 退出码结束。

查看独立测试栈时指定项目名和环境变量文件：

```powershell
python tools/db_inspect.py --project paperclaw-e2e --env-file tests/e2e-compose.env
```

## 注册、登录和登出

打开 http://localhost:8000/ 。还没有登录时会进入登录页。这一页没有「文献引路」大标题，也没有文献库和阅读助手菜单。注册和登录在同一页。

用户名是 1 至 32 个字符，只含小写字母、数字和连字符。密码是 1 至 72 个字符。先注册，再用同一组用户名和密码登录。登录成功后进入文献库，这时才出现大标题和两个菜单。侧栏底部、登出按钮上方显示当前用户名；还没有文献时显示空状态。

菜单里的「登出」会结束这次登录，并回到登录页。关掉浏览器再打开，登录仍然保留，直到点击登出。

注册、登录或登出的请求因为网络中断失败时，页面留在原处并显示错误，不会一直显示加载中。文献库读取当前会话超过 10 秒同样显示错误，刷新页面再试。

登录后的页面采用浅色工作区：桌面左侧为导航，窄屏时导航移到内容上方，并标明当前页面。文献库显示上传入口；登录页保留各自独立的登录与注册表单。阅读助手可以围绕本人已经入库的文献提问。

## 上传文献

登录后在文献库选择一份 PDF 并点击「上传」，单份最大 20 MiB。提交期间显示「正在上传」并阻止重复提交。上传马上返回，处理由另一个进程完成；「最近的上传」常显任务当前状态：「待处理」「处理中」「已可检索」「失败」。点击「查看处理详情」可以展开或收起已观察到的状态历史，以及「抽字」「切块」「嵌入」「写入」步骤；收起不会停止轮询。处理进程在两次轮询之间就跑完时，中间状态可能不出现，页面可以直接显示「已可检索」，详情保留服务端返回的四个步骤。处理失败时留在文献库并显示错误。

文献库展示当前用户已接受的全部上传；已可检索文献接口只返回处理完成的文献。别人的文献不会出现在你的列表里，也无法用你的令牌读到。同一份 PDF 再次上传只保留一份文献。

处理进程使用 `.env` 里的 `EMBEDDING_BASE_URL`、`EMBEDDING_API_KEY`、`EMBEDDING_MODEL` 和 `EMBEDDING_DIM`。这些值可以留空，留空时仍能上传，但任务会变为「失败」。密钥只写在本机 `.env` 里，不出现在页面和接口响应中。

## 管理 PDF 文件

文献库列出你所有已接受的 PDF 上传，包括「待处理」「处理中」「已可检索」「失败」。每项显示文件名、以 B、KB、MB 等单位表示的原文件大小、页数、上传时间和状态。新文件在处理进程读出页数前，以及旧上传或无法解析页数的文件，会显示「页数待确认」。已可检索文献接口 `GET /api/v1/papers` 仍只列出完成入库的文献。

每项都可以在页面内预览或下载上传时的原 PDF，包括尚在处理或处理失败的文件。预览在列表上方的阅读区打开，工具栏显示当前页码，可翻页、下载原件或关闭；窄屏时 PDF 按比例显示。读取原文件需要当前登录令牌；没有令牌或用别人的令牌无法读取。读取或预览失败时可重试，同一文件操作进行中会阻止重复点击，其他文件的预览或下载仍可操作。

点击「删除」后，页面会要求确认永久删除。确认前可点击取消或按 Escape 返回，键盘焦点会回到原来的删除按钮；确认框内可用 Tab 切换操作。确认后，服务端的原 PDF、入库任务、文献和片段一起删除；正在处理的文件也可以删除，处理进程不会把它重新入库。删除失败时保留文件并允许重试。已经下载到你设备上的副本不会被删除。删除后再次上传同一份 PDF 会生成新任务。

## 检索文献正文

登录后，在文献库的「检索文献正文」输入 1 至 200 个字符。检索范围是当前账号已完成入库的 PDF 正文。

- **向量检索**是默认方式，按语义相似度返回最多 5 段原文，余弦距离上限为 0.70。需要服务端配置与入库相同的嵌入服务。勾选「显示余弦相似度」可以查看保留两位小数的分数，开关默认关闭。
- **关键词检索**按空白拆词，同一段原文须包含全部词。英文匹配不区分大小写，中文按输入的连续字面匹配。命中的检索词在原文片段中加粗。嵌入服务不可用时仍可使用。

结果显示文件名、页码和原文片段。「显示条数」默认取前 3 条，可选 1 至 5 条。调整条数或相似度开关会即时更新当前结果。点击「查看原文」会打开 PDF 的对应页。没有找到相关片段时会显示空结果。嵌入服务或网络故障会显示错误并提供重试。出处文件已删除时，请重新检索。

接口为 `GET /api/v1/search`，需要 Bearer 令牌。查询参数为 `q` 与可选的 `mode=vector` 或 `mode=keyword`。成功响应的 `data` 最多包含 5 条，各条含 `chunk_id`、`paper_id`、`file_id`、`filename`、从 1 起的 `page` 和原文 `excerpt`。向量结果另含数值 `cosine_similarity`，等于 1 减去排序使用的余弦距离。无命中时 `data` 为 `[]`，查询参数非法时返回 400，向量嵌入服务不可用时返回 503，错误响应的 `data` 为 `null`。

## 阅读助手

文献入库后，从主导航进入「阅读助手」，默认打开「提问」页签（`/reader`）。在底部输入 1 至 1000 个字符的问题，并在输入框右下方选择 Agent。按 Enter 或点击「发送」提交，Shift+Enter 换行。自己的问题靠右，助手的回复靠左逐段显示。桌面端滚动右侧内容时，左栏的用户名和登出保持可见。

在同一工作区切换到「助手管理」页签（`/reader/manage`），可查看、新建、编辑和删除本人的 Agent 和 Skill。Agent 编辑表单在对应条目下展开。每个账号有一套可编辑的初始配置。Skill 保存名称和一段提示词。Agent 保存名称、角色提示词和按顺序绑定的 Skill，提问范围可设为整个个人文献库或多篇指定文献。删除正在使用的 Skill 前请先换绑。指定文献全部被删除后，该 Agent 的范围保持为空，可在管理页重新绑定。切回「提问」时保留草稿和当前工作区内的消息，并刷新 Agent 和文献范围。

每次提问单独检索资料。每条回复下方列出本轮资料，点击文件名和页码展开原文片段，再点收起。展开后可打开 PDF 对应页。无命中时显示「资料里没有相关内容」，跳过对话模型。网络或服务故障时可重试原问题，部分回答会标为未完成。

对话接口由服务端的 `LLM_BASE_URL`、`LLM_API_KEY` 和 `LLM_MODEL` 配置。地址填写兼容 `/chat/completions` 的接口基址。向量检索复用文献入库使用的嵌入设置。只填写数据库连接仍可启动应用并检查健康状态。

`GET` 和 `POST /api/v1/agents`、`/api/v1/skills` 用来列出和创建个人配置。单条路径另支持 `GET`、`PATCH`、`DELETE`。都需要 Bearer 令牌。Skill 的正文是 `instructions`。创建 Agent 时提交 `role_prompt`、`skill_ids`、`scope_mode` 和 `paper_ids`，两种资源均须有 `name`。`scope_mode` 为 `library` 时 `paper_ids` 为空，为 `selected` 时填写已入库文献 UUID。读取或修改他人资源返回 404，删除被绑定的 Skill 返回 409。

`POST /api/v1/questions` 使用 Bearer 令牌和 JSON 请求体。`question` 为问题文本，`agent_id` 为所选 Agent。旧客户端省略 `agent_id` 时使用当前用户仍存在的初始 Agent。可选的 `paper_id` 只会把允许的范围缩小到单篇。前置错误返回统一 JSON。成功响应使用 `text/event-stream`，依次发送 `sources`、`delta` 和 `done`。无命中只发送 `done`，其中 `data.outcome` 为 `no_match`。已开始的流在故障时以 `error` 结束。

阅读助手和配置管理的现行约定见 [本地文献问答](openspec/specs/local-literature-qa/spec.md) 和 [助手管理](openspec/specs/reader-agent-management/spec.md)。

## 测试

第二阶段验收从[七类核查索引](reports/README.md)开始。索引给出干净克隆的复跑命令，并链接历史评审、权限隔离、事务回滚、并发删除及检索性能的实测记录。

合并检查需要 Git、GNU Make、Python、Node.js 24 和运行中的 Docker。Docker Compose 需支持 `!override`（2.24.4 或更新）。CI 使用 Python 3.12，本机 Windows 可用 AGENTS.md 中的 Miniconda。Windows 在 PowerShell 安装工具后重新打开终端。

```powershell
winget install --id ezwinports.make --exact --source winget
winget install --id Gitleaks.Gitleaks --exact --source winget
```

首次从仓库根目录准备依赖（Windows Git Bash）。在 Linux 使用 `python3` 替换下面的 Windows 解释器路径，并安装 Gitleaks 8.30.1。

```bash
PYTHONIOENCODING=utf-8 /d/Tools/miniconda3/python.exe -m pip install -r tests/requirements.txt
npm ci --prefix frontend --no-audit
npm install --global @fission-ai/openspec@1.13.0
make --version
gitleaks version
```

日常检查直接在仓库根目录运行。可用 `make PYTHON=/path/to/python check` 指定解释器。

```bash
make check
make check-security
```

- `make check` 在完整 pytest 中采集四个后端公共模块的行覆盖率，再检查关键词和向量查询计划、关键词 HTTP 性能、Vitest、TypeScript 和 OpenSpec。每次创建本轮专属的数据库、端口和测量结果，任一必查项失败都会返回非零。[门禁阈值](tools/quality-limits.json)
- `make bench` 单独采集执行计划和六轮 HTTP 压测结果至 `test-reports/bench.json`。向量由本地生成，API 只绑定临时回环端口，子进程清除嵌入与对话配置。准备好 Docker 即可复跑。[性能报告](reports/bench.md)
- `make coverage` 单独运行完整 pytest，用测试依赖中的 coverage.py 写出 `test-reports/coverage.json`。在仓库根目录执行 `python -m tools.quality_limits coverage test-reports/coverage.json` 可复核门槛；性能使用 `bench test-reports/bench.json`。Windows 可用上文的 Miniconda 解释器。[覆盖率报告](reports/coverage.md)
- `make check-security` 分别审计后端和伴随进程的实际解析依赖以及前端锁文件（含开发依赖），扫描 Git 暂存及已跟踪的工作区文件，再运行权限与配置保密用例。新文件请先加入 Git 暂存区。高危、严重、尚无可核实分级的漏洞，密钥扫描命中、回归失败或审计未完成均返回非零。依赖结果包含包名、版本和公告，密钥结果只列规则与位置。
- 单独保存后端测试报告可运行 `python -m pytest --junitxml=test-reports/junit.xml`，Windows 使用上方指定的解释器。单独运行前端组件测试用 `npm test --prefix frontend`。

面向 `main` 的拉取请求自动运行 `check` 和 `check-security`。新提交会触发新一轮检查，结果和日志可在 PR 的 Checks 页查看。仓库管理员在 GitHub 的 `main` 分支规则中启用「通过 PR 合并」，将这两项设为必需检查。当前提交的两项检查都通过后，自动门禁放行。

端到端真实上传验证（真实 Compose 栈 + 本地桩嵌入端点，不使用真实网关、不改本机 `.env`）在仓库根目录执行 `python tests/e2e_real_upload.py`。生成的 PDF 样本和桩日志在 `tmp/` 里，可以打开查看。

数据持久与数据库可视化脚本的端到端验证（注册、上传、`down` 后重新 `up`、再运行 `tools/db_inspect.py`）执行 `python tests/e2e_persistence_and_inspect.py`。它用同一个独立 Compose 项目名，结束时 `down -v` 拆栈，报告写在 `tmp/db-inspect-e2e.txt`。

PDF 文件管理的端到端验证执行 `python -m tests.e2e_pdf_management`，覆盖列表元数据、原件字节、用户隔离、完整删除、重新上传和处理中删除。脚本自动启动并清理独立测试栈及受控桩，报告写在 `tmp/pdf-management-e2e.txt`。

阅读助手的端到端验证执行 `python -m tests.e2e_questions`，用隔离的 Compose 测试栈和受控网关验证多页 PDF、文献范围、用户隔离、真正的流式传输及取消连接。报告保存在 `tmp/paperclaw-qa-*/api-results.txt`。

阅读助手的浏览器验收需要 Edge 和 Python 的 `websocket-client` 包（`python -m pip install websocket-client`）。执行 `python -m tests.e2e_reader_workspace`，覆盖页签、草稿恢复、Agent 表单、流式回答、PDF 出处及桌面和窄屏滚动。可通过 `PAPERCLAW_E2E_EDGE` 指定浏览器程序路径。截图和测量记录保存在 `tmp/paperclaw-qa-*/`。各端到端脚本会共用测试端口，请依次运行。
