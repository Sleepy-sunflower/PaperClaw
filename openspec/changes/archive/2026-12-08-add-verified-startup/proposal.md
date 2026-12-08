## Why

期末验收者从 Git 克隆项目后，需要分别准备本机工具、安装依赖、填写数据库配置、执行检查并启动 Compose。现有门禁能证明临时测试环境通过检查，验收者还需要知道自己将要打开的应用是否就绪，以及真实文献问答还缺哪些配置。

## What Changes

- 在仓库根目录增加 Windows 的 `.\paperclaw.cmd` 和 Linux 的 `bash ./paperclaw.sh`。从干净克隆出发，具备 Git、可运行 Linux 容器的 Docker Compose 和网络即可按平台执行一次命令。Windows 包装器使用 Git for Windows 自带的 Bash。
- 自动准备项目专用测试工具和依赖，复用常规门禁、安全门禁及已有的隔离问答端到端验收。验收使用合成 PDF 和受控的嵌入、对话服务，覆盖上传、检索页码、流式回答与跨账号拒绝。
- 首次启动按 `.env.example` 生成一致的数据库配置。重跑复用原配置和文献卷。对话、嵌入配置可留空，此时终端说明真实 PDF 向量入库和阅读问答的配置条件。
- 三项验收全部通过后启动日常服务。验证迁移退出状态、后台入库进程、首页与数据库健康结果，再输出访问地址。失败时说明阶段、原因和重试方式。
- 分三步交付：先让两项门禁在干净环境运行，再接入配置、隔离问答与启动探测，最后用 Windows 和 Linux 的干净克隆实测并更新 README 和验收证据。

## Capabilities

### New Capabilities

### Modified Capabilities

- `runtime-skeleton` — 扩展现有文档化启动要求，规定单命令的前置条件、工具准备、隔离验收、配置复用、就绪判据和可重试的失败行为。

## Impact

预计涉及根目录入口、工具引导与缓存、问答验收的端口分配、README 和复跑记录。继续使用 [现有门禁](../../../../tools/merge_gate.py)、[问答验收](../../../../tests/e2e_questions.py)、[Compose 配置](../../../../docker-compose.yml) 和 [健康接口](../../../../backend/app/services/health.py)。本变更沿用现有认证、数据持久化和主干门禁约定。
