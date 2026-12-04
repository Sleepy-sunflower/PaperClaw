## ADDED Requirements

### Requirement: Keyword excerpts emphasize matching terms

文献库 SHALL 在关键词检索结果的原文片段中加粗本次成功查询的所有命中位置。拆词和字面匹配 MUST 遵循关键词规则，包括按空白拆词、英文不区分大小写，以及字面处理通配符、引号、反斜杠和标签。重复命中 MUST 全部加粗，重叠命中 MUST 合并为连续的加粗范围。原文的内容、大小写和顺序 MUST 保留，原文和查询内容 MUST 作为数据处理。向量检索的原文片段 MUST 保持普通文本。

#### Scenario: Keyword excerpts bold every literal match

- **WHEN** 用户以关键词检索「newton 100%」，某片段同时包含「Newton 100%」和「NEWTON 1000」
- **THEN** 原文中的「Newton」「NEWTON」「100%」均加粗，「1000」保持普通文本，复制或读取片段时仍得到完整原文

#### Scenario: Special characters and overlapping matches preserve the excerpt

- **WHEN** 查询包含重叠的子串以及带标签、引号、反斜杠或正则元字符的词，原文包含这些字面词
- **THEN** 重叠的命中范围合并加粗，特殊字符保留原样，片段文字无重复或遗漏，也不会生成原文描述的 HTML 元素

## MODIFIED Requirements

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
