## MODIFIED Requirements

### Requirement: The shell exposes two empty entries

根页面 MUST 返回 HTTP 200 的 HTML，且包含文本 `文献引路`、`文献库` 和 `阅读助手`。文献库和阅读助手 SHALL 继续使用现有的两个入口。未登录访问文献库或阅读助手 MUST 进入登录页，且在认证前不得显示文献、上传或提问控件。登录后各入口的可用功能与空状态遵循对应的文献库和阅读助手规格。

#### Scenario: Open the root page

- **WHEN** 客户端请求 `GET /`
- **THEN** 响应为 HTTP 200 的 HTML，且包含 `文献引路`、`文献库` 和 `阅读助手`

#### Scenario: Open either entry

- **WHEN** 未登录访问者打开文献库入口或阅读助手入口
- **THEN** 进入登录页，认证前不显示文献、文件上传或提问控件
