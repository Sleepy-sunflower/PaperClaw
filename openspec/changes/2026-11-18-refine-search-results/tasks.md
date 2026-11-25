## 1. Vector score in the search response

- [x] 1.1 在 `backend/app/db/papers.py` 将向量查询已有的 `distance` 转为数值字段 `cosine_similarity`，沿用用户过滤、0.70 距离阈值、稳定排序和 5 条上限。扩展 `tests/normal/test_search.py` 验证 `Vector similarity is derived from the ranking distance`，用受控向量核对字段数值以及关键词字段集合，并复跑默认方式、距离阈值、用户隔离和嵌入故障用例。

## 2. Result presentation in the library

- [x] 2.1 在 `frontend/src/components/LibrarySearch.tsx` 保留成功响应所属的查询和检索方式，沿用旧响应保护。为关键词结果按字面定位并加粗命中，保留 React 文本渲染，合并重叠范围。在 `frontend/src/pages/LibrarySearch.test.tsx` 覆盖 `Keyword excerpts bold every literal match`、`Special characters and overlapping matches preserve the excerpt`，并更新 `A stale response cannot replace a newer query`，验证迟到响应不会改变结果所用的关键词或检索方式。
- [x] 2.2 在两种方式下提供带标签的「显示条数」选择控件，默认 3，可选 1 至 5。保留完整响应，按接口顺序渲染前 N 条。在组件测试中覆盖 `Result count defaults to three and can change locally`，验证两种方式的默认 3 条、改为 1 或 5 条、命中少于所选条数时的显示，并核对调整控件不新增请求。
- [x] 2.3 为向量检索加入默认关闭的「显示余弦相似度」开关，将有效数值显示为两位小数。在组件测试中覆盖 `Vector similarity visibility can be toggled`、`Display settings persist across searches on the same page`，核对切换开关不新增请求、关键词方式隐藏开关和分数、向量片段不加粗，以及回到向量方式时保留本页设置。

## 3. Documentation and acceptance

- [x] 3.1 更新 `README.md` 检索一节的显示设置和向量响应字段说明，核对场景与用例映射；运行 `openspec validate --strict --type change 2026-11-18-refine-search-results`、仓库 pytest、`frontend/` 下的 `npm test`、`npx tsc --noEmit` 与 `npm run build`，记录退出码。用测试文献在桌面及窄屏浏览器验证关键词加粗、相似度开关、条数调整及结果仍可打开对应 PDF 页。
