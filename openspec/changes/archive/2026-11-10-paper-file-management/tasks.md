## 1. 页数与数据访问

- [x] 1.1 新增 `003_paper_file_page_count.up.sql` / `.down.sql`，在 `backend/app/db/migrate.py` 登记版本，并把 `ingest_tasks.page_count` 写进 `docs/data-dictionary.md`；用独立测试库验证迁移前的行保留、升级后列可空、撤回后原有列与行仍在。
- [x] 1.2 调整 `backend/app/services/papers.py` 的 PDF 抽取流程，在处理进程成功读取 PDF 页数时写入 `page_count`，解析失败时保留 `null`；用测试覆盖新上传处理后页数准确、待处理和无效 PDF 的页数为空。
- [x] 1.3 在 `backend/app/db/papers.py` 增加按 `user_id` 列出上传文件元数据、读取单份原 PDF 和检查任务存在性的查询；用独立测试库验证列表只含当前用户、四种状态可列出、大小等于原字节长度、排序稳定且结果不含 PDF 字节。

## 2. 文件列表与原件接口

- [x] 2.1 新增 `GET /api/v1/paper-files`，按统一 JSON 结构返回元数据，保留 `GET /api/v1/papers` 原有行为；用 `tests/normal/` 和 `tests/failure/` 的 Scenario 用例验证列表、空列表、跨用户隔离及无令牌拒绝。
- [x] 2.2 新增 `GET /api/v1/paper-files/{file_id}/content`，校验标识和归属后返回原始 `application/pdf` 字节及私有缓存头，失败时用统一 JSON 错误；用测试验证四种状态均可读取、字节与上传一致、他人和不存在的响应相同、无令牌和错误标识被拒绝。
- [x] 2.3 在 `.cursor/rules/3-security.mdc` 登记三个新接口的 Bearer 授权条件，在 `.cursor/rules/2-backend.mdc` 写明成功 PDF 字节响应的统一 JSON 例外；逐条核对实际路由、成功响应和错误响应与规则一致。

## 3. 完整删除与并发协调

- [x] 3.1 在数据访问层实现按当前 `user_id` 锁定任务并在一个事务里删除任务、片段和文献；让最终入库事务先锁定并确认同一任务仍存在，处理进程在嵌入调用前检查任务是否已删除；用同步点测试验证「写入先完成」和「删除先完成」两种顺序均无残留或重新写入。
- [x] 3.2 新增 `DELETE /api/v1/paper-files/{file_id}`，成功时返回统一 JSON，错误标识、无令牌、他人文件和不存在文件分别按规格返回；用测试覆盖待处理、处理中、已可检索和失败的删除，以及删除后读取为 `not_found`、同一 PDF 可重新上传、他人数据不变。

## 4. 文献库页面

- [x] 4.1 将 `frontend/src/pages/LibraryPage.tsx` 的文件展示接到新列表，显示文件名、大小、页数或「页数待确认」、上传时间和状态，并保留现有上传与任务日志；用组件测试覆盖四种状态、空状态、列表失败、文件名按文本显示和上传后的刷新。
- [x] 4.2 增加带 Bearer 头的 PDF 预览与下载，使用临时对象地址并在关闭或完成后撤销，失败时展示可重试的错误；用组件测试验证请求头、下载文件名、错误状态和对象地址释放，并在真实浏览器手动确认 PDF 能在页面内打开。
- [x] 4.3 增加永久删除提示、确认与取消、删除中和失败状态；成功后停止该文件轮询并刷新列表，失败时保留文件项；用组件测试验证取消不发请求、确认后发请求、失败可重试、处理中删除不出现错误轮询提示。

## 5. 说明与整体验收

- [x] 5.1 更新 `README.md` 的文件管理说明，写明四种状态、页数未知、预览、下载、永久删除及已下载副本的范围；核对文案与 `specs/paper-file-management/spec.md` 一致，并运行 `openspec validate --strict --type change "2026-11-10-paper-file-management"`。
- [x] 5.2 按 Scenario 名称核对新增后端与前端用例的覆盖，并运行 `pytest --junitxml=test-reports/junit.xml`、`cd frontend` 后运行 `npm test`；验证两处退出码均为 0，原有上传、登录和文献列表用例仍通过。
- [x] 5.3 在独立 Compose 测试栈用真实 HTTP、处理进程和数据库验证上传→列表→预览/下载字节→删除→重新上传，并用同步点或可控桩覆盖处理中删除；驱动脚本和桩放 `tests/`、产物放 `tmp/`，运行后核对本机 `.env` 与日常栈未改变。
