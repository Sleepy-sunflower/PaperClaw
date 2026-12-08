## MODIFIED Requirements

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
