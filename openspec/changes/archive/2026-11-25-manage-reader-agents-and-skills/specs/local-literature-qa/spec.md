## MODIFIED Requirements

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

### Requirement: The reader shows one answer and opens its local citations

`/reader` SHALL 提供带标签的提问输入、Agent 选择及提交按钮，显示所选 Agent 的全库或指定文献范围，并提供助手管理入口。Agent 选项 MUST 只列出本人配置。首次打开时优先选择该用户的初始 Agent，若它已删除，页面可预选列表第一项并明确显示。提交 MUST 携带所选 `agent_id`，范围通过编辑 Agent 更改。列表加载失败时 MUST 支持重试。无 Agent 时 MUST 提示创建，空文献库时 MUST 提示入库并提供文献库入口，指定范围已空时 MUST 提示修正绑定。提问期间 MUST 防重复提交并依次显示回答。页面 MUST 区分等待、正常结束、无命中和失败，故障后可使用原问题与原 Agent 重试。流中断时已经显示的文字 MUST 标为未完成。离开页面 MUST 取消该请求。新提问 MUST 只展示对应的回答与出处。

出处 MUST 标为「本地片段」，显示编号、文件名、页码和原文并可在当前页打开对应 PDF 页。读取时重新发送 Bearer 令牌，令牌不得放进 URL。若原件已删除或读取失败，MUST 清除旧预览并提供明确反馈。回答、文件名和片段均 MUST 按文本渲染。

#### Scenario: Reader selects a personal agent and displays its scope

- **WHEN** 有已入库文献的用户打开阅读助手，从初始全库 Agent 切换至绑定多篇文献的 Agent 再提问
- **THEN** 显示所选 Agent 的范围，请求携带当前令牌与对应 `agent_id`，选择和提交可通过键盘完成

#### Scenario: Reader can retry the agent list

- **WHEN** 阅读助手读取 Agent 列表失败，用户重试后收到自己的 Agent 列表
- **THEN** 页面移除错误，恢复 Agent 选择与范围显示

#### Scenario: Reader keeps no-match distinct from a failed stream

- **WHEN** 阅读助手依次收到无命中、流中断和重试成功，期间用户改变了当前选择的 Agent
- **THEN** 分别显示无命中文案、标明未完成的回答及可重试错误、使用原问题和原 Agent 重试的完整回答和出处

#### Scenario: Reader renders streamed content as text and cancels on exit

- **WHEN** 回答流包含类似 HTML 的字符，用户在流未结束时重复点击提交并离开页面
- **THEN** 回答按文本逐段显示，没有新增第二次请求，离开页面会取消本次流

#### Scenario: Reader citations open the corresponding PDF page

- **WHEN** 用户选择回答中指向自己 PDF 第 2 页的出处
- **THEN** 阅读助手通过带 Bearer 令牌的原件请求打开对应 PDF 第 2 页，关闭后释放临时对象地址

#### Scenario: Reader clears a preview if the cited file disappears

- **WHEN** 一个出处对应的文件在回答生成后被删除，用户再点击该出处
- **THEN** 页面清除旧 PDF，提示该出处已不可用并可重新提问
