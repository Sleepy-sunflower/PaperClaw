## Why

仓库已经有后端测试、前端测试和 OpenSpec 规约，但开发者要分别运行，提交到 `main` 前也缺少一份能追溯到该版本的检查结果。学期验收需要展示一次真实问题怎样阻止合并，以及修复后怎样通过审核。

## What Changes

- 在仓库根目录提供 `make check`，一次执行后端 pytest、前端 Vitest、TypeScript 类型检查和 OpenSpec 严格校验。保留真实数据库与 Compose 启动测试，使用隔离的测试资源。
- 提供 `make check-security`，审计后端、伴随进程和前端依赖，扫描版本控制中的密钥，并复跑无令牌访问、跨账号访问和服务端配置保密用例。任一必查项失败或未能执行均返回非零状态。
- 面向 `main` 的拉取请求（PR）在 GitHub Actions 运行相同命令。将两条命令的状态和本次提交的审核记录设为合并条件，适配项目说明中的单人验收角色。
- 在 `reports/merge-gate.md` 留存一次真实 PR 的失败运行、平台阻断、修复提交、成功运行及审核依据，供期末报告引用。

## Capabilities

### New Capabilities

- `merge-gates` 规定开发者如何复跑检查、哪些结果必须阻止合并，以及验收者如何复核放行依据。

### Modified Capabilities

## Impact

实施涉及根目录 `Makefile`、测试依赖与启动夹具、GitHub Actions 工作流、`README.md` 和验收记录。分支保护还需在 GitHub 仓库配置并验证。独立浏览器演示、性能基线和 MCP 开发按学期计划后续阶段推进。
