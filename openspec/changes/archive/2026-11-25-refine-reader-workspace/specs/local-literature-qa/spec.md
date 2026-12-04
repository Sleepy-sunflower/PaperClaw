## REMOVED Requirements

### Requirement: The reader shows one answer and opens its local citations

**Reason**: 阅读助手界面改为在当前工作区展示多轮问答，出处跟随各条回复。

**Migration**: 使用 `The reader presents a conversation with expandable local citations`。保留现有页面地址和问答接口。

## ADDED Requirements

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
