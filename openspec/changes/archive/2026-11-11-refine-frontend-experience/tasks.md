## 1. Visual foundation and shell

- [x] 1.1 新增 `frontend/src/styles.css` 并在 `main.tsx` 导入，建立设计文档中的颜色、字体、间距、控件和焦点样式；用生产构建验证样式进入产物，在浏览器确认普通文字对比度至少 4.5:1、操作焦点可见且没有外部字体请求。
- [x] 1.2 重排 `Shell.tsx` 为侧栏和主工作区，窄屏切到顶部导航，以可访问的当前页标记显示选中入口；在 `frontend/src/FrontendPresentation.test.tsx` 对应 `Navigate between authenticated pages`、`Unauthenticated visitor sees only authentication` 验证切换、导航、用户名、登出和未登录重定向，保留既有认证与登出失败断言。

## 2. Library sample

- [x] 2.1 重排 `LibraryPage.tsx` 的页头、上传面板和文件列表，清楚显示 PDF 与 20 MiB 限制，文件名突出、元数据对齐、四状态有文字标签且三项操作始终可发现；扩展 `LibraryFileManagement.test.tsx` 对应 `Scan a library containing all processing states`、`Long filename remains readable and inert`，验证恰好 200 字符的名称、原样文本与全部元数据，并保留原有场景断言。
- [x] 2.2 将最新上传任务改为常显当前状态与默认收起的原生任务详情，展开保留步骤和观察历史；调整 `LibraryPage.test.tsx` 中原有四个场景的语义查询，并为 `Collapsing task details keeps status live` 验证收起期间仍轮询、完成后仍可展开，不虚构中间状态或百分比。
- [x] 2.3 统一加载、空、错误与重试反馈，清理重试成功后的过期错误；在文件管理组件测试对应 `Loading and empty library have clear next steps`、`Failed list can recover visibly` 验证延迟响应、空数组、网络失败和重试恢复，确认错误可被辅助技术发现。
- [x] 2.4 增加上传提交锁和按文件标识记录的操作忙碌状态；对应 `Repeated action is blocked while its request is pending` 使用未完成 Promise 验证重复点击不新增请求、操作完成后恢复、预览或下载期间不同文件仍可独立操作，并保留删除期间忽略旧轮询的用例。
- [x] 2.5 在浏览器检查已完成的文献库样板，核对页头、上传入口、列表对齐、文字层级、四状态和长名称换行；将 1440×900 与 390×844 的样板截图及需要修正的问题记在 `tmp/frontend-review/`，处理明显遮挡或层次问题后再统一其余页面。

## 3. PDF reading and confirmation

- [x] 3.1 将预览调整为列表上方的页内阅读区，统一文件名、下载、关闭及翻页工具栏，保持画布比例与局部滚动；新增 `PdfPreview.test.tsx` 对应 `Read and turn pages of a real PDF` 的组件行为，以受控 PDF.js 文档验证页码、首页末页按钮和资源释放，真实画面部分由 5.2 验证；文件管理组件继续断言 Bearer 头、下载名与对象地址释放。
- [x] 3.2 处理预览读取、绘制失败及替换文件时的旧内容，提供对应重试与焦点返回；在预览和文件管理组件测试中对应 `Failed PDF preview offers recovery` 覆盖网络失败、绘制失败、成功重试和替换，不让上一份文件继续冒充本次结果。
- [x] 3.3 将永久删除确认改为原生模态确认框，设置可访问名称、取消初始焦点、焦点恢复和请求中防重复；对应 `Cancel deletion using the keyboard`、`Delete failure retains a usable confirmation` 在组件测试验证不误删、失败保留、可重试与成功后焦点目标，并在真实浏览器验证 Tab 约束、Escape 取消及焦点返回，替身测试不替代浏览器结论。

## 4. Remaining pages and responsive behavior

- [x] 4.1 将同一字体、表单与反馈样式应用到 `LoginPage.tsx`，保留同时可达的注册和登录表单及规则说明；扩展 `App.test.tsx` 对应 `Authentication forms remain clear after restyling` 验证输入标签、各自的提交中和错误状态，复跑既有登录、注册网络失败和登出失败用例。
- [x] 4.2 统一 `ReaderPage.tsx` 的页头、空状态和错误提示，说明功能尚未开放并提供回文献库路径；对应 `Reader empty state does not imply implemented chat` 验证返回入口、无提问表单、假回答或假数据。
- [x] 4.3 完成导航、文件行、表单、预览工具栏与确认框的响应式样式；在展示组件测试对应 `Narrow viewport retains all library actions`、`Desktop zoom retains navigation and controls` 验证空间变化后主要控件仍存在且可通过语义名称访问，并以 5.2 的真实浏览器检查确定无横向溢出和覆盖，不用 jsdom 结果证明 CSS 排版。

## 5. Documentation and acceptance

- [x] 5.1 更新 README 的界面、任务详情展开和预览操作说明，在 `docs/当前骨架说明.md` 开头标明历史骨架范围并指向当前 README；逐项对照本变更两个规格，确认接口和字段未变、数据字典无需新增，运行 `openspec validate --strict --type change 2026-11-11-refine-frontend-experience` 退出码为 0。
- [x] 5.2 在仅含测试数据的环境用真实浏览器覆盖 1440×900、390×844、320×720 和桌面 200% 放大：检查登录、两页导航、空与四状态列表、长名称、失败重试、删除确认键盘流程；使用至少两页的真实 PDF 验证画面、翻页、关闭与窄屏比例。将截图和逐场景结论保存到 `tmp/frontend-review/`，浏览器不可用或画面未验证时此项保持未完成。
- [x] 5.3 按两个规格核对新增及修改场景与测试名称的映射；运行 `frontend/` 中 `npm test`、`npx tsc --noEmit`、`npm run build`，用 Prettier 检查变动的前端文件，均记录退出码 0；保留安全、对象地址清理、失败重试、跳过中间状态和处理中删除回归，不删除失败用例或弱化断言。
- [x] 5.4 按 README 在根目录运行 `D:\Tools\miniconda3\python.exe -m pytest --junitxml=test-reports/junit.xml`，依次运行真实上传、持久化查看及 PDF 文件管理三个端到端脚本，确认退出码为 0；在本地验收记录中汇总测试、截图路径与 `GET /health` 结果，涉及提交时另按 `commit-check` 生成提交检查报告。
