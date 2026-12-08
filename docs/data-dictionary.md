# 数据字典

## users

个人研究者的账号。

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `id` | `uuid` | 用户标识 |
| `username` | `text` | 登录用户名，全库唯一 |
| `password_hash` | `text` | 口令的 Argon2 哈希，不是口令本身 |
| `created_at` | `timestamptz` | 注册时间 |

## sessions

一次登录发出的令牌。表里只存令牌哈希。

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `id` | `uuid` | 会话标识 |
| `user_id` | `uuid` | 令牌所属用户，对应 `users.id` |
| `token_hash` | `text` | 令牌的 SHA-256 哈希，全库唯一 |
| `created_at` | `timestamptz` | 登录时间 |

## papers

一份已入库的文献。同一用户同一份内容只有一行。

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `id` | `uuid` | 文献标识 |
| `user_id` | `uuid` | 上传者，对应 `users.id` |
| `filename` | `text` | 上传时的文件名 |
| `content_sha256` | `text` | PDF 内容的 SHA-256，用于去重 |
| `created_at` | `timestamptz` | 入库时间 |

## chunks

文献的一个片段和它的向量。片段只在同一页内切出。

检索响应中的 `excerpt` 来自当前用户的 `content`，`page` 沿用片段页码。向量检索的 `cosine_similarity` 在查询时根据查询向量与 `embedding` 的余弦距离计算。

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `id` | `uuid` | 片段标识 |
| `paper_id` | `uuid` | 所属文献，对应 `papers.id` |
| `user_id` | `uuid` | 所属用户，对应 `users.id` |
| `page` | `integer` | 页码，从 1 起 |
| `content` | `text` | 片段正文，不超过 400 个字符 |
| `embedding` | `vector(2048)` | 片段的 2048 维向量 |
| `created_at` | `timestamptz` | 写入时间 |

## ingest_tasks

一次上传留下的处理任务。表充当队列，处理进程领取后更新状态和日志。

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `id` | `uuid` | 任务标识 |
| `user_id` | `uuid` | 上传者，对应 `users.id` |
| `filename` | `text` | 上传时的文件名 |
| `content_sha256` | `text` | PDF 内容的 SHA-256，同一用户同一内容只有一条任务 |
| `pdf` | `bytea` | PDF 文件的原始字节 |
| `page_count` | `integer`，可空 | PDF 的实际页数；尚未解析或解析失败时为空，属于私有文件信息 |
| `status` | `text` | 只使用「待处理」「处理中」「已可检索」「失败」 |
| `log` | `text[]` | 按顺序记录的处理步骤：「抽字」「切块」「嵌入」「写入」 |
| `paper_id` | `uuid` | 写入成功后的文献，对应 `papers.id`；未成功时为空 |
| `created_at` | `timestamptz` | 入队时间 |

## schema_migrations

迁移运行器记下已执行的版本。`version` 是 `text`，表示迁移文件名。

## skills

技能提示词和名称属于个人配置。`user_id` 为空的内置模板由仓库维护，用于生成每个账号的初始配置。

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `id` | `text` | 稳定的技能标识，个人记录为 UUID 文本。私有 |
| `instructions` | `text` | 单段可多行的技能提示词。个人正文为私有 |
| `created_at` | `timestamptz` | 创建时间。个人记录为私有 |
| `user_id` | `uuid`，模板为空 | 所属用户，对应 `users.id`。私有 |
| `name` | `text`，模板可空 | 个人显示名称。私有 |

## agents

智能体角色提示词、技能与检索范围属于个人配置。`user_id` 为空的内置模板由仓库维护。

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `id` | `text` | 稳定的智能体标识，个人记录为 UUID 文本。私有 |
| `role_prompt` | `text` | 角色提示词。个人正文为私有 |
| `skill_id` | `text` | 第一个绑定技能，对应 `skills.id`。私有 |
| `created_at` | `timestamptz` | 创建时间。个人记录为私有 |
| `user_id` | `uuid`，模板为空 | 所属用户，对应 `users.id`。私有 |
| `name` | `text`，模板可空 | 个人显示名称。私有 |
| `scope_mode` | `text` | `library` 为本人全库，`selected` 为指定文献。私有 |
| `is_default` | `boolean` | 是否是账号的初始 Agent。私有 |

## agent_skills

Agent 从第二项开始的技能，所有字段均为私有。

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `user_id` | `uuid` | Agent 和 Skill 的共同所属用户 |
| `agent_id` | `text` | Agent 标识 |
| `skill_id` | `text` | Skill 标识 |
| `position` | `integer` | 技能在顺序中的位置，第一项使用 `agents.skill_id` |

## agent_papers

Agent 可检索的指定文献，所有字段均为私有。

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `user_id` | `uuid` | Agent 和文献的共同所属用户 |
| `agent_id` | `text` | Agent 标识 |
| `paper_id` | `uuid` | 已入库文献标识 |

## 007 阅读助手证据与模板

| 列 | 类型 | 分级 | 含义 |
| --- | --- | --- | --- |
| chunks.page_offset | integer，可空 | 私有 | 当前页抽取正文内从零起的字符位置。历史位置无法确认时只引用原命中。 |
| agents.question_templates | text[] | 私有 | 按保存顺序存放 0–5 个可选问题，各 1–1000 字。历史配置默认为空数组。 |

同页位置索引按用户和文献限定。迁移回退删除上述两列和索引，需保留的模板应事先备份。
