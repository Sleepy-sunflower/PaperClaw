## Context

`pyproject.toml` 已配置 pytest 发现路径。`frontend/package.json` 已有 `vitest run`，并通过 `package-lock.json` 锁定 TypeScript。后端的首页测试也会调用前端构建，因此运行 pytest 前就需要安装前端依赖。OpenSpec 当前可运行全量严格校验。

`tests/conftest.py` 支持传入 `PAPERCLAW_TEST_DATABASE_URL`，缺省路径则会删除同名测试容器并占用固定端口。`tests/normal/test_clean_checkout.py` 会在仓库根目录启动默认 Compose 项目，然后请求固定的 8000 端口。直接拼接现有命令会让两次检查互相干扰，也可能读到日常服务的健康响应。

远端 `origin` 在 GitHub。仓库现有测试记录写入被忽略的 `test-reports/` 和 `tmp/`。学期说明明确由一人兼任开发和验收角色。

## Goals / Non-Goals

- **Goals**　同一个提交在本机和 CI 使用相同检查入口，能定位失败项。验收者能从同一个 PR 的记录还原合并决定。
- **Non-Goals**　部署、全套浏览器演示、性能与覆盖率阈值、完整期末报告分别依照学期计划安排。本次聚焦日常可重复执行的合并检查。

## Decisions

1. **用 Make 统一入口，保留各工具的原生结果。** 根目录提供两个独立目标。常规目标运行 `python -m pytest`、`frontend/` 中的 `npm test` 和已安装的 `tsc --noEmit`，以及 `openspec validate --all --strict`。安装步骤写进 README，前端用 `npm ci`，CI 安装与仓库兼容的固定 OpenSpec CLI。本机示例采用 AGENTS.md 指定的 Python 并设置 UTF-8，执行器可用变量选择自己的解释器。GitHub 工作流直接调用 Make，避免在 YAML 再维护一份检查清单。

2. **让真实数据库和启动测试归本次运行所有。** 为每次调用分配独立的 Compose 项目名、测试库和卷，选择可用宿主机端口并从 Compose 取得实际地址。将 `PAPERCLAW_TEST_DATABASE_URL` 显式传给 pytest，让启动测试探测本次项目。另用断言核对默认配置发布 8000 端口。复用测试环境文件中的示例值或临时生成测试配置，显式覆盖连接参数和网关配置。成功、失败均回收本次资源。这样既能保留真实健康检查，也能和开发栈并存。

3. **安全目标分三段报告。**
   - **依赖。** 以 `backend/requirements.txt`、`companion/requirements.txt` 在各自干净环境中实际解析的版本和 `frontend/package-lock.json` 为输入，覆盖传递依赖和锁定的前端开发依赖。可用 `pip-audit` 和 `npm audit` 的结构化结果。高危或严重项阻断。缺少等级的已知漏洞单列为待判定并阻断，直到有可核实的公告分级或完成升级。输出包名、版本、公告编号和计数。查询失败、无效数据和结果为零应可区分。
   - **密钥。** 用 Gitleaks 对受版本控制的文件扫描并启用输出脱敏。本机扫描包含准备提交的文件版本，CI 扫描当前 PR 检出的版本。若固定测试值误报，只给已核实的具体位置或指纹记录例外，保留该文件其他内容的扫描。
   - **权限与配置。** 复用 `tests/failure/test_paper_file_api_failures.py`、`tests/failure/test_search_failures.py`、`tests/normal/test_search.py` 和 `tests/failure/test_question_failures.py` 中对应的用例。在隔离环境植入可识别的假网关配置，验证页面构建产物和接口响应均不含这些值。所选测试必须被收集并执行。

4. **让单人项目能完成一次可复核的审核。** GitHub Actions 为面向 `main` 的 PR 提供三个名称固定的必需状态，分别为 `check`、`check-security` 和 `review-record`。前两个实际执行 Make 目标。第三个读取 PR 正文中的验收记录，用 GitHub 提供的作者或最近编辑者身份确认填写者具有仓库维护权限，再核对完整 head SHA、检查对象、方法、实际结果和通过结论。开发者切换到验收角色，复查差异和结果后填写。审核脚本只验证身份、版本和记录完整性。新提交触发全套检查，编辑记录触发重新核验。核验读取当前正文和提交，并取消同一 PR 的过时运行。GitHub 禁止 PR 作者批准自己的 PR，单人项目以此必需状态落实留痕审核。已有更严格的多人审核规则予以保留。[GitHub 审核说明](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/approving-a-pull-request-with-required-reviews)

5. **用平台状态证明合并受阻。** 所有面向 `main` 的 PR 均产生必需状态。技术检查使用独立运行环境和只读权限，审核文本只作为数据解析。核实远端已有保护规则后，以增量方式要求走 PR 并绑定工作流实际报告的状态名称。将失败时的合并框状态或只读查询结果与两次运行链接、提交和修复原因保存在 `reports/merge-gate.md`。原始日志留在 CI，仓库保留可阅读的脱敏摘要。[GitHub 必需检查说明](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)

## Risks / Trade-offs

- 开发机当前 PowerShell 没有解析到 GNU Make。实施时在 README 给出可用的 Windows 安装或调用方式，并在 Git Bash 下从干净克隆验证正式命令。CI 使用带 Docker Compose 的 Linux 执行器。
- 漏洞数据库、镜像仓库或工具下载临时不可用时，日志应指明依赖服务，恢复后可在同一提交重跑。只有检查实际完成才能给出通过结论。
- 分支保护受远端权限、仓库可见性和账户方案影响。实施时核实可用能力并回读配置，有权限缺口时单列待办。本地模拟可验证错误传播，期末阻断证据仍取自真实 PR。

## Migration Plan

1. 在变更分支实现并复跑两个本地目标，确认日常栈和测试数据隔离。
2. 用面向 `main` 的 PR 首次运行工作流，取得检查名称。应用保护规则前记录现状，启用后读回并核对当前 PR 的合并条件。
3. 在规则生效期间记录一个真实失败，保留当时的阻断证据。在同一 PR 修复、复跑并更新审核，形成可提交的记录。尚未遇到真实问题时，证据任务保持待办。
4. 更换或恢复工作流时，先让接替的检查在 PR 上运行，再切换必需状态并核对原有规则，防止引用已移除的检查导致后续 PR 全部被锁住。
