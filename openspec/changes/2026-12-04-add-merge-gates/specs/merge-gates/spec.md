## Purpose

为文献引路的维护者提供可在本机和拉取请求上重现的检查，并让期末验收者依据同一拉取请求的提交、检查输出和审核记录，核实一次合并为何被阻止以及何时具备放行条件。

## ADDED Requirements

### Requirement: Reproducible project checks

仓库 SHALL 提供根目录命令 `make check`，依次或分组执行完整 pytest、前端 Vitest、TypeScript 类型检查和 OpenSpec 全量严格校验。每个必查项 MUST 实际执行并通过，总退出码才能为零。检查 SHALL 使用独立测试数据，输出各阶段名称和结果。

#### Scenario: Clean checkout passes all stages

- **WHEN** 开发者在干净克隆中按文档准备工具和依赖后执行 `make check`
- **THEN** 四项检查通过时退出码为零，启动用例确认本次启动的服务及数据库可用，全程只使用测试配置

#### Scenario: A failed or unavailable stage stops the gate

- **WHEN** 某项测试、类型检查或规约校验失败，或某个必需工具、测试数据库无法使用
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

### Requirement: Merging requires current checks and review

面向 `main` 的 PR MUST 通过与本机相同的两个检查命令，并有与当前提交匹配的验收审核记录。受保护的 `main` MUST 要求通过 PR 合并。任何必需检查失败、缺失或仍在运行，审核结论缺失、过期或提出待修问题时，平台 MUST 阻止合并。

#### Scenario: A new revision requires fresh evidence

- **WHEN** 面向 `main` 的 PR 创建或推入新提交
- **THEN** 平台自动运行两条检查，旧提交的结果及审核记录无法放行新提交，即使两个技术检查通过也须补齐当前审核

#### Scenario: The reviewed revision becomes eligible

- **WHEN** 两个技术检查均已通过，验收者记录了当前提交、核查对象、方法、实测结果和通过结论，且其余平台合并条件满足
- **THEN** 平台显示门禁通过并允许合并，读者能从 PR 查看检查输出和审核依据

### Requirement: Merge evidence traces a real regression

交付仓库 SHALL 在 `reports/merge-gate.md` 记录一个真实问题从阻断到修复的过程。记录 MUST 关联同一 PR 的失败与成功运行、当时的合并受阻状态、对应提交、修复说明及审核结果。

#### Scenario: An assessor reproduces the gate decision

- **WHEN** 验收者打开交付记录，依次查看失败版本和修复版本
- **THEN** 记录可定位失败原因和受阻证据，修复提交能对应成功运行及有效审核，记录中的命令可从仓库根目录复跑
