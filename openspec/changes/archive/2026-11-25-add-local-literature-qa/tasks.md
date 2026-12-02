## 1. Reading guidance and retrieval scope

- [x] 1.1 按数据迁移规则新增 `agents`、`skills` 两表及内置角色和技能，编写成对的 `up`、`down` 并登记迁移版本，添加业务层调用的读取入口，更新 `docs/data-dictionary.md`。用隔离数据库确认重复升级不重复写入、降级保留已有用户和文献数据、再升级恢复内置定义。
- [x] 1.2 扩展现有向量检索支持可选 `paper_id` 和空范围判断，复用嵌入校验、三个表的用户过滤、0.70 距离上限及前五排序。用受控向量先验证 `Single paper retrieval filters before ranking`、`Whole library retrieves only the current user's ready passages` 的数据库结果，再复跑 `GET /api/v1/search` 的正常、失败与边界用例。

## 2. Authenticated question stream

- [x] 2.1 注册 `POST /api/v1/questions` 并登记到 `.cursor/rules/3-security.mdc` 授权清单。先认证再校验请求及文献归属，统一拒绝不存在、已删除和他人文献。实现空范围、无相关片段与嵌入故障分支。在 `tests/failure/`、`tests/boundary/` 和 `tests/normal/` 覆盖 `Missing or invalid token cannot ask`、`Question input has explicit boundaries`、`Foreign and absent question scopes are indistinguishable`、`No relevant passage skips the chat model`、`Retrieval outage is distinct from insufficient evidence`，核对拒绝路径和无命中路径的模型调用次数。
- [x] 2.2 增加读取 `LLM_*` 的配置和 `backend/app/adapters/` 对话适配器，业务层按设计组装本次问题、内置角色、技能及编号原文。用受控模型捕获请求验证 `Role and skill guide a bounded model request`、`A second question excludes the first exchange`，并核对单篇、全库、他人和高排名范围外片段在实际模型请求与出处中的取舍。
- [x] 2.3 实现 `sources`、`delta`、`done`、`error` 事件、请求标识和禁止缓存的响应头，在 `.cursor/rules/2-backend.mdc` 登记成功流与统一 JSON 事件封装。使用受控网关覆盖 `Sources arrive before incrementally delivered answer text`、`Gateway configuration and stream interruptions are reported safely`、`Disconnect releases the upstream stream`。验证缺配置、拒绝、超时、断流、机密不进入响应和日志，以及取消后连接释放。

## 3. Reader interface and source navigation

- [x] 3.1 在 `ReaderPage` 加载本人的已入库文献，提供默认全库、指定单篇、空状态和列表重试。组件测试覆盖 `Reader selects an owned paper or the whole library`、`Reader can retry the paper list`，更新 `Reader empty state does not imply implemented chat` 的空库条件，并用 `Open either entry` 复核两入口的未登录跳转。保留 `Authentication forms remain clear after restyling` 和 `Open the root page` 的回归。
- [x] 3.2 用带 Bearer 的 `fetch` 消费问答流，处理分块 UTF-8、状态转换、重试快照、重复提交、路由离开和迟到事件。组件测试覆盖 `Reader keeps no-match distinct from a failed stream`、`Reader renders streamed content as text and cancels on exit`，核对两批回答不会串接、未完成文字有标记以及类似 HTML 的字符保留原样。
- [x] 3.3 展示服务端出处字段并通过现有已授权的原件 URL 和 `PdfPreview.initialPage` 打开对应页，复用对象地址释放和焦点恢复。组件测试覆盖 `Reader citations open the corresponding PDF page`、`Reader clears a preview if the cited file disappears`，核对带令牌请求、清除旧图与关闭时释放资源。

## 4. Documentation and acceptance

- [x] 4.1 更新 README 的本地问答、服务端配置和错误处理说明，按接口规则说明 JSON 前置错误与 SSE 事件差异。核对三份增量规格的全部 Scenario 与现有或新增测试对应，并运行 `openspec validate --strict --type change 2026-11-25-add-local-literature-qa`、README 中的 pytest、`npm test`、`npx tsc --noEmit` 和 `npm run build`。记录退出码以及空网关凭证时 `/health` 的结果。
- [x] 4.2 在隔离 Compose 测试栈使用受控嵌入和对话桩，按仓库规则在 `tests/` 放置驱动与桩，报告和样本写入 `tmp/`。用两个账号真实上传多页 PDF，验收全库、单篇、跨账号拒绝、无命中不调用模型、故障区分和真实 HTTP 分段到达。再用桌面及窄屏浏览器核对回答逐段显示、出处第 2 页和中断后的重试，记录实际结果。
