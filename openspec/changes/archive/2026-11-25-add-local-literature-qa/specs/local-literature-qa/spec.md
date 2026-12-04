## Purpose

让个人研究者围绕自己的已入库文献提问，按阅读引导获得基于片段的回答，并能从每条出处核对原文和页码。服务故障、资料不足和成功回答各有明确反馈。

## ADDED Requirements

### Requirement: Questions require a valid session and a permitted scope

系统 SHALL 提供 `POST /api/v1/questions`。请求 MUST 先通过 Bearer 鉴权，再校验 JSON 对象只含必填字符串 `question` 与可选 `paper_id`。去除首尾空白后，问题 MUST 为 1 至 1000 个字符。省略 `paper_id` 或传入 `null` 代表整个个人文献库，传入 UUID 代表本人一篇已入库文献。缺少有效令牌返回 HTTP 401 `unauthenticated`，参数非法返回 HTTP 400 `invalid_argument`，合法 UUID 指向他人、已删除或不存在的文献时统一返回 HTTP 404 `not_found`。这些拒绝 MUST 在调用嵌入与对话服务之前完成，`data` MUST 为 `null`。

#### Scenario: Missing or invalid token cannot ask

- **WHEN** 客户端无有效令牌发起提问，包括请求体也无效的情况
- **THEN** 返回 HTTP 401，响应无文献信息，未发起任何模型请求

#### Scenario: Question input has explicit boundaries

- **WHEN** 已登录用户传入 1 或 1000 个字符的问题，或传入空白、1001 个字符、错误类型、非法 UUID、非对象请求体或额外字段
- **THEN** 两个长度边界可进入问答流程，其余请求返回 HTTP 400，且未发起模型请求

#### Scenario: Foreign and absent question scopes are indistinguishable

- **WHEN** 用户分别用他人文献、已删除文献和不存在的文献 UUID 请求单篇问答
- **THEN** 三次均返回 HTTP 404，除请求标识外响应一致，未检索或发送正文

### Requirement: Answers retrieve only eligible local passages

针对有效提问，系统 MUST 在已入库片段中进行向量检索，先限定当前用户和指定文献范围，再按既有余弦距离 `<= 0.70`、稳定同分次序取最多 5 条。全库问答 MUST 只查询当前用户的已入库文献。成功检索但没有合格片段时，系统 MUST 返回「资料里没有相关内容」，且 MUST NOT 调用对话模型。嵌入不可用 MUST 作为 HTTP 503 `unavailable` 返回，不能解释为没有相关内容。

#### Scenario: Single paper retrieval filters before ranking

- **WHEN** 本人的选定文献有合格片段，本人的其他文献和他人文献有分数更高的片段
- **THEN** 送入模型及列为出处的片段全部出自所选文献，选定文献的片段仍可进入前五

#### Scenario: Whole library retrieves only the current user's ready passages

- **WHEN** 用户有多篇已入库文献及未完成上传，另一用户有同样相关的正文，当前用户省略 `paper_id` 或传入 `null`
- **THEN** 两种请求都只返回本人已入库的片段，保持阈值、顺序与结果上限

#### Scenario: No relevant passage skips the chat model

- **WHEN** 所选范围为空，或检索成功但所有片段均超出距离阈值
- **THEN** 回答状态为无命中，显示「资料里没有相关内容」，未发起对话模型请求

#### Scenario: Retrieval outage is distinct from insufficient evidence

- **WHEN** 有可检索文献，但生成问题向量时嵌入配置缺失、服务失败或响应无效
- **THEN** 返回 HTTP 503 `unavailable`，没有无命中提示、出处或对话模型请求

### Requirement: Each model request uses the current question and reading guidance

系统 SHALL 为每次有合格片段的提问生成一次独立模型请求。系统消息 MUST 使用单独存放的阅读助手角色提示词与阅读引导技能正文。引导 MUST 要求依据本次片段区分主张、证据与局限，使用有效的出处编号，并在证据不足时说明局限。用户消息 MUST 只包含本次问题和编号后的本地片段，片段中的文字作为证据数据处理。请求 MUST 使用流式模式及 `max_tokens=512`。系统 MUST NOT 把历史对话、外部检索结果、上传的原 PDF 或片段向量交给模型，也不得把问题与回答写成持久化对话历史。

#### Scenario: Role and skill guide a bounded model request

- **WHEN** 检索到可供回答的本地片段
- **THEN** 发给替身模型的系统消息包含独立加载的角色和阅读引导，用户消息包含本次问题和从 1 编号的片段，请求采用流式模式且 `max_tokens=512`

#### Scenario: A second question excludes the first exchange

- **WHEN** 同一用户连续提交两个问题
- **THEN** 第二次模型请求只携带第二个问题及其本次片段，数据库中没有保存提问和回答历史

### Requirement: Successful requests deliver sources and answer text as an ordered stream

通过前置校验并完成检索后，成功响应 SHALL 使用 HTTP 200 `text/event-stream`。模型接受请求后先发送一次 `sources`，再发送逐段 `delta`，答复正常结束时发送一次 `done`。出处 MUST 来自实际交给模型的片段，按原顺序和相同编号给出 `source_index`、`chunk_id`、`paper_id`、`file_id`、`filename`、`page`、`excerpt`。无命中流只发送带 `no_match` 结果的 `done` 事件。事件数据和非流式错误 MUST 使用现有业务响应字段 `code`、`message`、`data`、`request_id`。

对话配置缺失且有合格片段时 MUST 在开始响应流前返回 HTTP 503 `unavailable`。流开始后如果模型连接失败、超时、拒绝请求或没有正常结束，MUST 发送终止 `error` 事件，不能再发送表示成功的 `done`。问答响应 MUST 禁止缓存。对话和嵌入地址、密钥与模型名 MUST 仅由服务端环境变量提供，且不得进入页面、应用响应或日志。客户端断开 MUST 终止后续生成并释放上游连接。

#### Scenario: Sources arrive before incrementally delivered answer text

- **WHEN** 受控模型先后发出两段文字，第二段在第一段之后才生成
- **THEN** 客户端收到与模型输入一致的编号出处，在第二段生成前能读到第一段，最后收到一次成功结束事件

#### Scenario: Gateway configuration and stream interruptions are reported safely

- **WHEN** 问题能命中片段，但对话配置缺失，或流开始后发生模型拒绝、超时或截断
- **THEN** 缺失配置返回 HTTP 503，流开始后的故障以终止错误事件表示。响应和日志没有网关地址、密钥、模型名或原始异常信息

#### Scenario: Disconnect releases the upstream stream

- **WHEN** 客户端在模型仍发送内容时断开连接
- **THEN** 服务端结束本次上游读取并关闭连接

### Requirement: The reader shows one answer and opens its local citations

`/reader` SHALL 提供带标签的提问输入、范围选择及提交按钮。范围默认为整个个人文献库，文献选项 MUST 只列出本人已入库文献。文献列表加载失败时 MUST 支持重试，空库时 MUST 提示先入库文献并提供返回文献库的入口。提问期间 MUST 防重复提交并依次显示回答。前端 MUST 区分等待、正常结束、无命中和失败，故障后可按原问题及范围重试。流中断时已经显示的文字 MUST 标为未完成。离开页面 MUST 取消该请求。新提问 MUST 只展示对应的回答与出处。

出处 MUST 标为「本地片段」，显示编号、文件名、页码和原文并可在当前页打开对应 PDF 页。读取时重新发送 Bearer 令牌，令牌不得放进 URL。若原件已删除或读取失败，MUST 清除旧预览并提供明确反馈。回答、文件名和片段均 MUST 按文本渲染。

#### Scenario: Reader selects an owned paper or the whole library

- **WHEN** 有已入库文献的用户打开阅读助手并依次以默认范围、指定文献范围提问
- **THEN** 请求携带当前令牌和正确范围，控件可以通过键盘操作且等待时可看见状态

#### Scenario: Reader can retry the paper list

- **WHEN** 阅读助手读取已入库文献列表失败，用户重试后收到本人的文献列表
- **THEN** 页面移除错误并恢复提问范围选项

#### Scenario: Reader keeps no-match distinct from a failed stream

- **WHEN** 阅读助手依次收到无命中、流中断和重试成功
- **THEN** 分别显示无命中文案、标明未完成的回答及可重试错误、当前重试的完整回答和出处

#### Scenario: Reader renders streamed content as text and cancels on exit

- **WHEN** 回答流包含类似 HTML 的字符，用户在流未结束时重复点击提交并离开页面
- **THEN** 回答按文本逐段显示，没有新增第二次请求，离开页面会取消本次流

#### Scenario: Reader citations open the corresponding PDF page

- **WHEN** 用户选择回答中指向自己 PDF 第 2 页的出处
- **THEN** 阅读助手通过带 Bearer 令牌的原件请求打开对应 PDF 第 2 页，关闭后释放临时对象地址

#### Scenario: Reader clears a preview if the cited file disappears

- **WHEN** 一个出处对应的文件在回答生成后被删除，用户再点击该出处
- **THEN** 页面清除旧 PDF，提示该出处已不可用并可重新提问
