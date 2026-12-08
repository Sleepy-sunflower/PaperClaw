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

针对有效提问，系统 MUST 先按令牌所属用户、Agent 的有效绑定及可选 `paper_id` 取交集，只在其中已入库的原文中执行向量与关键词两路检索。向量候选 MUST 满足既有余弦距离 `<= 0.70`；问题中的有效术语可独立产生命中。系统 SHALL 按相关性融合两路结果并去除重复片段，同分时保持稳定次序。输出最多十个有证据的出处窗口，可少于十个。成功但两路均无合格证据或范围为空时，系统 MUST 返回「资料里没有相关内容」且不调用对话模型。检索依赖不可用 MUST 作为 HTTP 503 `unavailable` 处理。

#### Scenario: Single paper retrieval filters before ranking

- **WHEN** Agent 仅绑定一篇或请求缩小为一篇，其他文献在任一路有更高排名
- **THEN** 两路候选、补读原文、模型输入与最终出处均限于该篇

#### Scenario: Bound collection retrieval excludes higher ranked papers

- **WHEN** 多篇绑定文献分别包含复合问题所需证据，未绑定或他人的文献也含匹配术语
- **THEN** 两路均在授权集合内排序，来自不同绑定文献的相关证据可共同入选

#### Scenario: Whole library retrieves only the current user's ready passages

- **WHEN** 使用全库 Agent，且有新入库文献、未完成的上传和他人上传的相同正文
- **THEN** 只有本人已入库文献参加两路排序，新入库文献可立即命中

#### Scenario: No relevant passage skips the chat model

- **WHEN** 绑定范围为空，或检索成功但既无合格向量也无有效关键词命中
- **THEN** 返回无命中结果，无模型调用，无扩大范围的重试

#### Scenario: Retrieval outage is distinct from insufficient evidence

- **WHEN** 范围内有文献，但嵌入配置缺失、服务失败或响应无效，即使关键词恰能命中
- **THEN** 返回 HTTP 503 `unavailable`，没有无命中提示、出处或对话请求

#### Scenario: Lexical and semantic evidence complement each other

- **WHEN** 一个实验名只有关键词命中，另一段以同义表述只被向量命中，还有同一片段被两路同时命中
- **THEN** 在候选充足且最终预算可容纳的测试材料中，两类独有证据均进入模型，重复命中只出现一次；无关的通用词不能单独支撑回答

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

一条回复的资料 MUST 显示在该回复下方，使用后端返回的编号、文件名、页码和原文片段。回复中有效的 `[n]` 可标示为该回复的引用。若没有可匹配的编号，仍展示该轮的参考资料。资料标题 MUST 可用鼠标、触摸或键盘操作，点击后在本条回复下展开对应原文，再点击同一条目时收起。展开或收起片段 MUST 使用已收到的资料，无需另发请求。问题、文件名和原文片段 MUST 按字面文本呈现。助手正文 SHALL 支持基本 Markdown，包括标题、段落、粗体、斜体、有序与无序列表、引用块、行内代码、围栏代码块和显式 HTTP(S) 链接。流式增量须及时可读，跨增量的标记闭合后呈现对应格式。原始 HTML 须作为字面文字，代码须保留空白；图片只显示替代文本，其他协议的链接只显示文字。渲染 MUST NOT 自动请求外部资源。正文中的 `[1]`、`[1, 2]` 等出处编号 MUST 保留给读者核对。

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
- **THEN** 类似 HTML 的字符在正文中逐段按字面显示，没有额外提交，离开后会取消当前流

#### Scenario: Citation opens and collapses its own excerpt

- **WHEN** 两条回复分别收到编号相同但正文不同的出处，用户展开第二条回复的资料，再点同一条目
- **THEN** 只显示该轮对应的原文片段，再点后收起，片段按文本显示，且两次操作都不发起原件请求

#### Scenario: Reader citations open the corresponding PDF page

- **WHEN** 用户在展开的资料片段中选择打开对应的第 2 页
- **THEN** 阅读助手通过带 Bearer 令牌的请求打开对应 PDF 第 2 页，关闭后释放临时对象地址

#### Scenario: Reader clears a preview if the cited file disappears

- **WHEN** 资料对应的文件在回答生成后被删除，用户尝试打开对应 PDF
- **THEN** 页面清除旧 PDF，提示原件已不可用并可重新提问

#### Scenario: Markdown remains readable across streamed deltas

- **WHEN** 一轮回答分次返回标题、段落、跨两次增量的粗体、斜体、有序与无序列表、引用块、行内代码及多行围栏代码，正文带有 `[1]` 和 `[1, 2]`
- **THEN** 第一段文字在下一次增量前可见；标记完整后展示相应格式，代码缩进和换行保留。结束后可由原编号查到该轮片段，统计行使用普通段落的文字样式

#### Scenario: Only answer prose receives safe formatting

- **WHEN** 回答包含普通网页链接、其他协议链接、图片和类似 HTML 的字样，问题与出处片段也含有 Markdown 标记
- **THEN** 普通网页链接仅在用户激活后导航，其他协议只显示标签文字，图片只显示替代文字，类似 HTML 的字样可读且不会创建对应元素。页面没有因渲染发起远程资源请求；问题与片段保留字面字符

#### Scenario: An interrupted Markdown answer stays readable

- **WHEN** 粗体或代码围栏尚未闭合时回答中断
- **THEN** 已收到的内容仍可读且标为未完成，失败提示、重试按钮及该轮出处仍可操作，重试时旧正文由本次结果替换

### Requirement: Expanded reading evidence remains attributable to its original page

系统 SHALL 按同一文献、同一页内可验证的相邻位置扩读命中前后原文，合并相交窗口并消除重叠字符。提供给模型的每个编号 MUST 与该轮可展开的 `sources` 编号、正文和 PDF 页码相符。位置无法确认时 MUST 只引用能定位的命中原文。每个窗口保留代表命中的 `chunk_id`；相邻页的独立命中使用各自的页码和出处编号。

#### Scenario: The answer and its citation share expanded context

- **WHEN** 命中片段末尾截在一个数字中间，同页下一片段补全该数，而另一个候选的扩读区间与之相交
- **THEN** 合并后完整数字可在模型输入和展开的同一编号中核对，重叠部分只出现一次，点击出处可打开正确 PDF 页

#### Scenario: Page boundaries and legacy positions are respected

- **WHEN** 命中位于页边、旧片段的顺序尚无法验证，或相邻文字属于另一文献
- **THEN** 可定位处只按同页已验证邻段扩读，其余只使用命中原文；不得推测顺序、跨文件或把另一页文字挂在当前页码上

### Requirement: Each reply discloses its retrieval evidence and keywords

本轮等待及流式生成期间，页面 MUST 隐藏该轮「参考资料」标题、统计、片段入口及原文预览；已收到的出处保留到终态，其他轮次的展开状态不受影响。流中断后按失败反馈展示该轮已收到的出处；旧版成功响应缺少关键词字段时仅提供已有出处入口。收到本轮最终关键词数据的正常回答和成功无命中回复 MUST 在回答末尾显示「参考资料」，下一行显示「参考了：x 篇文献 · y 个片段 · z 个关键词」。以实际整数替换 x、y、z。全角冒号后直接跟第一个数字，每个数字与量词间、每个中点两侧各有一个半角空格。统计行 MUST 与回答正文的字体、字号、字重、颜色和行高一致，无独立边框或底色。三个数量短语各自带完整下划线，前缀和分隔符为普通文字。

x MUST 按最终出处的 `paper_id` 去重，y MUST 为送入模型且能展开核对的最终片段数，含未被回答点名者。z MUST 为服务端实际用于本轮词法检索的不同词项数，按服务端去重后的顺序和拼写展示，完整短语计一项，包含已查询但未命中的词。

三个数量短语 MUST 分别可通过鼠标、触摸或键盘展开。详情默认收起，显示于统计行正下方；每条回复最多展开一类，切换时收起前一类，再点当前项时全部收起。其他轮次的展开状态独立。文献列表每篇显示一次文件名；片段列表显示原始编号、文件名、页码和相应的「已引用」标记，支持展开原文及查看对应 PDF 页；关键词按「检索词：xxx · yyy」展示。三类详情 MUST 使用该轮已收到的数据，展开、切换或收起均不重新执行检索或生成回答。

每个最终片段 SHALL 按实际检索结果显示「余弦相似度 xxx」或「关键词 xxx」，双路命中时两项均显示。相似度保留两位小数。合并多个命中时取最高相似度和去重的实际命中词，扩展邻段不新增命中依据。旧响应缺少命中信息时仍可展开和查看原文。

#### Scenario: Each passage displays its retrieval methods

- **WHEN** 一轮回答包含仅向量命中、仅词法命中和双路命中的出处，或同页多个命中合并成同一个最终片段
- **THEN** 每条只列自身的实际命中依据；合并条目显示贡献命中的最高相似度及关键词并集，其他轮次、其他文献和未命中的查询词不计入

#### Scenario: Counts match visible details

- **WHEN** 两篇文献共提供三个最终片段，回答只引用其中一个，实际查询的去重词项是“强化学习”“reinforcement learning”“RL”
- **THEN** 「参考资料」下一行的可见文本精确为「参考了：2 篇文献 · 3 个片段 · 3 个关键词」；三个带下划线的入口都可单独聚焦，初始均为收起

#### Scenario: Only the selected reference detail is visible

- **WHEN** 依次点选「2 篇文献」「3 个片段」「3 个关键词」，再点一次「3 个关键词」
- **THEN** 依次只显示两个文件名、三个编号片段、「检索词：强化学习 · reinforcement learning · RL」，最后收起全部详情。切换和收起不触发网络请求

#### Scenario: A passage retains its original citation

- **WHEN** 在片段列表展开正文引用的片段，再选择「查看 PDF」并关闭预览
- **THEN** 该条目的编号、文件名、页码、原文和引用标记均对应本轮出处，PDF 打开在该页；返回后能够继续通过键盘操作该条目

#### Scenario: Empty evidence and failed requests remain distinguishable

- **WHEN** 某轮无命中但查询了两个词，另一轮有向量命中且关键词为空，或回答在返回最终统计之前中断
- **THEN** 第一轮显示「参考了：0 篇文献 · 0 个片段 · 2 个关键词」，零项入口可展开对应的空状态；第二轮显示实际文献、片段数和「0 个关键词」，关键词详情提示未使用关键词；中断的回复保留失败提示及已收到的出处，不显示虚构的统计

#### Scenario: Retrying replaces only the affected turn

- **WHEN** 第一轮已展开文献列表，第二轮中断后重试成功，用户在第二轮用键盘打开关键词详情
- **THEN** 第一轮列表仍展开，第二轮只显示重试结果的统计及词项；连续提问、切换 Agent 或操作其他轮次均不会串用数据

#### Scenario: In-flight sources appear only after the turn ends

- **WHEN** 上一轮已展开文献列表，新一轮先返回出处、暂停，再逐段返回正文，最后正常结束
- **THEN** 等待首段及生成正文时，新一轮均无参考资料标题、统计或片段按钮；上一轮文献列表一直可读。新一轮结束后仅出现一份参考资料标题及统计，三个详情默认收起，切换时无需重新检索

### Requirement: Question templates fill the active reader draft

阅读助手 SHALL 将当前 Agent 的问题模板按保存顺序排列在提问框上方、输入区外框之外。每个模板 MUST 独占一个带可见边界的小框，模板之间留有间距，模板组与提问框不共用外框。模板须支持鼠标、触摸和键盘激活。没有模板时页面 MUST 隐藏模板区域并收回其占位。模板按钮 MUST 按保存顺序从左到右排列，剩余宽度不足时开始下一行。模板组 MUST NOT 显示滚动条。单个模板超出一整行的宽度时应在按钮内换行，完整文字可读，可用 Tab 依次聚焦并激活。窄屏和长对话中输入框、Agent 选择和发送控件 MUST 保持可达。

点选模板 MUST 将完整文本填入空草稿并聚焦输入框。已有草稿时追加一个换行和模板，超过 1000 字符时保留原草稿并提示。点击模板 MUST NOT 发起问答。切换 Agent 或从管理页返回时，模板随最新配置刷新，已有草稿可继续编辑，各轮回复仍归属于原提问。

#### Scenario: Suggestions follow the selected agent

- **WHEN** 从有三个模板的 Agent 切换到无模板的 Agent，再从管理页返回
- **THEN** 最初有三个按序排列、各自带边界的小框，均位于提问框外；切换后该区域消失，返回时显示所选 Agent 的最新配置并保留草稿

#### Scenario: Applying a template is editable and preserves input

- **WHEN** 用鼠标或键盘在空草稿和已有文字的草稿中点选模板，再修改文字并按 Enter
- **THEN** 点选只填充或追加并聚焦输入框，超长时提示且保留草稿；提交仅发送一次，使用当前 Agent 和最终草稿

#### Scenario: Template cards fit the narrow composer

- **WHEN** 在 320 CSS 像素宽的长对话中显示五个模板，其中含长文本
- **THEN** 五个模板按序换行，模板组无需单独滚动。键盘可选中末项并填入全文，窄屏没有页面级横向溢出，编辑和发送仍可达

#### Scenario: Template rows follow available width

- **WHEN** 三个问题中任意两个长问题均无法并排，或一行能容纳两个中等问题但放不下三个
- **THEN** 长问题各占一行；中等问题先排两个，第三个排在下一行左侧
