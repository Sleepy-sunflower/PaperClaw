## ADDED Requirements

### Requirement: Agents store ordered optional question templates

Agent 创建和编辑表单 SHALL 提供可选的问题模板输入，允许新增、编辑、移除并按显示顺序保存零至五项。集合及详情 API MUST 在 Agent 读取结果中返回有序字符串数组 `question_templates`；每项去除首尾空白后为 1–1000 个字符，内部换行保留，页面按文本呈现。未填写的表单行在提交时省略。创建时省略或历史 Agent 均视为空数组，PATCH 省略表示保留，显式空数组表示清空。非法类型、空白项、超长或超过五项 MUST 返回 HTTP 400，模板、角色与绑定作为一个整体保存。模板与所属 Agent 使用相同的认证、所有权及禁止缓存规则。

#### Scenario: Optional templates survive editing and clearing

- **WHEN** 用户编辑旧 Agent，依次添加五个模板、保存、刷新，随后仅修改角色，最后显式清空模板
- **THEN** 起初空列表可用，五项以原顺序回显，单改角色保留模板，清空后返回空数组且提问页不再展示按钮

#### Scenario: Invalid templates cannot partially update an agent

- **WHEN** 直接提交第六项、空白项、非字符串或超过 1000 字的项，同时修改角色或文献范围
- **THEN** 返回 HTTP 400，原模板、角色和绑定均保留；合法的多行文字和类似标签的内容按原意展示

#### Scenario: Template operations inherit ownership

- **WHEN** 未登录或使用其他账号令牌访问有模板的 Agent
- **THEN** 未认证返回 401；跨账号单条访问返回与不存在时一致的 404；列表及日志均不泄露他人的模板内容
