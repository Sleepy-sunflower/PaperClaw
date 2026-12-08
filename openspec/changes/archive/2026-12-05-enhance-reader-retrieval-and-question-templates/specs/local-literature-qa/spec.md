## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: Expanded reading evidence remains attributable to its original page

系统 SHALL 按同一文献、同一页内可验证的相邻位置扩读命中前后原文，合并相交窗口并消除重叠字符。提供给模型的每个编号 MUST 与该轮可展开的 `sources` 编号、正文和 PDF 页码相符。位置无法确认时 MUST 只引用能定位的命中原文。每个窗口保留代表命中的 `chunk_id`；相邻页的独立命中使用各自的页码和出处编号。

#### Scenario: The answer and its citation share expanded context

- **WHEN** 命中片段末尾截在一个数字中间，同页下一片段补全该数，而另一个候选的扩读区间与之相交
- **THEN** 合并后完整数字可在模型输入和展开的同一编号中核对，重叠部分只出现一次，点击出处可打开正确 PDF 页

#### Scenario: Page boundaries and legacy positions are respected

- **WHEN** 命中位于页边、旧片段的顺序尚无法验证，或相邻文字属于另一文献
- **THEN** 可定位处只按同页已验证邻段扩读，其余只使用命中原文；不得推测顺序、跨文件或把另一页文字挂在当前页码上

### Requirement: Each reply discloses its retrieval evidence and keywords

每条正常完成或成功无命中的回复 MUST 在最后一行显示可操作的「参考了x篇文献·y个片段·z个关键词」，用实际整数替换 x、y、z。x 按最终出处的 `paper_id` 去重，y 为实际送入模型且可展开的编号片段数（扩读合并后），两者均包含未被正文点名的参考资料。z 为服务端本轮实际提交给关键词检索的不同词项数，包含实际执行过的原词和扩展词，按检索采用的归一化规则去重，短语算一项；使用过但未命中的词仍计入，停用词和未执行的候选词不计入。

统计行 MUST 默认收起。点击或键盘操作时，在该行上方展开本轮详情，再次操作即收起。详情 SHALL 列出实际检索词、文献名、各文献对应片段的原编号和页码，保留正文引用标记、展开原文及打开 PDF 对应页的能力。零项显示相应空状态。每轮使用自己的出处和关键词，展开详情 MUST NOT 再次请求检索或生成回答。

#### Scenario: Counts match visible details

- **WHEN** 两篇文献共提供三个最终片段，正文只点名其中一个；词法查询用了“强化学习”“reinforcement learning”“RL”，另一子问题再次使用“rl”
- **THEN** 回复最后一行是「参考了2篇文献·3个片段·3个关键词」；展开后可核对两篇、三个带页码的片段和三个词（含完整英文短语），收起后仍能独立展开其他轮次

#### Scenario: Empty evidence and failed requests remain distinguishable

- **WHEN** 有效检索使用两个词但无命中，或只靠向量命中且没有实际使用的关键词
- **THEN** 无命中回复显示「参考了0篇文献·0个片段·2个关键词」并可查看两个词；纯向量回复显示真实文献、片段数和零个关键词。未完成的请求显示原有等待或失败状态，不以全零冒充检索结果

#### Scenario: Retrying replaces only the affected turn

- **WHEN** 某轮中断后重试成功，再切换 Agent 或展开较早的回复
- **THEN** 本轮统计和详情来自重试结果，不累计两次数据；其他轮次的关键词、编号与展开状态互不影响

### Requirement: Question templates fill the active reader draft

提问输入框紧上方 SHALL 按当前 Agent 的保存顺序显示可点击、键盘可操作的问题模板，零个时隐藏该区域。选中模板 MUST 把文字填入草稿并聚焦，允许编辑后通过既有发送流程提交；点击本身不得发起问答。已有草稿时追加一个换行和模板，超过既有问题长度上限时保留草稿并提示。切换 Agent 或从管理页返回时，模板随最新配置刷新，已有草稿及历史回复保持所属轮次。

#### Scenario: Suggestions follow the selected agent

- **WHEN** 切换到仅有三个模板的 Agent，随后切换到无模板 Agent
- **THEN** 先只显示这三个按钮，之后隐藏按钮区域，输入框和发送控件在窄屏与长对话中仍可达

#### Scenario: Applying a template is editable and preserves input

- **WHEN** 在空草稿或已有文字的草稿中点选模板，再修改文字并按 Enter
- **THEN** 点击只填充或追加，超长时提示且不修改；成功编辑后只发送一次，使用当前 Agent 和最终草稿
