# 权限检查：相同正文的出处归属

2026-12-04，权限组 8 项通过。两个账号各上传一份文件名不同、PDF 字节完全相同的文件。各账号执行关键词检索、向量检索和限定本篇文献提问，六次请求均返回本人资料。缺少令牌的请求被拒绝；访问他人文献与访问不存在文献返回相同的公开错误。

## 如何辨认同文出处

两个账号各自登记、登录，通过上传接口和后台处理完成入库。在请求检索与问答前，测试按已知用户名、上传返回的文件标识，通过独立连接读取归属于同一用户的文献和片段标识。预期页码为 1，摘录为合成 PDF 中的同一句话，文件名取自各自上传时的名称。两个文件都处于「已可检索」后才发出六次请求。

每次检索均为 HTTP 200，逐个账号、逐种模式核对恰好一条命中。限定问答的首个流事件为 `sources`，只含编号为 1 的本人出处，末事件为 `done`。三种请求均逐字段核对 `file_id`、`paper_id`、`chunk_id`、`filename`、`page` 和 `excerpt`。保留原有排序用例，验证另一用户有更多高相似片段时，本人仍能命中。[双账号端到端用例](../tests/normal/test_questions.py) · [检索隔离用例](../tests/normal/test_search.py)

## 拒绝访问

- 文献列表、检索及提问在缺少令牌时均返回 HTTP 401、`unauthenticated` 和空的 `data`。检索及问答还检查无效令牌。
- 用另一账号读取已存在的文献，再读取随机生成且不存在的合法 UUID，两次都是 HTTP 404、`not_found`。`code`、`message`、`data` 逐项相同，响应中没有对方的文件名和正文。任务读取也使用同一判据。
- 限定提问使用他人文献、已删除文献和不存在的 UUID 时，均得到 HTTP 404、`not_found`、`message` 为 `not found`、`data` 为空。请求在嵌入和对话调用前被拒绝。读取和限定提问的每次 `request_id` 均与其自身的响应头一致。[文献读取](../tests/failure/test_paper_ingest_failures.py) · [检索拒绝](../tests/failure/test_search_failures.py) · [问答拒绝](../tests/failure/test_question_failures.py)

## 复跑

基线提交为 `c4fff3b644fe73a4173f95c06c6a87b7ea5edaea`，工作区增加双向出处用例、补充文献拒绝响应断言，并将这两项纳入 `check-security` 的权限用例集合。Windows、Python 3.14.6、pytest 9.1.1、PostgreSQL 16.15、pgvector 0.8.6。使用本地固定嵌入、模拟对话流和当前工作区的临时数据库夹具。保持 Docker 运行，从仓库根目录用 PowerShell 执行。

```powershell
$env:PYTHONIOENCODING='utf-8'
$nodes = @(
    'tests/normal/test_questions.py::test_identical_uploads_keep_each_readers_search_and_question_sources_private'
    'tests/normal/test_search.py::test_another_users_identical_text_stays_private'
    'tests/failure/test_paper_ingest_failures.py::test_missing_token_is_rejected'
    'tests/failure/test_paper_ingest_failures.py::test_another_user_cannot_read_the_paper'
    'tests/failure/test_search_failures.py::test_missing_or_invalid_token_cannot_search'
    'tests/failure/test_question_failures.py::test_missing_or_invalid_token_cannot_ask'
    'tests/failure/test_question_failures.py::test_foreign_and_absent_question_scopes_are_indistinguishable'
)
& D:/Tools/miniconda3/python.exe -m pytest -v @nodes
```

七个具名测试节点中，检索拒绝节点有两组令牌输入。首次运行和按上述命令复跑均为 8 项通过，退出码 0。复跑用时 14.46 秒。

## 项目安全检查

2026-12-04，在同一工作区运行 `make check-security`，退出码为 0。后端、伴随进程和前端三项依赖审计分别报告高危 0、严重 0、等级待判定 0。Git 已跟踪及暂存文件的密钥扫描通过，权限与配置保密测试 23 项通过。三份新增报告另行核对了示例和链接。完整功能检查的首次失败和复跑结果见[事务报告](risk-transaction.md)。
