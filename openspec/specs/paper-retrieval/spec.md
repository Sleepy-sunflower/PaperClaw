# paper-retrieval Specification

## Purpose

让已登录的个人研究者只在自己的已入库 PDF 正文中检索，并让每条结果携带可以核对的原文、文件和页码。关键词与向量检索共用同一出处边界，结果可在文献库中回到原 PDF 的对应页。

## Requirements

### Requirement: Search only the current user's ready passages

系统 SHALL 提供 `GET /api/v1/search`，接受查询参数 `q` 和可选的 `mode`。请求 MUST 带有效的 Bearer 令牌；省略 `mode` 时 MUST 与 `mode=vector` 等价，另一个有效值为 `keyword`。系统 MUST 只检索当前令牌所属用户已处于「已可检索」状态的正文片段，MUST NOT 仅凭文件名命中，也 MUST NOT 在全用户结果上排序后再过滤用户。成功响应 MUST 使用现有 `code`、`message`、`data`、`request_id` 结构，`data` 为最多 5 条结果的数组；没有符合条件的片段时 MUST 为 `[]`。待处理、处理中、失败及已删除文件 MUST NOT 出现在结果中。

#### Scenario: Search reaches body text in a ready PDF

- **WHEN** 用户上传的 PDF 已可检索，文件名不含「光合作用」，正文某页包含「光合作用发生在叶绿体」，该用户检索「光合作用」
- **THEN** 结果包含该页的原文片段，且不依赖文件名含有查询词

#### Scenario: Pending failed and deleted files stay absent

- **WHEN** 当前用户有同词的待处理、处理中、失败、已可检索文件，并删除其中一份已可检索文件后再次检索
- **THEN** 结果只可能来自仍存在且已可检索的文件，不包含其余文件的标识、文件名或正文

#### Scenario: No matching passage returns an empty list

- **WHEN** 已登录用户用与自己的已可检索片段不相关的查询检索
- **THEN** 响应为 HTTP 200，`data` 为 `[]`，不把无命中当作接口错误

### Requirement: Vector search ranks relevant passages with a bound

`mode=vector` 或省略 `mode` 时，系统 MUST 使用与入库相同的嵌入配置生成查询向量，并按余弦距离从小到大排列；距离大于 0.70 的片段 MUST 被排除，最多返回 5 条。同距离时 MUST 使用稳定的次序。查询文本不必作为连续子串出现在原文中。每条向量命中 MUST 返回数值字段 `cosine_similarity`，其值由排序使用的距离按 `1 - distance` 得出。关键词命中 MUST 维持现有字段集合。嵌入配置缺失、嵌入请求失败或返回非 2048 维向量时 MUST 返回可辨认的服务错误，`data` 为 `null`，MUST NOT 静默改为关键词检索或把故障说成无命中；响应和日志 MUST NOT 暴露嵌入地址、密钥或模型名。

#### Scenario: Default and explicit vector modes agree

- **WHEN** 当前用户对同一批已可检索片段以相同 `q` 分别省略 `mode` 和传入 `mode=vector`
- **THEN** 两次使用相同的向量检索规则，返回相同顺序和相似度的结果

#### Scenario: Distance threshold and result limit apply

- **WHEN** 当前用户有至少 6 个候选片段，其中一些片段与查询向量的余弦距离大于 0.70
- **THEN** 结果按距离升序且最多 5 条，不包含距离大于 0.70 的片段

#### Scenario: Embedding failure is not an empty result

- **WHEN** 用户执行向量检索，而嵌入配置缺失、请求失败或返回错误维度
- **THEN** 请求返回非 200 的服务错误且 `data` 为 `null`，不返回 `[]`，响应不包含服务端配置值

#### Scenario: Vector similarity is derived from the ranking distance

- **WHEN** 同一段原文的向量命中使用余弦距离约 0.20，且关键词检索也命中该段原文
- **THEN** 向量结果中的 `cosine_similarity` 是约 0.80 的 JSON 数值，关键词结果保持原有字段，两个结果均携带同一原文及其出处

### Requirement: Keyword search matches literal terms in one passage

`mode=keyword` 时，系统 MUST 按空白拆分 `q`，同一个原文片段 MUST 包含全部查询词才可命中；不含空白的查询作为一个连续词。英文匹配 MUST 不区分大小写，中文不额外分词，`%`、`_`、反斜杠、引号与 HTML 标签 MUST 按字面查询。关键词检索 MUST NOT 调用嵌入接口、应用向量距离阈值或按语义距离排序。结果 MUST 按文献标识、页码和片段标识稳定排序，最多返回 5 条。

#### Scenario: All terms occur in one excerpt

- **WHEN** 一个片段同时包含「光合作用」和「叶绿体」，用户以 `mode=keyword` 查询「光合作用 叶绿体」
- **THEN** 该片段命中；两个词分别只出现在不同片段时，这两个片段均不命中

#### Scenario: Filename and semantic similarity do not create keyword hits

- **WHEN** 文件名包含「数学」而正文不含该词，或正文只包含语义接近但没有查询字面的说法
- **THEN** `mode=keyword` 不返回该文件的片段

#### Scenario: Literal special characters and English case are respected

- **WHEN** 当前用户的片段分别包含 `Newton`、`100%` 和带引号或 HTML 标签的文本
- **THEN** `newton`、`100%` 和对应特殊字符的关键词查询只匹配原文字面内容，不把查询当作通配符、标记或命令执行

#### Scenario: Keyword search survives embedding outage

- **WHEN** 已入库片段包含「数学」，而嵌入接口在本次检索期间不可用
- **THEN** `mode=keyword` 仍返回该片段，且本次请求不调用嵌入接口

### Requirement: Every hit preserves provenance and privacy

每条结果 MUST 含 `chunk_id`、`paper_id`、`file_id`、`filename`、从 1 起的 `page` 和来自已上传 PDF 正文的 `excerpt`；`file_id` MUST 可用于当前用户的原文件读取。结果 MUST NOT 含向量、PDF 字节、令牌、密钥或模型名。无令牌或令牌无效时 MUST 返回 HTTP 401、`code=unauthenticated`，`data=null`，不包含文件名、页码或正文。两个用户上传相同内容时，一方的两种检索方式 MUST NOT 返回另一方的文献、片段或文件标识。

#### Scenario: Hit points to the original PDF page

- **WHEN** 用户检索命中自己 PDF 第 2 页的一段原文
- **THEN** 该结果包含相应文献、原文件和片段标识、文件名、`page=2`，且 `excerpt` 与存储的原文片段一致

#### Scenario: Another user's identical text stays private

- **WHEN** 用户 A 和 B 都上传包含同一句话的 PDF，用户 A 分别做向量和关键词检索
- **THEN** 两次结果均只包含用户 A 的标识、文件名、页码和原文，不包含用户 B 的数据

#### Scenario: Missing or invalid token cannot search

- **WHEN** 客户端没有令牌或使用无效令牌调用 `GET /api/v1/search`
- **THEN** 响应为 HTTP 401、`code=unauthenticated` 且 `data=null`，不含任何文献信息

### Requirement: Invalid searches return no passage data

`q` 去除首尾空白后长度 MUST 在 1 至 200 个字符之间；缺失、空白或超过上限时，以及 `mode` 不是 `vector` 或 `keyword` 时，系统 MUST 返回 HTTP 400、`code=invalid_argument`、`data=null`，且不返回片段正文。输入校验 MUST 对两种检索方式一致。

#### Scenario: Query length boundaries

- **WHEN** 已登录用户分别提交 1 个字符、200 个字符、空白和 201 个字符的 `q`
- **THEN** 前两者进入所选检索方式，后两者返回 HTTP 400 且不含片段

#### Scenario: Unknown mode is rejected

- **WHEN** 已登录用户以 `mode=fuzzy` 提交查询
- **THEN** 响应为 HTTP 400、`code=invalid_argument`、`data=null`，且不调用嵌入接口

### Requirement: Library shows results and opens their source page

文献库 SHALL 提供带文字标签的查询输入与向量、关键词方式选择，默认选择向量检索。提交时 MUST 带当前 Bearer 令牌请求 `GET /api/v1/search`，并把加载、结果、空和错误分成明确状态；错误 MUST 写明发生了什么、可能原因和下一步，允许重试。每条已显示的结果 MUST 以文本显示文件名、页码和原文片段，并提供打开对应 PDF 页码的操作；打开原文件 MUST 沿用带 Bearer 令牌的读取方式，不能把令牌放进 URL。切换查询或方式后，旧响应 MUST NOT 覆盖新结果；文件已删除或原文件读取失败时 MUST 显示可恢复的错误，不能留下上一份 PDF 冒充成功结果。

文献库 SHALL 为两种检索方式提供带文字标签的「显示条数」控件，只可选择 1 至 5 的整数，首次进入文献库默认选择 3。客户端 MUST 按接口顺序显示最多所选条数，实际命中较少时显示全部命中。向量检索 SHALL 提供带文字标签的「显示余弦相似度」开关，首次进入文献库默认关闭。开启后每条已显示的向量结果 MUST 展示保留两位小数的余弦相似度，关闭时隐藏分数。关键词方式 MUST 隐藏开关及分数。调整条数或相似度开关时，客户端 MUST 使用当前结果即时更新展示，且不发起新检索。两项选择 MUST 在当前文献库页面内跨查询保留。

#### Scenario: Search result opens the cited page

- **WHEN** 已登录用户在 `/library` 检索到自己 PDF 第 2 页的片段，并选择查看原文
- **THEN** 页面内预览显示对应文件的第 2 页，文件名、页码和原文片段在结果中可读，原文件请求带 Bearer 令牌

#### Scenario: Empty and failed searches have distinct feedback

- **WHEN** 文献库检索先得到空数组，随后一次请求因网络或嵌入服务故障失败
- **THEN** 空结果显示没有找到相关本地片段，失败显示原因和重试入口，不把故障当作无命中或一直显示加载中

#### Scenario: A stale response cannot replace a newer query

- **WHEN** 用户先提交查询 A，尚未返回时改为查询 B，且 A 的响应晚于 B 到达
- **THEN** 页面只显示 B 的结果，关键词加粗和向量相似度均以 B 的方式及响应为准

#### Scenario: A removed source cannot be previewed as a hit

- **WHEN** 结果出现后，对应原文件已被删除，用户尝试查看原文
- **THEN** 页面显示可重试或重新检索的错误，不显示另一份或先前缓存的 PDF 为该出处

#### Scenario: Vector similarity visibility can be toggled

- **WHEN** 首次进入文献库后执行向量检索，依次打开和关闭相似度开关，再切换到关键词检索
- **THEN** 初次不显示分数，打开后显示当前可见命中的两位小数相似度，关闭后隐藏分数，关键词方式无开关和分数。切换开关不产生检索请求

#### Scenario: Result count defaults to three and can change locally

- **WHEN** 任一检索方式返回 5 条，用户先接受默认设置，再依次选择 1 条和 5 条
- **THEN** 依次显示接口原顺序的前 3 条、第 1 条和全部 5 条。控件接受 1 至 5 的整数，两次调整均不产生检索请求

#### Scenario: Display settings persist across searches on the same page

- **WHEN** 用户选择显示 5 条并开启相似度，再发起只返回 2 条的查询，中途切换至关键词后又切回向量
- **THEN** 条数选项仍为 5，只有 2 条时展示这 2 条；再次发起向量检索后，相似度仍为开启状态

### Requirement: Keyword excerpts emphasize matching terms

文献库 SHALL 在关键词检索结果的原文片段中加粗本次成功查询的所有命中位置。拆词和字面匹配 MUST 遵循关键词规则，包括按空白拆词、英文不区分大小写，以及字面处理通配符、引号、反斜杠和标签。重复命中 MUST 全部加粗，重叠命中 MUST 合并为连续的加粗范围。原文的内容、大小写和顺序 MUST 保留，原文和查询内容 MUST 作为数据处理。向量检索的原文片段 MUST 保持普通文本。

#### Scenario: Keyword excerpts bold every literal match

- **WHEN** 用户以关键词检索「newton 100%」，某片段同时包含「Newton 100%」和「NEWTON 1000」
- **THEN** 原文中的「Newton」「NEWTON」「100%」均加粗，「1000」保持普通文本，复制或读取片段时仍得到完整原文

#### Scenario: Special characters and overlapping matches preserve the excerpt

- **WHEN** 查询包含重叠的子串以及带标签、引号、反斜杠或正则元字符的词，原文包含这些字面词
- **THEN** 重叠的命中范围合并加粗，特殊字符保留原样，片段文字无重复或遗漏，也不会生成原文描述的 HTML 元素
