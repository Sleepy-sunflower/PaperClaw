## MODIFIED Requirements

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

## ADDED Requirements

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
