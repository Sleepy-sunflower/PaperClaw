## Why

第二阶段验收需要回答三个问题：删除正在处理的 PDF 会不会让文献重新出现，写入第二个片段失败会不会留下第一段，两位用户检索相同文字时会不会拿到对方的出处。现有测试已覆盖部分情况，其中嵌入失败发生在写入前，无法证明数据库能撤销一次已开始的入库。

## What Changes

- 优先补一条经过真实 PostgreSQL 写入的回归用例。确认文献和第一段已写入事务，再使第二段写入失败，从独立连接和用户检索接口核对结果。
- 复用删除与入库的两个并发用例，分别验证删除先完成、后台先持锁两种顺序，记录任务、原 PDF、文献和带向量片段的最终状态。
- 以两个账号对同一段文字做双向验证。分别核对关键词检索、向量检索和限定单篇文献问答的出处归属，并比较缺令牌、访问他人文献和访问不存在文献的响应。
- 实施时分别产出 `reports/risk-transaction.md`、`reports/risk-concurrency.md`、`reports/risk-authz.md`，附可复跑命令、实际结果与对应测试。

## Capabilities

### New Capabilities

### Modified Capabilities

## Impact

范围对应[第二阶段验收计划](../../../../docs/第二阶段验收计划.md)的第二步。验收沿用 `paper-ingest`、`paper-file-management`、`paper-retrieval` 和 `local-literature-qa` 的接口约定，检查现有入库事务的提交边界。预计改动集中在后端测试和三份报告，沿用现有测试数据库、模型测试替身和项目检查入口。
