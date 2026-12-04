## 1. 检索入口与个人边界

- [x] 1.1 新增 `GET /api/v1/search` 路由并在 `backend/app/main.py` 明确注册，先验证 Bearer 令牌，再校验 `q` 的 1 至 200 字符边界和 `mode` 白名单；成功与错误沿用统一 JSON 结构，私有结果禁止缓存。对应 `Missing or invalid token cannot search`、`Query length boundaries`、`Unknown mode is rejected`，在 `tests/failure/` 和 `tests/boundary/` 验证 401、400、无片段泄露及非法方式不调用嵌入接口。
- [x] 1.2 在 `backend/app/db/` 增加共用的个人已入库片段查询范围，连接 `chunks`、`papers`、`ingest_tasks` 并返回 `chunk_id`、`paper_id`、`file_id`、`filename`、`page`、`excerpt`；排序与限制条数之前限定三处 `user_id` 和「已可检索」。对应 `Search reaches body text in a ready PDF`、`Pending failed and deleted files stay absent`、`Hit points to the original PDF page`、`Another user's identical text stays private`，在 `tests/normal/`、`tests/failure/` 用独立测试库验证所有标识和原文均只属于当前用户。

## 2. 两种检索方式

- [x] 2.1 实现默认及显式 `vector` 分支：复用服务端嵌入配置，校验 2048 维有限向量，在限定用户的片段中按余弦距离、稳定次序取距离不超过 0.70 的最多 5 条。对应 `Default and explicit vector modes agree`、`Distance threshold and result limit apply`、`No matching passage returns an empty list`，以受控向量和真实数据库用例验证顺序、阈值两侧、5/6 条边界和空数组。
- [x] 2.2 为向量检索的缺失配置、请求失败及错误维度提供有界错误处理，响应和日志不含地址、密钥或模型名，也不回退关键词；对应 `Embedding failure is not an empty result`，在 `tests/failure/` 逐类注入故障并核对非 200、`data=null` 与机密不泄露。
- [x] 2.3 实现 `keyword` 分支：按空白拆词，对同一片段用绑定参数和转义后的 `ILIKE` 条件同时匹配全部词，稳定排序并限制 5 条，不读取或调用嵌入配置。对应 `All terms occur in one excerpt`、`Filename and semantic similarity do not create keyword hits`、`Literal special characters and English case are respected`、`Keyword search survives embedding outage`，在 `tests/normal/`、`tests/failure/` 验证跨片段不命中、特殊字符字面匹配、英文大小写和嵌入故障下仍可检索。

## 3. 文献库结果与原文定位

- [x] 3.1 在当前 `frontend/src/pages/LibraryPage.tsx` 增加有标签的查询与方式选择、结果列表及加载、空、错误、重试状态，所有文件名和原文作为文本渲染，带 Bearer 令牌请求并阻止旧响应覆盖新查询。对应 `Empty and failed searches have distinct feedback`、`A stale response cannot replace a newer query`，用前端组件测试验证方式参数、四种状态、错误恢复、特殊文本和请求竞态。
- [x] 3.2 扩展现有页内 PDF 预览以接受结果给出的 `file_id` 与起始 `page`，保持 Bearer 原文件读取、翻页、关闭与对象地址释放；删除后打不开的出处清理旧预览并提示重新检索。对应 `Search result opens the cited page`、`A removed source cannot be previewed as a hit`，用前端组件测试和至少两页的真实 PDF 复核第 2 页画面与失败反馈。

## 4. 说明与整体验收

- [x] 4.1 更新 `README.md` 的检索操作、两种方式、出处字段和故障含义，核对所有新增 Scenario 与 `tests/normal/`、`tests/failure/`、`tests/boundary/` 及前端测试的名称映射；运行 `openspec validate --strict --type change 2026-11-11-add-traceable-retrieval`，确认退出码为 0，且没有改动现有 `GET /api/v1/papers` 与文件管理接口形状。
- [x] 4.2 按 README 运行 `D:\Tools\miniconda3\python.exe -m pytest --junitxml=test-reports/junit.xml`、`frontend/` 中 `npm test`、`npx tsc --noEmit` 和 `npm run build`；在隔离测试栈使用真实多页 PDF 与受控嵌入端点演示本人命中、跨用户隔离、无命中、故障与第 2 页出处，逐项记录退出码和实际结果。
