# 并发检查：删除正在入库的 PDF

2026-12-04，两个并发用例均通过。后台和删除操作结束后，任务、原 PDF、文献、片段及向量均无残留。两个用例分别控制操作顺序，并在独立测试库中运行。[并发测试](../tests/normal/test_paper_file_delete_race.py)

## 用户先删除

`test_delete_before_worker_write` 先验证上传者能读取与上传内容逐字节相同的 PDF。后台在生成嵌入时发出信号并暂停；删除函数成功返回后才放行。测试确认嵌入函数确实继续执行、后台调用正常结束，再检查最终状态。这条路径验证了后台拿到过期的处理结果后，已删除的文献不会重新生成。

## 后台先持锁

`test_delete_after_worker_locks_task` 让后台锁住任务并插入文献，在序列化片段向量时暂停。删除操作从第二条数据库连接发出。第三条连接读取 `pg_blocking_pids`，核实被阻塞的是本次删除连接，持锁的是本次后台连接。观察到这对连接的锁关系后才放行写入，后台完成提交，删除随即完成。等待设有超时，异常时也释放暂停的线程。

## 两条路径的最终状态

每条用例只上传一个文件。双方结束后重新连接 PostgreSQL，`ingest_tasks`、`papers`、`chunks` 行数分别为 0、0、0。原 PDF 随任务存放在 `ingest_tasks.pdf`，向量随片段存放在 `chunks.embedding`。上传者随后读取同一原文件，响应为 HTTP 404 和 `not_found`。[写入和删除实现](../backend/app/db/papers.py)

## 复跑

基线提交为 `c4fff3b644fe73a4173f95c06c6a87b7ea5edaea`，工作区在原有竞态用例上增加锁关系和原文件断言，沿用当前临时库夹具。Windows、Python 3.14.6、pytest 9.1.1、PostgreSQL 16.15、pgvector 0.8.6。嵌入结果由本地替身生成。从仓库根目录在 PowerShell 执行，Docker 负责提供临时库。

```powershell
$env:PYTHONIOENCODING='utf-8'
& D:/Tools/miniconda3/python.exe -m pytest -q -v tests/normal/test_paper_file_delete_race.py
```

首次运行和按上述命令复跑均为 2 项通过，退出码 0。复跑用时 8.80 秒，包含临时数据库的启动和清理。
