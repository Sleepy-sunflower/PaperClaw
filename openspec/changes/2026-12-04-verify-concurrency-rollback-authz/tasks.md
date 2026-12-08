## 1. Transaction rollback

- [x] 1.1 在 `tests/failure/test_paper_ingest_failures.py` 新增独立用例，经上传、后台处理及真实数据库事务写入两段正文。仅在第二段写入时注入无效的向量字面量；单独运行该用例，核实第一段插入已返回且第二段收到预期的数据库错误。
- [x] 1.2 在同一用例中用新连接核实本次文献、片段都为零，任务仍存在、`paper_id` 为空且状态不是「已可检索」。用上传者令牌验证关键词检索返回 HTTP 200，本次专用词命中为空、对照文献可命中；将实测任务状态、数据库和接口结果写入 `reports/risk-transaction.md`。

## 2. Concurrent deletion

- [x] 2.1 复用 `tests/normal/test_paper_file_delete_race.py`，补齐后台先持锁时删除确实进入锁等待的同步断言。分别运行两条用例，核实第一种顺序中删除返回早于后台继续写入，第二种顺序中观察到删除受阻并在后台提交后完成。
- [x] 2.2 两条用例都在双方结束后用新连接核对任务及原 PDF、文献、片段和向量均无残留，再用原上传者令牌确认原文件接口返回 HTTP 404 和 `not_found`。在 `reports/risk-concurrency.md` 分别记录两个测试节点、观察到的事件与最终结果。

## 3. Authorization and source ownership

- [x] 3.1 在检索及问答测试中准备两个账号各自上传的同文 PDF，保留可区分的文件名和独立取得的预期标识。两个账号轮流执行关键词检索、向量检索和限定本人文献提问，核实六次请求各有本人命中，逐条比对文件、文献、片段、页码和摘录，问答以 `sources` 为准。
- [x] 3.2 复跑并补齐拒绝访问用例。验证不带令牌的文献列表、检索和问答均返回 HTTP 401 与 `unauthenticated`；验证读取或限定提问时，他人文献与不存在的 UUID 均返回 HTTP 404 与 `not_found`，逐字段比较公开错误信息。将双向命中和拒绝结果、对应节点写入 `reports/risk-authz.md`。

## 4. Reproduction and project checks

- [x] 4.1 从仓库根目录按三份报告的命令逐组复跑，逐项核对被测版本及本地改动、测试环境、节点、实际结果和结论一致，确认示例只含合成资料，且不含访问凭据。
- [x] 4.2 顺序运行 `make check` 和 `make check-security`，记录各自退出状态及测试结果。若某项失败，在对应报告保留失败原因和复跑结果，按实测结果核定三查是否通过。
