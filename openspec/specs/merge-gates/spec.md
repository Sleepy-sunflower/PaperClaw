# merge-gates Specification

## Purpose

为文献引路的维护者提供可在本机和拉取请求上重现的检查，并让期末验收者依据同一拉取请求的提交、检查输出和合并状态，核实一次合并为何被阻止以及何时具备放行条件。

## Requirements

### Requirement: Reproducible project checks

仓库 SHALL 提供根目录命令 `make check`，执行完整 pytest、前端 Vitest、TypeScript 类型检查、OpenSpec 全量严格校验，以及检索查询计划、关键词接口性能和公共函数覆盖率检查。每个必查项 MUST 实际执行并通过，总退出码才能为零。检查 SHALL 使用本次独立测试数据，输出阶段名称、实测结果及适用阈值。

#### Scenario: Clean checkout passes all stages

- **WHEN** 开发者在干净克隆中按文档准备工具和依赖后执行 `make check`
- **THEN** 全部必查项通过时退出码为零，启动用例确认本次服务及数据库可用，性能与覆盖率指标满足仓库中已固化的阈值，全程只使用测试配置

#### Scenario: A failed or unavailable stage stops the gate

- **WHEN** 测试、类型检查、规约、查询计划、性能或覆盖率检查失败，或某个必需工具、测试数据库或本次测量数据不可用
- **THEN** 命令以非零状态退出，输出可定位到失败阶段及原因

#### Scenario: The development stack stays isolated

- **WHEN** 开发者已启动日常服务，并在同一机器上运行检查
- **THEN** 检查使用本次专属的栈和数据库，结束或失败时只清理自己创建的资源，日常服务和数据仍可使用

### Requirement: Security checks produce an actionable verdict

仓库 SHALL 提供独立命令 `make check-security`，审计两个 Python 服务及前端锁文件中的依赖、扫描仓库受版本控制的内容是否包含密钥，并验证项目的三条安全约束。输出 MUST 给出各项结果、已识别高危和严重漏洞数以及需处理的问题。未完成的检查 MUST 标为失败，报告 MUST NOT 暴露凭证原值。

#### Scenario: All security checks pass

- **WHEN** 审计完成且无阻断项，密钥扫描通过，权限和保密回归全部通过
- **THEN** 命令返回零，输出可确认无令牌不能列文献、检索或提问，同文跨账号检索和问答范围均受限，页面及接口不暴露对话地址、密钥或模型名

#### Scenario: Security findings and incomplete scans block delivery

- **WHEN** 检出高危或严重漏洞、尚未判定等级的漏洞、疑似真实密钥、权限或配置泄露回归，或工具无法完成检查
- **THEN** 命令返回非零，输出足够定位问题的包名、文件位置、用例或失败阶段，未完成的扫描显示未完成

### Requirement: Merging requires both automated checks

受保护的 `main` MUST 要求通过 PR 合并。自动门禁 MUST 以当前提交的 `check` 和 `check-security` 结果判定是否放行。任一检查失败、缺失或仍在运行时，平台 MUST 阻止合并。

#### Scenario: A new revision requires both checks

- **WHEN** 面向 `main` 的 PR 创建或推入新提交
- **THEN** 平台自动运行两条检查，在当前提交的两项结果都通过前继续阻止合并

#### Scenario: Successful checks make a revision eligible

- **WHEN** 当前提交的两项检查均通过，且其余平台合并条件满足
- **THEN** 平台允许合并，读者能从 PR 查看两项检查的输出

### Requirement: Merge evidence traces a real regression

交付仓库 SHALL 在 `reports/merge-gate.md` 记录一个真实问题从阻断到修复的过程。记录 MUST 关联同一 PR 的失败与成功运行、当时的合并受阻状态、对应提交及修复说明。

#### Scenario: An assessor reproduces the gate decision

- **WHEN** 验收者打开交付记录，依次查看失败版本和修复版本
- **THEN** 记录可定位失败原因和受阻证据，修复提交可对应到两项检查的成功运行，记录中的命令可从仓库根目录复跑

### Requirement: Retrieval performance has reproducible evidence

`make check` MUST 在有版本记录的多用户数据集和查询集上检查两种检索的数据库计划，并通过已认证的真实 HTTP 关键词检索测量接口性能。仓库 SHALL 提供 `reports/bench.md`，写明版本、环境、数据规模、复跑命令、计划、各轮样本和阈值依据。

#### Scenario: Actual queries meet the scan criterion

- **WHEN** 对关键词 SQL 和固定查询向量的向量 SQL 在同一已采集统计信息的数据集上获取实际执行计划
- **THEN** 检查输出扫描的业务表、实际行数、排序、缓冲和耗时；任一检索业务基表发生全表扫描或缺少任一计划时 MUST 失败。优化前后相同查询的账号归属、命中、顺序和出处 MUST 一致

#### Scenario: Authenticated keyword requests meet latency and throughput thresholds

- **WHEN** 并发 1 和 10 的关键词检索分别预热并完成三轮正式测量
- **THEN** 每轮记录请求数、时长、每秒成功请求数、错误率和 P95；每档三轮 P95 的中位数不高于该档上限，吞吐量的中位数不低于该档下限，全部正式请求的状态及业务结果正确时，性能项通过

#### Scenario: A regression or incomplete measurement blocks the check

- **WHEN** 任一档的 P95 超过上限、吞吐低于下限、出现请求错误或结果归属错误，或正式轮次、样本、阈值缺失或无效
- **THEN** 检查 MUST 返回非零并指出并发档、出错的指标或缺失项；本轮结果 MUST NOT 自动覆盖已固化的阈值

### Requirement: Shared function coverage has an explicit denominator

`make check` MUST 对仓库列明的后端公共函数模块统计可执行语句行覆盖率，包含未执行模块，以同一分母规则比较基线和复测。仓库 SHALL 提供 `reports/coverage.md`，列出模块及公共函数、覆盖与应覆盖行数、漏测行、边界用例和最低覆盖率依据。

#### Scenario: A reviewer verifies coverage and boundary behavior

- **WHEN** 验收者按报告使用相同模块范围和测试入口复跑
- **THEN** 可以复核逐模块和总计的覆盖率，以及适用的空值、边界、错误输入用例的行为断言；实测总覆盖率达到或等于版本化下限时该指标通过

#### Scenario: Missing coverage or a shortfall blocks the check

- **WHEN** 总覆盖率低于下限、预定模块遗漏、本轮没有有效覆盖率数据或阈值无效
- **THEN** `make check` MUST 非零退出，输出实测值与所需下限，或指出无法计算的原因
