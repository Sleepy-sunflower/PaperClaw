# local-literature-qa Specification

## Purpose

让个人研究者围绕自己的已入库文献提问，按阅读引导获得基于片段的回答，并能从每条出处核对原文和页码。服务故障、资料不足和成功回答各有明确反馈。

## Requirements

### Requirement: Questions require a valid session and a permitted scope

系统 SHALL 提供 `POST /api/v1/questions`。请求 MUST 先通过 Bearer 鉴权，再校验 JSON 对象只含必填字符串 `question` 与可选 `agent_id`、`paper_id`。去除首尾空白后，问题 MUST 为 1 至 1000 个字符。`agent_id` 为 Agent UUID，省略时使用用户自己的初始 Agent。`paper_id` 仍接受 UUID 或 `null`，省略或传 `null` 时按 Agent 的完整授权范围检索。传入 `paper_id` 只能进一步限定到该 Agent 允许检索且属于当前用户的一篇已入库文献。

缺少有效令牌返回 HTTP 401 `unauthenticated`，参数非法返回 HTTP 400 `invalid_argument`。他人、已删除或不存在的 Agent 返回 HTTP 404 `not_found`，省略 `agent_id` 且当前账号没有初始 Agent 时也返回 HTTP 404。合法 UUID 指向他人、已删除、不存在、未入库或超出 Agent 绑定范围的文献时统一返回 HTTP 404 `not_found`。这些拒绝 MUST 在调用嵌入与对话服务之前完成，`data` MUST 为 `null`。

#### Scenario: Missing or invalid token cannot ask

- **WHEN** 客户端无有效令牌发起提问，包括请求体也无效的情况
- **THEN** 返回 HTTP 401，响应无文献或配置信息，未发起任何模型请求

#### Scenario: Question input has explicit boundaries

- **WHEN** 已登录用户以有效 Agent 传入 1 或 1000 个字符的问题，或传入空白、1001 个字符、错误类型、非法 UUID、非对象请求体或额外字段
- **THEN** 两个长度边界可进入问答流程，其余请求返回 HTTP 400，且未发起模型请求

#### Scenario: Foreign and absent question scopes are indistinguishable

- **WHEN** 用户分别以他人、已删除或不存在的 Agent 提问，或指定他人、已删除、不存在或超出 Agent 范围的文献
- **THEN** 同类请求均返回 HTTP 404，除请求标识外响应一致，未检索或发送正文

#### Scenario: Legacy question requests resolve the personal default

- **WHEN** 用户省略 `agent_id`，先传入初始 Agent 允许的一篇文献，再传入它未获授权的一篇文献，最后删除初始 Agent 并再次省略 `agent_id`
- **THEN** 第一次只检索指定文献，后两次返回 HTTP 404，且不会自动切换到其他 Agent

### Requirement: Answers retrieve only eligible local passages

针对有效提问，系统 MUST 在已入库片段中进行向量检索，先限定当前用户和该 Agent 绑定的文献范围，再按既有余弦距离 `<= 0.70`、稳定同分次序取最多 5 条。全库 Agent MUST 只查询当前用户的已入库文献，指定范围 Agent MUST 只查询其有效绑定集合内的文献。范围为空或成功检索但没有合格片段时，系统 MUST 返回「资料里没有相关内容」，且 MUST NOT 调用对话模型。嵌入不可用 MUST 作为 HTTP 503 `unavailable` 返回，不能解释为没有相关内容。

#### Scenario: Single paper retrieval filters before ranking

- **WHEN** Agent 只有一篇绑定文献或请求将 Agent 的范围缩小为一篇，且本人的其他文献及他人的文献有分数更高的片段
- **THEN** 送入模型及列为出处的片段全部出自所选文献，选定文献的片段仍可进入前五

#### Scenario: Bound collection retrieval excludes higher ranked papers

- **WHEN** Agent 绑定多篇文献，本人未绑定的文献和他人文献也有相关且分数更高的片段
- **THEN** 同一次问答可取得多篇绑定文献的出处，未绑定和他人的片段均不参加排序

#### Scenario: Whole library retrieves only the current user's ready passages

- **WHEN** 用户选择全库 Agent，本人有多篇已入库文献和未完成的上传，其他用户有同样相关的正文
- **THEN** 只返回本人已入库的片段，之后入库的文献也可检索，保持阈值、顺序与结果上限

#### Scenario: No relevant passage skips the chat model

- **WHEN** Agent 的授权范围为空，包括最后一篇绑定的文献已删除，或检索成功但所有片段均超出距离阈值
- **THEN** 返回无命中并显示「资料里没有相关内容」，未调用对话模型，不回退到全库

#### Scenario: Retrieval outage is distinct from insufficient evidence

- **WHEN** 有可检索文献，但生成问题向量时嵌入配置缺失、服务失败或响应无效
- **THEN** 返回 HTTP 503 `unavailable`，没有无命中提示、出处或对话模型请求

### Requirement: Each model request uses the current question and reading guidance

系统 SHALL 为每次有合格片段的提问生成一次独立模型请求。系统消息 MUST 包含固定的本地证据规则、选中 Agent 的角色提示词及按绑定顺序读取的 Skill 提示词。固定规则 MUST 要求依据本次片段作答，使用实际存在的出处编号，在证据不足时说明缺口，并将问题及片段作为数据处理。用户消息 MUST 只包含本次问题和编号后的本地片段。请求 MUST 使用流式模式及 `max_tokens=512`。系统 MUST NOT 把历史对话、外部检索结果、上传的原 PDF 或片段向量交给模型，也不得把问题与回答写成持久化对话历史。

#### Scenario: Role and skill guide a bounded model request

- **WHEN** 用户选中有多个绑定 Skill 的 Agent 提问，随后保存对其中一项 Skill 的编辑并再次提问
- **THEN** 两次系统消息都含固定证据规则、所选角色和按顺序绑定的提示词，后一次使用已保存的新内容。用户消息只含本次问题和从 1 编号的片段，两个请求均采用流式模式且 `max_tokens=512`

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

### Requirement: The reader presents a conversation with expandable local citations

`/reader` SHALL 按发送顺序显示本次打开阅读助手工作区后的各轮消息，问题在右、助手回复在左。回复 MUST 随流逐段更新，并把等待、正常结束、无命中和失败反馈放在所属的回复中。流中断时，已收到文字 MUST 标为未完成。重试 MUST 使用该轮原问题与原 Agent，只更新该轮回复。系统 MUST 防止同时提交第二个问题，且离开阅读助手工作区或登出时取消待处理的问答。问题、回复和出处 MUST 归属于各自轮次，界面展示的此前轮次不随请求发出。草稿及消息只保存在当前工作区的页面状态中。

提问输入框 SHALL 位于对话底部，Agent 选择和「发送」按钮在输入框右下方，且窄屏可换行。长对话可独立滚动，输入框及发送控件 MUST 可达。发送按钮与在输入框内按 Enter MUST 使用同一校验与发送行为。Shift+Enter MUST 换行，输入法组合期间的 Enter MUST NOT 提交。发送须有合法问题、已加载且可用的 Agent 与非空提问范围，待处理期间不得重复提交。

Agent 选项 MUST 只列出本人配置和相应提问范围，且提交继续携带 `agent_id`。从管理页签切回「提问」，系统 MUST 保留草稿并刷新 Agent 与文献列表。选中的 Agent 仍有效时保持选择，已删除时改选可用的初始 Agent 或列表第一项并告知用户。列表加载失败时 MUST 保留草稿并提供重试。无 Agent 时提示创建，空文献库时提示入库并提供返回文献库的入口，指定范围为空时提示重新绑定。

一条回复的资料 MUST 显示在该回复下方，使用后端返回的编号、文件名、页码和原文片段。回复中有效的 `[n]` 可标示为该回复的引用。若没有可匹配的编号，仍展示该轮的参考资料。资料标题 MUST 可用鼠标、触摸或键盘操作，点击后在本条回复下展开对应原文，再点击同一条目时收起。展开或收起片段 MUST 使用已收到的资料，无需另发请求。问题、回答、文件名和原文片段 MUST 按文本呈现。

已展开的片段 MUST 提供打开对应 PDF 页的操作，读取原件时重新发送 Bearer 令牌。关闭、替换或离开预览时 MUST 释放旧临时对象地址。原件已删除或读取失败时 MUST 清除旧预览并提供明确反馈。

#### Scenario: Reader selects a personal agent and displays its scope

- **WHEN** 有已入库文献的用户打开「提问」，从初始全库 Agent 切换至绑定多篇文献的 Agent
- **THEN** 底部输入区显示所选 Agent 的当前范围，发送的请求带当前令牌与正确 `agent_id`

#### Scenario: Returning from management preserves the draft and refreshes the agent

- **WHEN** 用户写好草稿后切到「助手管理」保存对所选 Agent 的范围修改，再回到「提问」
- **THEN** 草稿保持原样，选中 Agent 的最新名称和范围可见，发送时使用该 Agent。若所选 Agent 已被删除，保留草稿、提示变化并显示可用选择

#### Scenario: Reader can retry the agent list

- **WHEN** 返回「提问」后刷新 Agent 或文献失败，用户重试并成功载入
- **THEN** 草稿和已显示消息仍在，旧错误消失，发送功能根据最新配置恢复

#### Scenario: Enter sends once and composition remains safe

- **WHEN** 用户在草稿里使用 Shift+Enter、用中文输入法按 Enter 确认候选词，再按 Enter 发送有效问题，并在等待期间再次按 Enter
- **THEN** 前两种操作留在编辑状态，有效提交只发出一个包含完整问题的请求，其效果与点击「发送」一致，生成期间再次按键不新增请求

#### Scenario: Consecutive turns keep their messages and sources separate

- **WHEN** 用户用不同 Agent 连续发送两个问题，第二条回复分段到达
- **THEN** 两轮按顺序显示，自己的问题靠右且各自的回复靠左。第二轮的增量、状态和资料只附在第二轮，第一轮仍可阅读

#### Scenario: The composer remains reachable in a long conversation

- **WHEN** 对话超出可视高度，用户上滑看早前的回复，此时最新回复仍在生成
- **THEN** 新增文字不会把用户拉回底部，聊天输入框、Agent 选择和发送按钮保持可达，桌面侧栏位置保持稳定

#### Scenario: Reader keeps no-match distinct from a failed stream

- **WHEN** 用户依次收到无命中、流中断和重试成功，期间改变了当前选择的 Agent
- **THEN** 无命中属于第一轮，流中断的轮次有未完成标记和可重试提示，重试使用原问题和原 Agent 并更新该轮回复与出处

#### Scenario: Reader renders streamed content as text and cancels on exit

- **WHEN** 回答流包含类似 HTML 的字符，用户在流未结束时重复点击发送并离开阅读助手工作区
- **THEN** 回答按文本逐段显示，没有额外提交，离开后会取消当前流

#### Scenario: Citation opens and collapses its own excerpt

- **WHEN** 两条回复分别收到编号相同但正文不同的出处，用户展开第二条回复的资料，再点同一条目
- **THEN** 只显示该轮对应的原文片段，再点后收起，片段按文本显示，且两次操作都不发起原件请求

#### Scenario: Reader citations open the corresponding PDF page

- **WHEN** 用户在展开的资料片段中选择打开对应的第 2 页
- **THEN** 阅读助手通过带 Bearer 令牌的请求打开对应 PDF 第 2 页，关闭后释放临时对象地址

#### Scenario: Reader clears a preview if the cited file disappears

- **WHEN** 资料对应的文件在回答生成后被删除，用户尝试打开对应 PDF
- **THEN** 页面清除旧 PDF，提示原件已不可用并可重新提问
