## 1. Personal configuration storage

- [x] 1.1 新增可回滚迁移，为 `agents` 和 `skills` 补充个人归属、名称及范围字段，建立技能和文献的绑定表与约束，更新 `docs/data-dictionary.md`。用隔离数据库验证同账号绑定、跨账号约束、文献删除级联，以及升级、重复升级、降级、再次升级时已有文献和 `004` 模板仍可用。
- [x] 1.2 在迁移与注册事务中分别创建现有用户、新用户的个人初始配置。用 `Users edit their independently provisioned defaults` 覆盖既有账号回填、新账号创建、不同用户编辑隔离及删除后不会重建，确认初始配置沿用现有提示词和全库范围。

## 2. Management API

- [x] 2.1 实现 `/api/v1/skills` 的列表、新建、详情、编辑和删除，加上提示词校验、禁止缓存和授权规则。用 `Configuration access does not reveal another account` 和 `Configuration inputs are validated and rendered as text` 验证无令牌、跨账号读取和写入、合法文本及字段边界。
- [x] 2.2 实现 `/api/v1/agents` 的列表、新建、详情、编辑和删除。事务内验证两类绑定并保存顺序、范围及角色。用 `Agent binds skills and a specific collection of papers`、`Invalid bindings do not overwrite a saved configuration` 和 `Deletion respects skill and paper dependencies` 核对绑定替换、失败回滚、Skill 被占用时返回 HTTP 409、删除 Agent 后保留文献与 Skill。将两组接口登记到 `.cursor/rules/3-security.mdc`，补充授权、响应和错误说明。

## 3. Agent-scoped question answering

- [x] 3.1 扩展问答入口校验 `agent_id` 与兼容的 `paper_id`，读取当前用户的 Agent 配置快照，处理已删除与越权的请求。用 `Missing or invalid token cannot ask`、`Question input has explicit boundaries`、`Foreign and absent question scopes are indistinguishable` 和 `Legacy question requests resolve the personal default` 验证认证顺序、默认解析、旧参数只缩小范围及拒绝时无网关调用。
- [x] 3.2 将 Agent 的文献集合传入向量查询，在排序前与已入库条件和本人范围相交。用 `Single paper retrieval filters before ranking`、`Bound collection retrieval excludes higher ranked papers`、`Whole library retrieves only the current user's ready passages`、`No relevant passage skips the chat model`、`Retrieval outage is distinct from insufficient evidence` 检查单篇、多篇、动态全库、空范围、越权反例和故障区分。复跑文献库检索与 PDF 删除回归。
- [x] 3.3 按绑定顺序组装固定证据规则、角色提示词和 Skill 提示词，复用原流式传输和出处。用受控模型覆盖 `Role and skill guide a bounded model request` 和 `A second question excludes the first exchange`，核对保存后再次提问使用新配置，并复跑分段送达、出处一致、流中断与取消原有验收。

## 4. Management and workspace UI

- [x] 4.1 增加 `/reader/manage` 与工作区导航。实现两类列表和编辑表单、Skill 顺序调整、范围选择、删除确认及失败恢复。以页面测试覆盖 `User creates and edits a personal reading configuration`、长文本按原样显示、取消删除、HTTP 409 可恢复、加载失败重试及未登录跳转。
- [x] 4.2 更新 `/reader`，按本人 Agent 显示允许范围，提交所选 `agent_id` 并以原选择重试。覆盖 `Reader selects a personal agent and displays its scope`、`Reader can retry the agent list`、无 Agent、空库、绑定已空及旧 Agent 已删除等状态，复跑现有流中断与 PDF 出处测试。
- [x] 4.3 修复工作区桌面滚动，保持侧栏底部用户名和登出可见。真实浏览器覆盖 `Long workspace content scrolls independently of the sidebar`，记录右栏滚动位置与侧栏位置，验证滚到底与回到顶部均可登出。另覆盖 `Narrow workspace keeps management controls reachable`、桌面 200% 缩放和键盘操作。

## 5. Documentation and acceptance

- [x] 5.1 更新 README 的助手管理、提问流程与接口说明，记录增量依赖顺序。运行 `openspec validate --strict --type change 2026-11-25-manage-reader-agents-and-skills`、后端 pytest、`npm test`、`npx tsc --noEmit` 和 `npm run build`，逐个比对增量规范场景与测试。
- [x] 5.2 在独立 Compose 测试栈用两个账号、合成多页 PDF 和受控网关验收。用网页创建并编辑 Agent 与 Skill，切换文献范围提问，核对网关实际收到的提示词及出处范围，删除绑定原件后复核空范围。记录桌面固定侧栏、窄屏表单、流式回答和 PDF 出处的实际结果。
