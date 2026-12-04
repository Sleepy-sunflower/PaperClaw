# paper-file-management Specification

## Purpose

让已登录用户在文献库管理自己上传的 PDF 原文件：查看文件及处理状态、预览和下载原件，并在不再需要时完整删除文件及其入库数据。文件管理覆盖尚在处理或处理失败的上传。

## Requirements

### Requirement: List uploaded PDF files with basic information

系统 SHALL 提供 `GET /api/v1/paper-files`，只返回当前 Bearer 令牌所属用户已接受的上传文件。每项 MUST 含稳定的文件标识、文件名、原文件大小（字节）、上传时间、处理状态和页数；页数尚未取得或 PDF 无法解析时 MUST 为 `null`。状态 MUST 为「待处理」「处理中」「已可检索」「失败」之一。列表 MUST 按上传时间从新到旧排列，时间相同时按文件标识稳定排序。响应 MUST NOT 含 PDF 字节、片段正文、向量或其他用户的文件名。文献库 MUST 展示这些信息，并在页数未知时显示「页数待确认」，文件名 MUST 作为文本显示。现有 `GET /api/v1/papers` 的返回范围和形状 MUST 保持不变。

#### Scenario: Library lists all upload states

- **WHEN** 已登录用户分别有待处理、处理中、已可检索和失败的上传并打开文献库
- **THEN** 文件列表显示四项及各自的文件名、大小、上传时间、状态和页数或「页数待确认」

#### Scenario: Empty file library

- **WHEN** 已登录用户没有上传文件并打开文献库
- **THEN** 文件列表为空，页面显示明确的空状态，不一直显示加载中

#### Scenario: File list stays private

- **WHEN** 用户 A 有上传文件，而用户 B 调用 `GET /api/v1/paper-files`
- **THEN** 用户 B 的响应不包含用户 A 的文件名、文件标识、原文件字节或片段正文

#### Scenario: Filename remains text

- **WHEN** 当前用户的文件名包含引号或 HTML 标签
- **THEN** 文献库原样显示这些字符，不执行其中的标记

### Requirement: Preview and download the original PDF

系统 SHALL 提供 `GET /api/v1/paper-files/{file_id}/content`，仅向原文件所属用户返回上传时的 PDF 原始字节，状态为「待处理」「处理中」「已可检索」或「失败」时均可读取。成功响应 MUST 为 `application/pdf`，并阻止共享缓存保存私有文件。文献库 MUST 通过带当前 Bearer 令牌的请求取得字节，提供页面内预览和以原文件名下载的操作；令牌 MUST NOT 放进 URL、页面展示内容或下载文件名。预览或下载失败时 MUST 显示可重试的错误状态。

#### Scenario: Preview an uploaded PDF

- **WHEN** 已登录用户在文献库预览自己上传的 PDF
- **THEN** 页面内显示该 PDF 的原始内容，不暴露无需令牌即可从服务端读取该文件的地址

#### Scenario: Download preserves the original file

- **WHEN** 已登录用户下载自己上传的 PDF
- **THEN** 下载文件名与上传时保存的文件名相同，字节内容与上传时完全一致

#### Scenario: Content read stays private

- **WHEN** 用户 B 使用自己的令牌请求用户 A 的文件内容，随后请求一个不存在的文件标识
- **THEN** 两次响应均为 HTTP 404、`code` 为 `not_found`，响应结构一致，且不含用户 A 的文件名或 PDF 字节

### Requirement: Delete an upload and all derived data

系统 SHALL 提供 `DELETE /api/v1/paper-files/{file_id}`。文献库 MUST 在删除前提示这是永久删除；用户确认后才能发出请求。成功删除 MUST 同时移除该上传的原 PDF、任务，以及已生成的文献、片段和向量；列表 MUST 不再显示该文件，原文件读取、文献读取和任务读取 MUST 返回 `not_found`。用户随后再次上传相同 PDF MUST 得到新的任务。删除「待处理」或「处理中」的文件也 MUST 成功；删除响应返回后，处理进程 MUST NOT 再为该上传留下文献、片段、向量或任务。删除失败时页面 MUST 保留文件项并显示错误。

#### Scenario: Delete a ready file completely

- **WHEN** 当前用户确认删除一份已可检索的 PDF
- **THEN** 文件、任务、文献及其片段和向量不再存在，页面移除该项，相关读取返回 `not_found`

#### Scenario: Delete while processing

- **WHEN** 当前用户确认删除一份正在处理的 PDF，处理进程已领取该任务
- **THEN** 删除成功后文件与任务不可读取，处理进程结束当前工作后也不重新生成文献、片段或向量

#### Scenario: Delete a pending or failed upload

- **WHEN** 当前用户确认删除一份待处理或失败的 PDF
- **THEN** 原 PDF 与任务被移除，同一份 PDF 可以重新上传并得到新任务

#### Scenario: Cancel or fail a deletion

- **WHEN** 用户取消删除，或删除请求因网络或服务错误而失败
- **THEN** 页面保留该文件项；失败时显示发生了什么和可重试的下一步

### Requirement: Require authentication and hide other users' files

文件列表、原文件读取和删除 MUST 带有效的 Bearer 令牌。无令牌或令牌无效时 MUST 返回 HTTP 401 和 `unauthenticated`，且不泄露文件信息。`file_id` MUST 先通过 UUID 格式校验；格式不正确时 MUST 返回 HTTP 400 和 `invalid_argument`。他人的文件与不存在的文件在读取和删除时 MUST 返回相同的 HTTP 404、`not_found` 响应，不泄露文件是否存在。成功或错误的 JSON 响应 MUST 遵守现有 `code`、`message`、`data`、`request_id` 结构；成功的 PDF 字节响应除外。

#### Scenario: Missing token cannot manage files

- **WHEN** 客户端不带令牌分别列出文件、读取原文件和删除文件
- **THEN** 三次请求均为 HTTP 401、`code` 为 `unauthenticated`，不包含文件名或 PDF 字节，数据库内容不变

#### Scenario: Another user cannot delete a file

- **WHEN** 用户 B 尝试删除用户 A 的文件，并以同一令牌删除一个不存在的文件标识
- **THEN** 两次响应均为 HTTP 404、`code` 为 `not_found` 且响应结构一致，用户 A 的文件及入库数据保持不变

#### Scenario: Invalid file identifier is rejected

- **WHEN** 已登录用户读取或删除格式不正确的 `file_id`
- **THEN** 请求为 HTTP 400、`code` 为 `invalid_argument`，不读取或删除任何文件
