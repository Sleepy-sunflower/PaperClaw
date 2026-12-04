## MODIFIED Requirements

### Requirement: Styled authentication and honest reader empty state

登录页 SHALL 使用与工作区一致的字体、颜色与表单样式，同时保留注册和登录两个可辨认的表单、输入标签与规则说明。它 MUST 遵守现有登录页不显示产品大标题和登录后菜单的约定。阅读助手 SHALL 沿用统一工作区，提供真实的提问入口及返回文献库的路径。没有已入库文献时 MUST 提示如何准备资料，并且页面 MUST NOT 显示可提交的提问控件、假回答、假检索结果或虚构统计。

#### Scenario: Authentication forms remain clear after restyling

- **WHEN** 访问者打开登录页并提交一个表单
- **THEN** 登录与注册区域均可辨认，输入有对应标签，规则可读，提交中和错误反馈属于正确表单且遵守既有认证行为

#### Scenario: Reader empty state does not imply implemented chat

- **WHEN** 已登录用户暂无已入库文献并进入阅读助手
- **THEN** 页面说明需先入库文献，提供返回文献库的入口，没有可提交的问题输入、模型回答或虚构文献
