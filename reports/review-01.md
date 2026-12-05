# 评审 01　登录请求断网后能否重试

**结论。** 2026 年 12 月 4 日，在同一条 Vitest 用例下，`93965c9` 仍显示“正在登录。”，`d5dc072` 显示网络中断提示并结束加载。另一次试验让第一次请求断网、第二次成功。在修复版的同一个登录表单中再次点击登录，即可进入文献库路由。

## 如何发现和判定

历史提案记载，审查者逐条对照规约时发现登录请求的异常未被捕获。材料只将发现者记为“另一位审查者”。本次由 AI 审查历史差异，并用脚本独立复现。判据是请求失败后留在登录页、没有保存令牌、结束加载并给出重试提示，恢复连接后可重新提交。[历史评审](../openspec/changes/archive/2026-11-06-close-review-gaps/proposal.md) · [登录规约](../openspec/specs/user-login/spec.md)

## 修复前后看到了什么

两份副本按各自的锁文件安装依赖，运行同一条 `Login page shows an error when the request fails`。旧副本只从修复提交取出测试文件，用例让登录请求抛出 `TypeError: network`。两个版本均选中了 1 条用例，其余 8 条因名称过滤跳过。

- **修复前，退出码 1。** 找不到“登录没有成功。网络可能中断。留在此页再试。”，失败输出中的页面仍是“正在登录。”，并记录了一次未处理的请求异常。
- **修复后，退出码 0。** 同一用例通过，确认出现错误提示、加载文字消失、地址仍为 `/login`、本地未保存会话令牌。修复在登录请求抛异常时显式更新错误状态并结束本次提交。[修复差异](https://github.com/Sleepy-sunflower/PaperClaw/commit/d5dc072c53101222f6202e39dca2df3476f2d32e)
- **恢复后再次提交，退出码 0。** 补充用例使用真实登录组件和受控网络响应，连续点击两次，核对两次请求内容一致、第二次成功后存入测试会话并跳转到 `/library`。该用例使用测试路由来观察跳转。[重试用例](evidence/review-01-retry.test.tsx)

## 从项目根目录复跑

以下为 Windows PowerShell 命令，需有完整 Git 历史和 Node.js。两个历史副本放在独立的临时目录，原仓库保留本次评审附件。旧版这一步应当出现上述业务断言失败。

```powershell
$run = Join-Path ([IO.Path]::GetTempPath()) ("paperclaw-login-" + [guid]::NewGuid())
$old = Join-Path $run 'before'
$fixed = Join-Path $run 'fixed'
git clone --quiet --no-hardlinks . $old
git clone --quiet --no-hardlinks . $fixed
git -C $old switch --detach 93965c9
git -C $fixed switch --detach d5dc072
git -C $old restore --source=d5dc072 --worktree -- frontend/src/App.test.tsx
git -C $old diff --name-only
$testName = 'Scenario: Login page shows an error when the request fails'
foreach ($copy in @($old, $fixed)) {
    npm.cmd ci --prefix "$copy/frontend" --no-audit --no-fund
    npm.cmd test --prefix "$copy/frontend" -- src/App.test.tsx -t $testName
    Write-Output "Vitest exit=$LASTEXITCODE"
}
Copy-Item reports/evidence/review-01-retry.test.tsx "$fixed/frontend/src/"
npm.cmd test --prefix "$fixed/frontend" -- src/review-01-retry.test.tsx
```
