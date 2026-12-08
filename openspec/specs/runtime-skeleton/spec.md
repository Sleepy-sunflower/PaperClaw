# runtime-skeleton Specification

## Purpose

描述文献引路骨架的对外行为：按仓库说明启动后可以检查应用与数据库是否连通，缺少必填配置时拒绝接受请求，并把每次访问记成一行 JSON。

## Requirements

### Requirement: Documented startup reaches health

仓库 SHALL 在 README 提供手工 Compose 启动和单命令验收启动两种入口，数据库与模型配置字段以 `.env.example` 为准。Windows 从仓库根目录运行 `.\paperclaw.cmd`，Linux 运行 `bash ./paperclaw.sh`。单命令 SHALL 在具备 Git、Bash（Windows 使用 Git for Windows）、已启动且可使用 Linux 容器的 Docker 和 Compose、可访问工具分发及审计服务的网络时自动准备其余项目依赖。成功启动后，8000 端口上的 `GET /health` MUST 返回 HTTP 200。

#### Scenario: Start from a clean checkout

- **WHEN** 操作者把 `.env.example` 复制为 `.env`，填写数据库连接，并运行 README 中的手工启动命令
- **THEN** `GET http://localhost:8000/health` 返回 HTTP 200

#### Scenario: A fresh clone starts with one command

- **WHEN** 操作者在任一支持平台的干净克隆中满足上述前提，尚无 `.env`、项目测试工具或模型凭证，运行该平台的入口
- **THEN** 入口自动完成准备、隔离验收、日常环境启动和就绪检查，成功以 0 退出，终端显示可访问的首页，应用在命令结束后仍可访问

### Requirement: Missing required configuration refuses startup

数据库连接配置缺失或为空时，应用 MUST 拒绝接受连接。进程 MUST 以非 0 状态退出，并且输出 MUST 写明该配置项的名称。对话凭证或嵌入凭证为空时，MUST NOT 阻止本次启动。

#### Scenario: Database connection is absent

- **WHEN** 应用在数据库连接配置缺失或为空时启动
- **THEN** 进程在接受 HTTP 请求之前以非 0 状态退出，且输出写明所缺配置项的名称

#### Scenario: Gateway credentials are empty

- **WHEN** 应用带着可用的数据库连接启动，且对话凭证与嵌入凭证为空
- **THEN** 应用接受请求，并且 `GET /health` 返回 HTTP 200

### Requirement: Health check is unauthenticated

`GET /health` MUST NOT 要求凭证。成功时的响应体 MUST 表明应用已启动且数据库可达，并且 MUST 包含 `request_id`。响应体 MUST NOT 包含密码、令牌或网关凭证。

#### Scenario: Request without credentials

- **WHEN** 客户端在不带 `Authorization` 头的情况下调用 `GET /health`
- **THEN** 响应状态为 HTTP 200，响应体报告应用已启动、数据库可达，并包含 `request_id`

#### Scenario: Response does not leak secrets

- **WHEN** 客户端在成功启动后调用 `GET /health`
- **THEN** 响应体不包含数据库密码或任何网关凭证

### Requirement: Unreachable database is reported as down

数据库不可达时，`GET /health` MUST 返回 HTTP 503。响应体 MUST 将数据库报告为不可达，并且 MUST NOT 将其报告为可达。

#### Scenario: Database is stopped

- **WHEN** 应用正在运行且数据库不可达
- **THEN** `GET /health` 返回 HTTP 503，且响应体将数据库报告为不可达

### Requirement: Unknown API paths return not found

对本版本未定义的应用路径发起的请求 MUST 返回 HTTP 404。响应 MUST 包含 `request_id`。

#### Scenario: Unknown path

- **WHEN** 客户端调用 `GET /api/v1/missing`
- **THEN** 响应状态为 HTTP 404，且响应体包含 `request_id`

### Requirement: Each request writes one JSON log line

每个已完成的 HTTP 请求，应用 MUST 恰好写一行日志。该行 MUST 是单个 JSON 对象，包含 `time`、`level`、`request_id`、`method`、`path` 和 `status`。响应头 `X-Request-Id` MUST 等于该 `request_id`。该行 MUST NOT 包含密码或网关凭证。

#### Scenario: Health request is logged

- **WHEN** 客户端调用 `GET /health` 且响应已完成
- **THEN** 应用新写一行 JSON 日志，其 `request_id` 等于响应头 `X-Request-Id`，且 `method` 为 `GET`、`path` 为 `/health`、`status` 为该 HTTP 状态码

### Requirement: The shell exposes two empty entries

根页面 MUST 返回 HTTP 200 的 HTML，且包含文本 `文献引路`、`文献库` 和 `阅读助手`。文献库和阅读助手 SHALL 继续使用现有的两个入口。未登录访问文献库或阅读助手 MUST 进入登录页，且在认证前不得显示文献、上传或提问控件。登录后各入口的可用功能与空状态遵循对应的文献库和阅读助手规格。

#### Scenario: Open the root page

- **WHEN** 客户端请求 `GET /`
- **THEN** 响应为 HTTP 200 的 HTML，且包含 `文献引路`、`文献库` 和 `阅读助手`

#### Scenario: Open either entry

- **WHEN** 未登录访问者打开文献库入口或阅读助手入口
- **THEN** 进入登录页，认证前不显示文献、文件上传或提问控件

### Requirement: Companion process answers only a liveness check

伴随进程 SHALL 在自己的端口上提供 `GET /health`，并返回 HTTP 200 的 JSON。响应体 MUST 将该进程标识为 `companion`，且 MUST 包含 `request_id`。该进程上的任何其他路径 MUST 返回 HTTP 404。伴随进程 MUST NOT 查询数据库，也 MUST NOT 调用外部文献服务。

#### Scenario: Companion health

- **WHEN** 客户端调用伴随进程的 `GET /health`
- **THEN** 响应为 HTTP 200 的 JSON，将该进程标识为 `companion`，并包含 `request_id`

#### Scenario: Companion has no other route

- **WHEN** 客户端调用伴随进程上除 `/health` 以外的任意路径
- **THEN** 响应状态为 HTTP 404

### Requirement: Prepare a repeatable verification environment

单命令 SHALL 把运行现有门禁所需的工具与依赖准备到项目专用位置，按受支持版本和仓库依赖声明复用缓存。首次使用和重跑 MUST 能在未预装 Python、Node.js、GNU Make、OpenSpec 或 Gitleaks 的宿主机执行。工具准备或校验失败 MUST 以非零状态结束并指明阶段。

#### Scenario: Cold and warm tool caches

- **WHEN** 在干净环境首次运行，随后在同一克隆中再次运行
- **THEN** 首次取得并校验所需工具，第二次复用有效缓存，两次均实际执行门禁；依赖声明或版本改变时重新准备受影响的依赖

#### Scenario: Prerequisite or port unavailable

- **WHEN** Docker 或 Compose 不可用，或日常端口 8000、8001 被其他进程或其他 Compose 项目占用
- **THEN** 在下载项目工具或更改日常部署前以非零状态退出，输出具体前置条件或冲突端口，同一克隆自己的在运行服务可正常重跑

### Requirement: Preserve deployment configuration and stored papers

单命令 SHALL 在首次部署时自动生成数据库所需的字段和随机密码，连接串必须与初始化配置一致。重跑 MUST 保留已有的有效配置和持久卷。配置不完整或无法安全复用已有卷时 MUST 提示如何修正，保留现场。凭证值 MUST NOT 写入终端或验收摘要。

#### Scenario: First configuration without provider credentials

- **WHEN** 尚无日常配置或数据，操作者也未提供模型凭证
- **THEN** 创建仅供该部署使用的数据库配置，日常环境中的模型配置保持未设置；成功摘要说明可打开系统，真实 PDF 向量入库及阅读问答需相应服务配置

#### Scenario: Existing settings and papers survive a rerun

- **WHEN** 操作者已有有效 `.env`、数据库、账号和文件，再次运行入口
- **THEN** 保留配置文件及其数据库与模型设置，原账号可登录、原文件仍属于该账号；摘要只显示配置完整性，真实模型质量须另行实测

#### Scenario: Incomplete configuration is recoverable

- **WHEN** 已有 `.env` 缺少必需的数据库字段，或存在本项目的数据卷而原数据库配置文件已丢失
- **THEN** 以非零状态结束，指出缺失字段名或提示恢复原配置，现有文件和数据卷保持可恢复，补齐后可执行同一命令重试

### Requirement: Gate deployment on isolated acceptance

入口 SHALL 依次执行与 `make check` 同源的常规门禁、与 `make check-security` 同源的安全门禁、隔离问答端到端验收。测试 MUST 使用专属数据库、合成材料和可预测的模型接口，并仅清理本轮测试资源。只有三项均真实通过才允许创建或更新日常服务。

#### Scenario: Offline model simulation exercises the application

- **WHEN** 在没有真实模型凭证的环境验收
- **THEN** 通过实际应用接口上传合成 PDF，验证检索出处的文件及页码、分段回答、完成事件和跨账号拒绝；测试模型服务仅供隔离环境使用

#### Scenario: Acceptance failure protects a running deployment

- **WHEN** 常规门禁失败、安全审计未完成或有阻断项、或问答验收失败
- **THEN** 入口输出失败阶段和重试提示，非零退出，跳过日常部署；既有应用、账号和文献仍可使用，下一次执行重新运行验收

### Requirement: Report readiness for the deployed application

单命令 SHALL 后台启动日常 Compose 项目，检查迁移成功退出、后台入库进程正在运行、应用首页返回 HTTP 200 HTML，并在有界等待内确认同一部署的 `GET /health` 返回 HTTP 200、`status=ok`、`checks.database=up`。所有条件成立时才输出成功摘要和首页地址。

#### Scenario: Healthy deployment remains available

- **WHEN** 三项验收通过且日常服务满足全部就绪条件
- **THEN** 输出各阶段结果、首页与健康检查地址，以 0 退出，日常服务继续运行，测试模型不会接收其请求

#### Scenario: Failed migrations or unhealthy services are visible

- **WHEN** 日常迁移失败、后台入库进程退出、首页打不开，或数据库健康状态持续异常
- **THEN** 在有界时间内以非零退出，明确指出服务或探测阶段，保留日常数据并提供可复跑的诊断方式；失败结果不能显示为启动成功
