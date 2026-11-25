## MODIFIED Requirements

### Requirement: Library prints the task and lists only ready papers

系统 SHALL 接受读取任务状态的请求，且 MUST 带当前用户的 Bearer 令牌。文献库页面 MUST 常显任务的当前状态，即「待处理」「处理中」「已可检索」「失败」中的一个；状态标签可以配色，但状态文字 MUST 可见。处理过程中的「抽字」「切块」「嵌入」「写入」以及轮询观察到的状态历史 MUST 以文本保留在可展开、收起的任务详情中，用户展开后可查看。状态历史按页面轮询观察到的顺序追加，MUST NOT 把没有观察到的中间状态或不存在的完成百分比当成事实。收起详情 MUST NOT 停止尚未完成任务的轮询。轮询之间被跳过的中间状态 MUST NOT 让页面停在旧状态、留白或一直加载。状态成为「已可检索」后，页面 MUST 以文本显示该文件名，并且不再显示「还没有文献。」文件名中的引号和 HTML 标签 MUST 按字面显示。`GET /api/v1/papers` MUST 只返回该用户状态已是「已可检索」的文献标识和文件名，MUST NOT 含片段原文、向量或其他用户的文件名。还没有已可检索的文献时，`data` MUST 为空数组。

#### Scenario: Library shows the task log

- **WHEN** 已登录用户在 `/library` 上传一份 PDF，处理进程做完，且用户展开任务详情
- **THEN** 页面常显「已可检索」，详情文本出现「抽字」「切块」「嵌入」「写入」，页面没有留白，也没有一直加载

#### Scenario: Skipped intermediate status does not stall the page

- **WHEN** 处理进程在页面两次轮询之间就从「待处理」走到「已可检索」，页面的第一次轮询只看到「已可检索」，用户展开任务详情
- **THEN** 页面常显「已可检索」，详情显示服务端返回的「抽字」「切块」「嵌入」「写入」，不停在「待处理」，不虚构曾观察到「处理中」，列表出现该文件名

#### Scenario: Library shows the uploaded filename

- **WHEN** 该任务的状态已成为「已可检索」
- **THEN** 文献库页面显示该文件名，并且不显示「还没有文献。」

#### Scenario: Filename is shown as text

- **WHEN** 已登录用户上传的 PDF 文件名含有引号和 HTML 标签，且任务已成为「已可检索」
- **THEN** 文献库页面原样显示这些字符，不把它们当作 HTML

#### Scenario: Collapsing task details keeps status live

- **WHEN** 用户收起尚在处理的任务详情，任务随后完成，再次展开详情
- **THEN** 收起期间当前状态仍更新到「已可检索」或「失败」，展开后仍可读取已返回的步骤和观察历史，收起和展开不产生重复上传
