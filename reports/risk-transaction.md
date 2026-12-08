# 事务检查：第二个片段写入失败

2026-12-04，本地入库事务回滚用例通过。PostgreSQL 拒绝第二段写入后，数据库中该文献和片段均为零，第一段的专用词也没有检索结果。同账号原有文献仍可检索。原上传任务保留，实测状态为「处理中」。

## 故障发生在哪里

先上传一份含 `controlmarker` 的对照文献并正常入库，再上传两页短 PDF，每页各生成一段含 `rollbackmarker` 的正文。后台通过真实的抽字、切块及入库流程，两次嵌入均使用本地生成的合法 2048 维向量。在写入函数中，仅第二次序列化向量时交给 SQL 一个无效字面量。PostgreSQL 返回 `22P02`，错误信息含注入值。同步插入循环已进入第二段，说明文献及第一段的插入语句均已返回。[入库实现](../backend/app/db/papers.py) · [失败路径测试](../tests/failure/test_paper_ingest_failures.py)

## 观察结果

1. 异常退出事务后，新连接仍能按上传标识读取原任务，`paper_id` 为空、状态为「处理中」。按所属用户及文件摘要计数，文献为 0。按同一用户及两段共有的正文标记计数，片段为 0。
2. 用上传者令牌做两次关键词检索，均返回 HTTP 200。查询 `rollbackmarker` 得到空数组，查询 `controlmarker` 只命中先前成功上传的文件。
3. 当前后台会向调用方抛出此次数据库错误。这次检查验证了写入回滚和检索可见性；自动重试及任务何时离开「处理中」仍待单独验证。

## 复跑

基线提交为 `c4fff3b644fe73a4173f95c06c6a87b7ea5edaea`，测试使用本次工作区新增的回归用例和已有的临时库夹具改动。Windows、Python 3.14.6、pytest 9.1.1、PostgreSQL 16.15、pgvector 0.8.6。在仓库根目录用 PowerShell 执行，保持 Docker 运行，让夹具自行创建和清理临时库。

```powershell
$env:PYTHONIOENCODING='utf-8'
& D:/Tools/miniconda3/python.exe -m pytest -q -s tests/failure/test_paper_ingest_failures.py::test_second_chunk_write_rolls_back_paper_and_first_chunk
```

首次运行和按上述命令复跑均为 1 项通过，退出码 0。复跑用时 9.01 秒，两轮均观察到 `22P02` 和「处理中」。

## 项目整体检查

2026-12-04，从同一工作区先运行 `make check`，再运行 `make check-security`。首次 `make check` 退出码为 1。后端 134 项通过，唯一失败项是 `test_readme_startup_health_reports_database_up`：临时 Compose 项目的 `migrate` 容器退出 1，启动命令因此失败。该次输出未保留迁移进程内部的错误，具体原因未确认。前端 79 项、类型检查和 14 项 OpenSpec 校验均通过。[启动测试](../tests/normal/test_clean_checkout.py)

同一配置单独启动成功。随后原样复跑完整 `make check`，退出码为 0：后端 135 项通过，前端 9 个文件的 79 项通过，TypeScript 和 14 项 OpenSpec 校验均通过。两次运行之间没有调整启动配置或业务实现。安全检查的分项结果见[权限报告](risk-authz.md)。
