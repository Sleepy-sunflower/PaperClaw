# 从干净克隆验收并启动 · 2026-12-08

本次验证同一个公开入口能否从干净克隆准备工具、执行现有门禁，并留下可访问的应用。Windows 使用本机 Git for Windows 的非默认安装目录及 Docker Desktop 的 Linux 容器。Linux 使用 GitHub 托管的 Ubuntu runner，工作流只检出仓库，工具由入口自行安装。首次启动时均未复制项目的 `.env`，也未填入真实模型凭证。

| 环境 | 命令与候选提交 | 实测 |
| --- | --- | --- |
| Windows 本机新克隆 | `.\paperclaw.cmd`，`3491abb`，目录名含空格 | 默认端口 8000 已占用时退出 1，未创建配置或工具缓存。以独立项目名和 18180、18181 重跑，冷启动退出 0。退出后重新请求首页得到 200，健康状态为 `ok`、数据库为 `up`。 |
| Windows 同克隆重跑 | `.\paperclaw.cmd`，快进至 `83d315c`，复用缓存和配置 | 完整重跑退出 0。187 个后端用例、85 个前端用例、19 项 OpenSpec 校验和 26 个权限用例通过。原账号重新登录，文件归属、PDF 与 `.env` 摘要一致。命令退出后实测首页 200、健康 `ok`、数据库 `up`。 |
| Linux CI 新检出 | `bash ./paperclaw.sh`，`3491abb` | 冷启动和热缓存重跑均退出 0。重复运行后，原账号仍能登录、从本人库中读回同一 PDF，配置文件逐字节一致。[本轮工作流](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/48015986105) |
| Linux CI 最终候选 | `bash ./paperclaw.sh`，`83d315c` | 三次执行依次为冷启动成功、审计中断时非零退出、恢复后重跑成功。失败轮停在安全门禁，原账号仍能读取同一 PDF。恢复轮再次核对配置与 PDF 摘要。工作流还分别验证模型字段留空及填写本地测试值时的提示。[完整作业与逐步日志](https://github.com/Sleepy-sunflower/PaperClaw/actions/runs/48017376940) |

Windows 冷启动使用项目引导的 Python 3.12.16、Node.js 24.18.0 和 Gitleaks 8.30.1。常规门禁通过 173 个后端用例、85 个前端用例、类型检查和 19 项 OpenSpec 校验。四个公共模块覆盖 76/76 行；检索压测中，并发 1 与 10 的 P95 分别为 65.78 和 158.37 毫秒。三项依赖审计的高危、严重及待分级项均为零，密钥扫描与 26 个权限用例通过。隔离问答使用两账号和合成 PDF，实际核对了第 2 页出处、流式分段、上游故障及越权拒绝。

**复跑方式。** 从仓库根目录使用 [README 的对应平台命令](../README.md#从干净克隆验收并启动)。第二次执行前，用验收环境的 Python 运行 `python -m tests.verified_start_persistence seed http://localhost:8000`，第二次执行后将 `seed` 改为 `check`。Windows 使用副本的实际端口。脚本重新登录、检查本人库中的上传记录并下载原 PDF，比对完整文件及配置文件的 SHA-256。[复跑脚本](../tests/verified_start_persistence.py) · [Linux 工作流](../.github/workflows/verified-startup.yml)

**失败保护。** Windows 在 Git 安装于 `D:\Tools\Git` 的环境中验证了 `--help` 成功、未知参数失败、8000 和 8001 各自被占用时报告冲突、Docker 不可连接时提前退出。回归用例还覆盖下载校验失败后重试、依赖声明变化、已有卷但丢失配置、三个验收阶段中任一失败后跳过部署，以及迁移、worker、数据库的失败诊断。[启动测试](../tests/normal/test_verified_startup.py) · [配置测试](../tests/failure/test_verified_start_settings.py)

另一次 Windows 实测先占用旧端口 18000。问答栈分配到 `127.0.0.1:58413`，HTTP 测试与 Edge 158 都访问这一地址，浏览器从关键词结果打开了对应 PDF 的「第 2 / 2 页」。随后在该隔离栈停止数据库、停止 worker、令迁移以 17 退出，三种状态均未通过就绪检查。再建一套问答栈注入断言失败，其容器和数据卷均已回收；已有验收部署的容器 ID 保持不变，8000 与 18180 上的数据库仍为 `up`。

Windows 克隆起始时没有项目工具目录；Docker Desktop 与包管理器仍可复用本机已有的镜像、下载缓存。独立 Windows 机器上的全新操作系统验收留待后续。模型效果另见阅读助手的业务评测。
