## MODIFIED Requirements

### Requirement: Question templates fill the active reader draft

阅读助手 SHALL 将当前 Agent 的问题模板按保存顺序排列在提问框上方、输入区外框之外。每个模板 MUST 独占一个带可见边界的小框，模板之间留有间距，模板组与提问框不共用外框。模板须支持鼠标、触摸和键盘激活。没有模板时页面 MUST 隐藏模板区域并收回其占位。长模板允许换行，窄屏和长对话中输入框、Agent 选择和发送控件 MUST 保持可达。

点选模板 MUST 将完整文本填入空草稿并聚焦输入框。已有草稿时追加一个换行和模板，超过 1000 字符时保留原草稿并提示。点击模板 MUST NOT 发起问答。切换 Agent 或从管理页返回时，模板随最新配置刷新，已有草稿可继续编辑，各轮回复仍归属于原提问。

#### Scenario: Suggestions follow the selected agent

- **WHEN** 从有三个模板的 Agent 切换到无模板的 Agent，再从管理页返回
- **THEN** 最初有三个按序排列、各自带边界的小框，均位于提问框外；切换后该区域消失，返回时显示所选 Agent 的最新配置并保留草稿

#### Scenario: Applying a template is editable and preserves input

- **WHEN** 用鼠标或键盘在空草稿和已有文字的草稿中点选模板，再修改文字并按 Enter
- **THEN** 点选只填充或追加并聚焦输入框，超长时提示且保留草稿；提交仅发送一次，使用当前 Agent 和最终草稿

#### Scenario: Template cards fit the narrow composer

- **WHEN** 在 320 CSS 像素宽的长对话中显示五个模板，其中含长文本
- **THEN** 五个模板均可触达，提问框与模板的边界清晰，不发生页面级横向溢出，用户可以编辑并发送问题

### Requirement: Each reply discloses its retrieval evidence and keywords

收到本轮最终关键词数据的正常回答和成功无命中回复 MUST 在回答末尾显示「参考资料」，下一行显示「参考了：x 篇文献 · y 个片段 · z 个关键词」。以实际整数替换 x、y、z。全角冒号后直接跟第一个数字，每个数字与量词间、每个中点两侧各有一个半角空格。统计行 MUST 与回答正文的字体、字号、字重、颜色和行高一致，无独立边框或底色。三个数量短语各自带完整下划线，前缀和分隔符为普通文字。

x MUST 按最终出处的 `paper_id` 去重，y MUST 为送入模型且能展开核对的最终片段数，含未被回答点名者。z MUST 为服务端实际用于本轮词法检索的不同词项数，按服务端去重后的顺序和拼写展示，完整短语计一项，包含已查询但未命中的词。

三个数量短语 MUST 分别可通过鼠标、触摸或键盘展开。详情默认收起，显示于统计行正下方；每条回复最多展开一类，切换时收起前一类，再点当前项时全部收起。其他轮次的展开状态独立。文献列表每篇显示一次文件名；片段列表显示原始编号、文件名、页码和相应的「已引用」标记，支持展开原文及查看对应 PDF 页；关键词按「检索词：xxx · yyy」展示。三类详情 MUST 使用该轮已收到的数据，展开、切换或收起均不重新执行检索或生成回答。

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
