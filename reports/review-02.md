# 评审 02　前端依赖修复是否解除安全阻断

**结论。** 在 PR #1 中，`cc698c3` 的功能检查通过，安全检查失败。提交 `9ff6bd2` 只更新前端依赖声明和锁文件，随后同一项 `check-security` 通过。该次 PR 运行整体仍显示失败，独立失败项是当时的手填验收检查 `review-record`。[第一次运行](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47293568394) · [修复后的运行](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47299695502)

## 工具发现了什么

当时的本地安全目标用 `npm audit` 检查前端锁文件，含开发及间接依赖。下表按受影响的包计数。高危和严重项均会使该项目的安全目标返回非零。首次本地审计归类为高危 3、严重 2、等级待判定 0。包名、等级和计数取自当时的本地审计摘要。GitHub 的任务状态用于核对该版本在 CI 是否通过。[当时的验收记录及截图](merge-gate.md)

| 包 | 首次审计时的版本 | 当时等级 | 修复后的锁文件 |
| --- | --- | --- | --- |
| react-router | 6.30.6 | 高危 | 7.18.7 |
| vite | 5.4.21 | 高危 | 7.3.8 |
| ws | 8.22.0 | 高危 | 8.23.1 |
| tinypool | 1.1.1 | 严重 | 已移出依赖树 |
| vitest | 2.1.9 | 严重 | 4.1.12 |

## 修复怎样得到验证

2026 年 12 月 4 日复核了两个提交的锁文件和 GitHub 运行。旧版本的 `check-security` 失败步骤是执行 `make check-security`。修复后，本地前端审计的高危、严重和待定项均为 0，GitHub 同名任务成功。两次运行的 `check` 都成功，两次 `review-record` 都失败。这样可以将依赖升级的效果定位到安全检查。[首次安全任务](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47293568394/job/144907555049) · [修复提交](https://github.com/Sleepy-sunflower/PaperClaw/commit/9ff6bd25f62151e9962bcc452ed07a0d6116358b) · [修复后安全任务](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/47299695502/job/144927852655)

## 从项目根目录复查

PowerShell 7 可直接读取两个历史版本的锁文件。用最后两条命令核实修改范围和修复内容，再打开上面的任务链接核对提交与状态。

```powershell
foreach ($rev in @('cc698c3', '9ff6bd2')) {
    $lock = git show "${rev}:frontend/package-lock.json" | ConvertFrom-Json -AsHashtable -Depth 99
    foreach ($name in @('react-router','vite','ws','tinypool','vitest')) {
        $pkg = $lock.packages["node_modules/$name"]
        if ($pkg) { "$rev $name $($pkg.version)" } else { "$rev $name absent" }
    }
}
git diff --name-only cc698c3 9ff6bd2
git diff cc698c3 9ff6bd2 -- frontend/package.json
```

要复查审计，可在检出相应提交的独立副本根目录执行 `npm audit --prefix frontend --include=dev --package-lock-only --json`。本次于 2026 年 12 月 4 日分别执行：旧版退出 1，高危 3、严重 2、中等 4。修复版退出 0，这三个等级均为 0。该命令使用运行当天的公告库，今后复测时应另记日期。历史结论仍可从上述锁文件、当时的计数和固定运行独立核对。
