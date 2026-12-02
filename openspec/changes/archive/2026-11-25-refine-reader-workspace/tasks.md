## 1. Reader navigation and shared state

- [x] 1.1 给 `/reader`、`/reader/manage` 添加共享阅读助手布局，接入「提问」「助手管理」页签，主导航只保留「文献库」「阅读助手」。以路由测试覆盖 `Navigate between authenticated pages`、`Reader tabs follow their existing URLs` 和 `Unauthenticated visitor sees only authentication`，核对独立地址、当前标记、键盘操作和前进后退。
- [x] 1.2 将提问草稿、选中 Agent 和轮次状态的生命周期放到共享工作区。切回提问时重新加载 Agent 和文献。覆盖 `Returning from management preserves the draft and refreshes the agent` 和 `Reader can retry the agent list`，验证保留原选择、删除后的回退、加载失败与迟到响应。

## 2. Agent editor placement

- [x] 2.1 将 Agent 编辑表单放到对应条目下方，把 Skill 编辑留在其所属区域。让表单占满列表可用宽度并适配窄屏，复用保存、取消和错误反馈。用组件测试覆盖 `The chosen agent expands above the skill list` 的位置、切换及焦点，浏览器覆盖 `The agent editor uses the available width` 的桌面和 320 CSS 像素布局。

## 3. Conversation and citations

- [x] 3.1 将现有单条答复状态改为按轮次维护问题、Agent 快照、回复、状态与出处。复用流式接口，实现右侧问题、左侧回复及轮内重试。覆盖 `Consecutive turns keep their messages and sources separate`、`Reader keeps no-match distinct from a failed stream` 和 `Reader renders streamed content as text and cancels on exit`，验证页签切换、退出取消、重复提交及迟到事件。
- [x] 3.2 实现底部输入区与靠右的 Agent 和发送控件，统一点击和 Enter 提交，支持 Shift+Enter 换行和输入法候选确认。用 `Reader selects a personal agent and displays its scope` 与 `Enter sends once and composition remains safe` 验证表单和请求，再用真实浏览器验证 `The composer remains reachable in a long conversation`、窄屏输入与滚动位置。
- [x] 3.3 将资料放在各自回复下方，支持原文片段展开、收起，并保留授权 PDF 跳页。覆盖 `Citation opens and collapses its own excerpt`、`Reader citations open the corresponding PDF page` 和 `Reader clears a preview if the cited file disappears`，核对跨轮编号、键盘展开、片段展开不发请求、PDF 页码与临时地址释放。

## 4. Validation and documentation

- [x] 4.1 更新 README 的阅读助手操作说明和规范依赖顺序。运行 `openspec validate --strict --type change 2026-11-25-refine-reader-workspace`、`npm test`、`npx tsc --noEmit` 和 `npm run build`，核对每个变更场景的验收方式。
- [x] 4.2 用隔离 Compose 栈、合成 PDF 和受控网关做浏览器验收。验证修改 Agent 后切回并发送原草稿、多轮逐段显示、出处展开收起以及 PDF 第 2 页。记录桌面固定侧栏与右侧滚动，并覆盖 `Long workspace content scrolls independently of the sidebar` 和 `Narrow workspace keeps management controls reachable`。
