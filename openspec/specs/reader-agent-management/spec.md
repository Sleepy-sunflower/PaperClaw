# reader-agent-management Specification

## Purpose

让个人研究者在网页上管理自己的阅读智能体和技能，把角色、提示词和可检索文献组合成可重复使用的阅读配置，并保证配置及绑定只在所属账号内可访问。

## Requirements

### Requirement: Users manage only their own agents and skills

登录用户 SHALL 在 `/reader/manage` 查看自己的 Agent 和 Skill 列表，并可新建、打开、编辑和删除记录。Agent 和 Skill 的集合接口分别为 `/api/v1/agents` 与 `/api/v1/skills`，支持 `GET` 和 `POST`。单条记录支持 `GET`、`PATCH` 和 `DELETE`。读写 MUST 校验当前 Bearer 令牌，按令牌确定归属，未认证返回 HTTP 401。访问他人资源与访问不存在的同类资源 MUST 同样返回 HTTP 404 `not_found`，除请求标识外的错误响应相同。响应禁止缓存，应用日志 MUST NOT 记录提示词或绑定请求正文。

创建 Skill MUST 提供显示名称 `name` 和单段可多行的 `instructions`。创建 Agent MUST 提供 `name`、单段可多行的 `role_prompt`、`skill_ids`、`scope_mode` 与 `paper_ids`。名称和提示词去除首尾空白后 MUST 分别为 1 至 64、1 至 4000 个字符，内部换行保留。非法字段、类型、长度或格式返回 HTTP 400 `invalid_argument`。`PATCH` 中省略的字段保留原值，保存后的完整配置 MUST 通过校验。名称、提示词和文献名在页面上 MUST 作为文本处理。

#### Scenario: User creates and edits a personal reading configuration

- **WHEN** 用户创建一项 Skill，再用它创建 Agent，之后编辑二者并重新打开管理页
- **THEN** 列表及详情展示已保存的名称、提示词和绑定，校验失败时保留输入以供修正

#### Scenario: Configuration access does not reveal another account

- **WHEN** 无令牌访问管理接口，或用户尝试列出、读取、修改、删除另一账号的 Agent 或 Skill
- **THEN** 无令牌返回 HTTP 401，列表只含本人的配置，跨账号单条操作和访问缺失资源同样返回 HTTP 404 且没有写入

#### Scenario: Configuration inputs are validated and rendered as text

- **WHEN** 用户提交空白、超长或类型错误的名称或提示词，或保存包含换行和类似 HTML 的合法提示词
- **THEN** 非法请求返回 HTTP 400，合法文本保存后按原意呈现，标签不执行

### Requirement: Agent bindings permit only owned skills and ready papers

Agent MUST 绑定至少一个本人 Skill。`skill_ids` 为有序、无重复的技能 ID 列表，问答按保存顺序使用各段提示词。`scope_mode` MUST 为 `library` 或 `selected`。`library` 表示本人所有当前及之后入库的文献，对应 `paper_ids` 必须为空。新建或主动修改指定文献范围时 MUST 显式选择至少一篇本人已入库文献，`paper_ids` MUST 无重复。文献被删除导致 `selected` 为空后，编辑其他字段可以保留这个有效的空范围。保存绑定时，归属或入库状态不符合的资源统一返回 HTTP 404。无效的组合、重复 ID 或缺少必需绑定返回 HTTP 400。Agent 字段与两份绑定 MUST 原子保存，任何一项失败时保留原配置。

#### Scenario: Agent binds skills and a specific collection of papers

- **WHEN** 用户绑定多项本人 Skill 和多篇本人已入库文献并保存，再切换到「整个文献库」
- **THEN** 读取时能核对技能顺序与指定文献，切换后 `scope_mode` 为 `library`，`paper_ids` 为空

#### Scenario: Invalid bindings do not overwrite a saved configuration

- **WHEN** 用户在同一次编辑中修改角色提示词并提交重复 ID、他人的 Skill 或文献、未入库文献或不匹配的范围字段
- **THEN** 请求返回对应的 HTTP 400 或 404，角色提示词、技能和文献绑定仍为编辑前的配置

### Requirement: Personal defaults and deletions preserve scope

每个现有及新注册用户 SHALL 有独立且可编辑的初始 Agent 和 Skill，使用现有的阅读引导与全库范围。用户编辑或删除初始配置 MUST NOT 改变其他账号的配置，已删除的初始 Agent MUST NOT 自动恢复。删除 Agent 只移除该 Agent 和它的绑定。删除仍被引用的 Skill MUST 返回 HTTP 409，并提示先解除或更换绑定，配置仍可用。没有引用的 Skill 可删除。网页在删除前 MUST 请求确认。

删除文献时，系统 MUST 从 Agent 的绑定中移除该文献。若该 Agent 的最后一篇指定文献被删除，`scope_mode` MUST 保持 `selected`，管理页提示重新选择范围，问答按空范围处理。

#### Scenario: Users edit their independently provisioned defaults

- **WHEN** 一名已有用户升级，一名新用户注册，已有用户修改自己的初始 Agent 和 Skill
- **THEN** 两个用户均有个人初始配置，新用户的角色、技能与全库范围保持出厂值，本人的修改通过重新登录仍可读取

#### Scenario: Deletion respects skill and paper dependencies

- **WHEN** 用户删除仍在使用的 Skill、取消一次删除确认、删除 Agent，或删除某 Agent 最后绑定的一篇文献
- **THEN** 仍在使用的 Skill 返回冲突且可继续使用，取消不发请求，删除 Agent 保留原 Skill 与文献，丢失最后一篇文献的 Agent 保持指定范围并提示重新绑定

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
