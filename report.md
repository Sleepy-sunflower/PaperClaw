# 项目报告 · 文献引路

**项目**　文献引路（PaperClaw），个人文献检索与阅读问答系统。

**成员与分工**　李（单人），负责问答规约、检索与阅读助手开发，以及权限和引用验收。[项目分工记录](docs/文献引路-学期项目说明.md)

**仓库地址**　[github.com/Sleepy-sunflower/PaperClaw](https://github.com/Sleepy-sunflower/PaperClaw)

**演示视频下载地址**　[https://disk.pku.edu.cn/link/AAB11464DBFE6143949839FA8DACA54506](https://disk.pku.edu.cn/link/AAB11464DBFE6143949839FA8DACA54506)

**使用的 Harness**　Codex（模型 GPT），配合 OpenSpec 开发与审查。曾使用过的其它应用与模型：Cursor + Grok；Qoder + Qwen。

**支撑记录目录**　`reports/`，含评审、三查、压测和门禁记录。[验收索引](reports/README.md)

**提交日期**　2026-12-08

## 一、一句话介绍

文献引路帮助阅读论文的研究者在自己上传的 PDF 中查找证据，向限定文献范围的助手提问，并从回答中的引用回到原文对应页核实说法。[文献检索与出处规约](openspec/specs/paper-retrieval/spec.md)

## 二、AI 写了什么

使用 Codex 按 OpenSpec 生成规约与代码。以“只能查自己的 PDF”为例，我确定归属规则，AI 将它写成两个账号上传同一份 PDF 的反例，之后每次运行安全检查都能核对返回片段究竟属于谁。[AGENTS.md](AGENTS.md) · [tests/normal/test_questions.py](tests/normal/test_questions.py)

### 代码与规约之外的 AI 产出

| 产出 | 写了什么 | 仓库文件 |
| --- | --- | --- |
| 项目规则与审查步骤 | 把登录鉴权、按用户隔离、模型配置保密写成三条约束，分别编写新成员审查和提交前检查步骤。 | [AGENTS.md](AGENTS.md) · [.cursor/rules/3-security.mdc](.cursor/rules/3-security.mdc) · [.agents/skills/new-member-review/SKILL.md](.agents/skills/new-member-review/SKILL.md) · [.agents/skills/commit-check/SKILL.md](.agents/skills/commit-check/SKILL.md) |
| 测试用例与样本 | 编写问题长度边界、跨账号引用、写入中断用例，并生成一份只有第 2 页含 `Newton` 的 PDF，供真实浏览器核对页码。 | [tests/boundary/test_question_validation.py](tests/boundary/test_question_validation.py) · [tests/normal/test_questions.py](tests/normal/test_questions.py) · [tests/failure/test_paper_ingest_failures.py](tests/failure/test_paper_ingest_failures.py) · [reports/evidence/review_source_page.py](reports/evidence/review_source_page.py) |
| 评审记录 | 将登录断网、依赖阻断和打开 PDF 原页分别记录下来，附触发条件、观察结果、历史提交与复跑方式。 | [reports/review-01.md](reports/review-01.md) · [reports/review-02.md](reports/review-02.md) · [reports/review-03.md](reports/review-03.md) |
| 高风险三查记录 | 分别记录两个并发顺序、一次写库故障和双账号同文实验，写清数据库最终状态及用户能看到的结果。 | [reports/risk-concurrency.md](reports/risk-concurrency.md) · [reports/risk-transaction.md](reports/risk-transaction.md) · [reports/risk-authz.md](reports/risk-authz.md) |
| 压测与覆盖率 | 生成多用户检索样本，记录五条查询的执行计划及两档并发下的 P95、吞吐量和错误数，测量四个公共模块补测前后的行覆盖率。 | [tools/benchmark.py](tools/benchmark.py) · [tools/quality-limits.json](tools/quality-limits.json) · [reports/bench.md](reports/bench.md) · [reports/coverage.md](reports/coverage.md) |
| 验证命令与持续集成 | 编排主干 PR 的常规与安全门禁，保留合并受阻的截图。另为候选版本编写启动脚本和 Linux 工作流，从干净克隆验证首次部署、审计失败和恢复后重跑。 | [门禁实现](tools/merge_gate.py) · [PR 工作流](.github/workflows/merge-gates.yml) · [门禁记录](reports/merge-gate.md) · [启动编排](tools/verified_start.py) · [启动验收工作流](.github/workflows/verified-startup.yml) |
| 使用与验收文档 | 整理启动、测试和干净克隆复跑步骤，记录数据表字段及归属关系。 | [README.md](README.md) · [docs/data-dictionary.md](docs/data-dictionary.md) · [reports/README.md](reports/README.md) |
| 真实论文评测 | 保存 MusicRL 十道原题、两版回答和候选原文，逐题核对引用能否支持回答，以及必要证据是否进入候选。 | [docs/MusicRL十问.md](docs/MusicRL十问.md) · [docs/MusicRL十问-检索增强对照.md](docs/MusicRL十问-检索增强对照.md) |

### 七类核查清单

清单和逐类复跑命令保存在 [reports/README.md](reports/README.md)。下表给出每一类在本项目里要回答的问题、实际检查手段、通过条件和可直接打开的文件。

| 核查类 | 要回答的问题 | 怎么查、怎样算通过 | 文件级入口 |
| --- | --- | --- | --- |
| 接口入口 | 哪些检索词和问题可以提交？非法输入会返回什么？ | **【脚本】** 接口脚本分别发送空白、合法上限、超长和类型错误的请求。检索词去除首尾空白后允许 1–200 字符，问题允许 1–1,000 字符。合法边界能提交，非法值返回 HTTP 400、业务码 `invalid_argument` 和空数据。 | [tests/boundary/test_search_query.py](tests/boundary/test_search_query.py) · [tests/boundary/test_question_validation.py](tests/boundary/test_question_validation.py) |
| 业务逻辑 | 点开检索结果时，预览的是否就是支持该结果的 PDF 原页？ | **【AI 自审＋脚本】** AI 按检索规约核对场景，接口用例比对文件标识、页码与摘录，浏览器脚本点击“查看原文”。只有打开上传的那份文件、显示第 2 页、原句与样本一致才通过。 | [openspec/specs/paper-retrieval/spec.md](openspec/specs/paper-retrieval/spec.md) · [tests/normal/test_search.py](tests/normal/test_search.py) · [reports/review-03.md](reports/review-03.md) |
| 数据库 | 中途写库失败是否留下半篇文献？索引能否回滚，查询是否按用户缩小范围？ | **【脚本】** 在第二个片段写入时注入故障，用新连接查残留。另做索引升级、降级、恢复，并检查四条关键词查询和一条向量查询的执行计划。通过条件是失败文献与片段均为 0、旧文仍可查、索引可恢复，五条固定查询都避开片段表的全表扫描。 | [tests/failure/test_paper_ingest_failures.py](tests/failure/test_paper_ingest_failures.py) · [tests/normal/test_chunk_index_migration.py](tests/normal/test_chunk_index_migration.py) · [reports/bench.md](reports/bench.md) |
| 公共函数 | 配置读取、令牌鉴权、响应封装和密码处理的边界分支有没有测到？ | **【脚本】** 补测空配置、无效维度等输入，用完整后端用例采集这四个模块的可执行行。门槛是该范围行覆盖率 100%。同口径补测前 71/76 行，补测后 76/76 行。 | [tests/boundary/test_shared_function_coverage.py](tests/boundary/test_shared_function_coverage.py) · [tools/shared_coverage.py](tools/shared_coverage.py) · [reports/coverage.md](reports/coverage.md) |
| 错误处理 | 读者能否区分“资料里没有相关内容”和“检索或生成服务发生故障”？ | **【脚本】** 用例模拟无命中、嵌入服务超时和回答流中断。无命中时对话模型调用次数须为 0。检索服务不可用应返回 HTTP 503，回答流中断应以错误事件结束。登录断网另测恢复后能否原页重试。 | [tests/normal/test_questions.py](tests/normal/test_questions.py) · [tests/failure/test_question_failures.py](tests/failure/test_question_failures.py) · [reports/review-01.md](reports/review-01.md) |
| 安全 | 匿名请求、跨账号请求或页面响应是否会泄露文献、片段或模型配置？ | **【脚本】** 安全检查执行依赖审计、密钥扫描和权限反例。缺少令牌应返回 401，越权与不存在的文献应返回相同的 404。两个账号检索相同正文时，各自只收到本人的出处。服务端模型配置不进入页面和响应，依赖的高危、严重和未定级项须为 0。 | [tools/security_audit.py](tools/security_audit.py) · [tests/normal/test_secrets_not_leaked.py](tests/normal/test_secrets_not_leaked.py) · [reports/risk-authz.md](reports/risk-authz.md) |
| 性能 | 固定数据量下，关键词检索的慢请求和正确请求吞吐量能否同时达标？ | **【脚本】** 在 32 名用户、1,024 篇已就绪文献、8,192 个已就绪片段上，以并发 1 和 10 各跑三轮，每轮 200 次。要求 1,200 次请求零错误。并发 1 的三轮中位数须达 P95 ≤ 100 毫秒且每秒 ≥ 15 个正确请求，并发 10 须达 P95 ≤ 310 毫秒且每秒 ≥ 50 个。 | [tools/benchmark.py](tools/benchmark.py) · [tools/quality-limits.json](tools/quality-limits.json) · [reports/bench.md](reports/bench.md) |

## 三、审核记录

| 核查对象 | 用什么手段查 | 通过判据 | 看到了什么 |
| --- | --- | --- | --- |
| 登录请求断网后能否重试 | **【AI 自审＋脚本】** 历史审查指出异常未捕获。AI 复查两个版本的差异，再用同一条 Vitest 用例让登录请求断网。 | 用户留在登录页，加载状态结束，显示重试提示。断网时不保存令牌，恢复后可在原表单再登录。 | `93965c9` 卡在“正在登录”，用例退出 1。`d5dc072` 通过同一用例。另一次先断网再恢复的试验中，第二次提交成功进入文献库。[reports/review-01.md](reports/review-01.md) |
| 前端依赖是否应当阻断合并 | **【脚本】** `npm audit` 审计修复前后的锁文件，复查同一 PR 的两次 CI 安全任务。 | 高危或严重项应令安全检查失败。升级后用同一标准检查，两类均应清零。 | 首次发现 3 个高危包、2 个严重包，功能检查已通过，安全检查仍失败。`9ff6bd2` 更新依赖后，安全任务转绿。当时另一项手填验收仍失败，后续处置见第五节。[reports/review-02.md](reports/review-02.md) |
| 检索页能否打开支持摘录的原件 | **【脚本】** 脚本上传两页 PDF，只有第 2 页写有 `Newton`。通过接口和真实 Edge 浏览器检索，点击“查看原文”，对照截图与上传前读出的文字。 | 文件名、页码、原句三者相符，下载字节与上传文件一致。 | 接口返回 1 条命中。浏览器打开同一文件第 2 页，显示 “Newton measured gravity on page two.”，下载内容逐字节匹配。[reports/review-03.md](reports/review-03.md) · [原页截图](reports/evidence/review-03-source-page-2.png) |

## 四、高风险三查

| 风险 | 手段与对象 | 通过判据 | 实测结果与复跑记录 |
| --- | --- | --- | --- |
| 并发 · 用户删除正在入库的 PDF | **【脚本】** 用两个用例分别暂停后台嵌入和数据库写入，控制“用户先删”和“后台先持锁”两种顺序。等两个操作都结束，再用新连接读库。 | 删除完成后，任务、原件、文献、片段及向量均应消失。迟到的后台结果不能把文件重新写回来。 | 2 项通过。两种顺序下任务、文献和片段的行数均为 0，再读取原 PDF 返回 404。[reports/risk-concurrency.md](reports/risk-concurrency.md) |
| 事务 · 一篇文献只写入了一部分 | **【脚本】** 准备一份已经入库的对照文献。处理新文献时，让第二个片段的向量写入触发 PostgreSQL 错误，再用独立连接及检索接口检查。 | 新文献和第一段必须一同回滚，已有文献仍可检索。 | 数据库返回 `22P02`。新文献和片段均为 0，旧文仍能命中。原任务停在“处理中”。本次实验覆盖写入回滚与检索可见性，未测自动重试。[reports/risk-transaction.md](reports/risk-transaction.md) |
| 权限 · 两个人上传字节完全相同的 PDF | **【脚本】** 两个账号各用不同文件名上传相同内容。脚本用各自令牌做关键词检索、向量检索和限定问答，逐项核对文件、文献、片段标识、页码及摘录。 | 即使正文相同，各账号也只能得到自己的出处。缺少令牌应返回 401，访问他人文件和访问不存在的文件应给出相同的 404 业务响应。 | 权限组 8 项通过。两账号的 6 次正常请求均只返回本人出处。越权响应没有暴露对方文件名或正文。[reports/risk-authz.md](reports/risk-authz.md) |

每份记录都附有从仓库根目录执行的复跑命令。

## 五、门禁与演示

**验证命令。** `make check`（187 项后端测试、85 项前端测试全部通过，退出码 0）、`make check-security`（高危漏洞 0 条，严重漏洞 0 条，退出码 0）。一次先红后绿的验证过程详见[合并门禁记录](reports/merge-gate.md)。

**演示流程。** 详见网盘链接中的录屏。

## 六、复盘

阅读助手返工中，工作量最大的一次是重做问答检索。

**返工起因。** 最初的检索增强回答中，仅进行向量检索，每题固定取 5 个片段，往往不足以涵盖与问题相关的全部内容。问“MusicRL 的用户偏好数据过滤后有多少对”时，第 5 页的摘录恰好在数字“30”处截断。助手给出了“总计 30 对、训练集 285,000 对、评估集 15,000 对”这样内部矛盾的回答。

**改动方案。** 主要改进方案为：采用向量与关键词双路检索，按照余弦相似度与关键词命中率合并排名；以及命中后补读同页相邻片段。[检索实现](backend/app/services/reader_evidence.py) 让 AI 撰写了 10 个针对 MusicRL 单篇文献的问题作为评测基线，期望能够在修改检索方案后改善结果。[十问基线](docs/MusicRL十问.md) · [逐题回答、出处及核对方法](docs/MusicRL十问-检索增强对照.md)

**改进结果。** 在这篇论文的十问对照中，7 题改善、3 题持平，体现了改进检索方案的成效。总量题答出了 300,000 对，与两个子集合计相符。第 7 题仍答不出具体算法，第 10 题的材料已经提到总体用户偏好，回答却没有使用该证据，有继续改进空间。[第 1 题的数据截断](docs/MusicRL十问-检索增强对照.md#q1) · [第 7 题的检索遗漏](docs/MusicRL十问-检索增强对照.md#q7) · [第 10 题的证据使用](docs/MusicRL十问-检索增强对照.md#q10)

**结论与启示。** 如果对相关产品的开发很有经验，则可以在初期就定下比较完善的计划，省去后续迭代升级的麻烦；一套好的评测基准有助于验证方案的有效性。