# PR #1 合并门禁验收记录

2026 年 12 月 4 日，文献引路的一次前端依赖升级同时留下了失败和通过的记录。验收者可以沿同一个 PR 对照三个提交，查看当时的合并按钮、失败的检查，以及修复后两项自动检查的输出。[PR #1](https://github.com/Sleepy-sunflower/PaperClaw/pull/1)

## 哪个问题阻止了合并

提交 `cc698c3` 的常规检查通过，安全检查失败。在该版本的前端锁文件上，本地依赖审计按包报告了 3 个高危项（`react-router 6.30.6`、`vite 5.4.21`、`ws 8.22.0`）和 2 个严重项（`tinypool 1.1.1`、`vitest 2.1.9`）。这五项包括传递依赖。GitHub 上的 `check-security` 也在执行 `make check-security` 时失败。[失败提交](https://github.com/Sleepy-sunflower/PaperClaw/commit/cc698c3a948fb6ce813941cb06676fd835914f8f) · [失败的安全检查](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47293568394/job/144907555049)

下图保留了 PR 当时的合并框。GitHub 显示 **Required checks failing**，合并按钮呈灰色。展开的列表显示 `check-security` 和当时的手填验收检查 `review-record` 同时失败，均标为 **Required**。同次运行中的 `check` 已通过。[第一次运行的完整结果](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47293568394)

![PR #1 在两项必需检查失败时禁用了合并按钮](evidence/pr-1-required-checks-failing.png)

## 哪个修改让安全检查通过

提交 `9ff6bd2` 更新了前端依赖声明和锁文件。`react-router` 升至 7.18.7，`vite` 升至 7.3.8，`vitest` 升至 4.1.12，`ws` 升至 8.23.1，新依赖树移除了 `tinypool`。这一次 `check-security` 和 `check` 均通过，旧的 `review-record` 仍失败。至此，可以独立确认依赖修复生效。[修复差异](https://github.com/Sleepy-sunflower/PaperClaw/commit/9ff6bd25f62151e9962bcc452ed07a0d6116358b) · [修复后的三项结果](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47299695502)

提交 `99f5012` 移除了手填验收检查。GitHub 随后只运行 `check` 和 `check-security`，两项均通过。当时回读 PR 得到 `mergeable_state=clean`。同日回读 `main` 的生效规则，确认合并须经过 PR，且当前提交必须取得这两项成功状态。[流程修改](https://github.com/Sleepy-sunflower/PaperClaw/commit/99f50121f59696fea4afd6b931d10ba8bac145a9) · [两项通过的运行](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47302362359) · [main 当前生效规则](https://api.github.com/repos/Sleepy-sunflower/PaperClaw/rules/branches/main)

![成功通过截图](evidence/pr-success.png)

## 只改文档时是否重新检查

提交 `8a0860c` 只改了任务清单、这份报告和一张截图。推入同一 PR 后，GitHub 为该提交重新启动 `check` 和 `check-security`。首次查询时两项都在运行，PR 状态为 `unstable`。两项均以 `success` 结束后，PR 状态变为 `clean`。验收时另行核对了 GitHub 上报告和图片的 Git 对象标识，与本地提交逐一相同。[纯文档提交](https://github.com/Sleepy-sunflower/PaperClaw/commit/8a0860c0aeff5a3fef9ea841d9dd3b63f1f71edb) · [该提交的两项检查](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47304013786)

## 从干净克隆复跑

以下命令检出本次验收的门禁版本。在仓库根目录按 README 的“测试”一节准备 Python、Node.js 24、GNU Make、Docker Compose、OpenSpec 和 Gitleaks，启动 Docker。Windows 使用项目指定的 Python。每个 Make 命令都单独检查退出码。[该版本的环境准备说明](https://github.com/Sleepy-sunflower/PaperClaw/blob/99f50121f59696fea4afd6b931d10ba8bac145a9/README.md#测试)

```bash
git clone https://github.com/Sleepy-sunflower/PaperClaw.git
cd PaperClaw
git switch --detach 99f50121f59696fea4afd6b931d10ba8bac145a9
# 按上面的环境说明安装测试依赖，再执行两个目标
make check
make check-security
```

- **常规检查。** 该版本的本机记录为 132 个 pytest 用例、79 个 Vitest 用例、TypeScript 类型检查和 15 项 OpenSpec 严格校验通过，退出码为 0。验证失败路径时，在独立测试副本引入 TypeScript 类型错误，输出定位到文件和错误号 `TS2322`，Make 返回非零。强制启动测试失败后，核对了日常容器标识、数据卷和已有用户数量，均与测试前一致。[CI 常规检查](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47302362359/job/144936819999)
- **安全检查。** 后端、伴随进程和前端分别完成依赖审计，三个范围的高危、严重和等级待判定项当次均为 0。密钥扫描通过，21 个权限与配置保密用例通过，退出码为 0。用例覆盖无令牌访问、两账号同文的关键词及向量检索、跨账号问答，以及对页面构建产物和接口响应的网关配置泄露检查。依赖审计会使用复跑当天的公告数据。[CI 安全检查](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47302362359/job/144936820407)
- **扫描工具不可用。** 在同一干净克隆中，仅从当前进程的 `PATH` 暂时移除 Gitleaks 的安装目录，再运行 `make check-security`。三处依赖审计和 21 个权限用例仍通过，输出明确写出“找不到 gitleaks”和“未通过：密钥扫描”，只报告工具名和原因。Make 退出码为 2。演练结束后恢复原进程路径。
