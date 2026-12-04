## Context

见 `proposal.md` 的 Why 与 `specs/paper-file-management/spec.md`。上传由 `POST /api/v1/papers` 写入 `ingest_tasks`，原 PDF 在 `pdf bytea` 中；处理进程领取任务后在内存中抽字和调用嵌入接口，成功时事务写入 `papers`、`chunks` 并更新任务。现有 `GET /api/v1/papers` 只返回已可检索文件的标识与文件名。前端通过 localStorage 中的令牌为 API 请求加 Bearer 头。

## Goals / Non-Goals

**Goals:**

- 以一次上传任务作为文件管理的稳定标识，覆盖四种处理状态；不改变现有上传和已可检索文献接口。
- 删除与处理进程的最终写入互斥，确保删除响应之后不会重新出现该文献。
- 让页面在预览和下载时仍使用现有 Bearer 认证方式。

**Non-Goals:**

- 不做范围请求、服务器端 PDF 转图、全文检索、重试、批量删除或回收站。
- 不要求立即中断已经发出的嵌入 HTTP 请求；删除后其结果必须被丢弃，且不能写回数据库。

## Decisions

### 文件以 `ingest_tasks.id` 标识

新增 `GET /api/v1/paper-files`、`GET /api/v1/paper-files/{file_id}/content` 和 `DELETE /api/v1/paper-files/{file_id}`。`file_id` 是上传返回的 `task_id`。列表查询只选当前 `user_id` 的任务，返回 `id`、`filename`、`octet_length(pdf)` 作为 `size_bytes`、`page_count`、`created_at` 和 `status`；排序用 `created_at DESC, id DESC`。单文件读取与删除先校验 UUID，再按 `id` 和 `user_id` 查找。替代方案是扩展 `GET /api/v1/papers`，但待处理和失败的上传没有 `papers` 行，并会改变现有接口的范围。

### 页数在处理进程抽取时记录

新增迁移 `003_paper_file_page_count`，只给 `ingest_tasks` 加可空的 `page_count integer`。处理进程打开 PDF 时读取实际页数并写入该字段，再按现有逻辑抽取非空页。读取页数失败时保留 `null`。迁移不改写旧行，旧上传的页数显示「页数待确认」；重新上传的新文件在抽取后显示页数。替代方案是在每次列出文件时解析全部 PDF，会使列表耗时随文件数和大小增长；在上传请求中解析则会拖慢异步上传。

### 原文件使用认证后的字节响应

读取接口按 `user_id` 查询原始 `pdf`，成功时返回 `application/pdf` 和原字节，并设置 `Cache-Control: private, no-store`、`X-Content-Type-Options: nosniff`。错误仍用统一 JSON 响应。前端用带 Bearer 头的 `fetch` 读取 `Blob`，预览时生成临时对象地址，交给 PDF.js 在页面内绘制并支持翻页；下载时用带原文件名的临时链接，完成或关闭后撤销对象地址。这样令牌不进入 URL；替代的直接文件链接无法附加现有 Bearer 头。内置浏览器未显示原生 PDF iframe，因此页面内绘制不依赖浏览器的 PDF 插件。

在 `.cursor/rules/3-security.mdc` 的授权清单登记三个新接口及其 Bearer 条件，并在 `.cursor/rules/2-backend.mdc` 为成功的 PDF 字节响应注明统一 JSON 结构的例外；错误仍保持统一结构。

### 删除与最终写入共用任务行锁

删除事务先以 `id` 和 `user_id` 锁定 `ingest_tasks` 行；找到后先删除任务行，再删除它关联的 `chunks` 和 `papers`，最后提交。最终入库事务在任何 `papers` 或 `chunks` 写入前，也先锁定同一任务行并确认它仍存在。两者按同一行串行执行：写入先完成时，删除随后清掉所有结果；删除先完成时，写入发现任务已不存在并放弃。处理进程在每次嵌入调用前检查任务是否仍存在，减少删除后的无用工作；已经发出的调用可自然结束，但结果不得入库。领取任务与删除并发时，任务行锁和存在性检查同样保证最终结果。替代方案是新增「取消中」状态并延迟删除，需要保留文件和任务直至处理结束，不符合确认后立即不可访问的行为。

现有任务日志更新与失败状态更新在行已删除时成为无操作。删除正在轮询的文件时，前端取消对应轮询并忽略其旧响应，避免把预期的 `404` 当作网络故障。删除成功后刷新文件列表；失败则保留当前项。

## Risks / Trade-offs

- [旧文件页数为空] → 页面明确显示「页数待确认」，不猜测 `chunks` 的最大页码；后续若需要可单独做旧数据补录。
- [预览一次把最多 20MB PDF 放入浏览器内存] → 沿用现有上传上限，关闭预览时撤销对象地址；大文件流式预览留待后续。
- [删除与最终写入竞争] → 在独立测试库里用同步点覆盖两种锁顺序，并断言删除后 `ingest_tasks`、`papers`、`chunks` 都无残留。
- [已下载到用户设备的副本] → 删除只清理服务端数据；页面确认文案明确这一范围。

## Migration Plan

1. 在迁移运行器加入 `003_paper_file_page_count`，向前迁移只新增可空列；同步 `docs/data-dictionary.md`。部署顺序沿用 Compose 的 `migrate` 先于 API 和处理进程。
2. 上线新 API、处理进程的并发保护以及文献库页面。旧上传与 `GET /api/v1/papers` 保持可用。
3. 回滚时先恢复旧版 API 与处理进程，再执行 `003` 的撤回脚本删除新列。旧有用户、文献、片段及 PDF 行保持不变；仅新列中已记录的页数会丢失。
