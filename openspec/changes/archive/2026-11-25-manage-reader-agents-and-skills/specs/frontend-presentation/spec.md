## MODIFIED Requirements

### Requirement: Consistent authenticated workspace

登录后的文献库、阅读助手和助手管理 SHALL 使用统一的导航区和主内容区，展示产品标题和相应入口。当前入口 MUST 同时具有视觉选中状态和可被辅助技术识别的当前页标记。桌面侧栏 MUST 固定在可视区域内，底部在登出按钮上方显示当前用户名。右侧出现长列表、长回答、编辑表单或原文预览时，滚动右侧内容 MUST 保持侧栏位置和高度稳定，用户名及登出保持可见且可操作。窄屏 SHALL 在内容上方提供导航、用户名和登出，保持主内容与控件可达。页面 SHALL 采用统一的浅色背景、字体层次和控件样式。

#### Scenario: Navigate between authenticated pages

- **WHEN** 已登录用户在文献库、阅读助手与助手管理之间切换
- **THEN** 各页共享相同导航和视觉样式，当前入口被正确标记，主内容与导航区域可区分，用户名和登出在对应布局中可操作

#### Scenario: Unauthenticated visitor sees only authentication

- **WHEN** 未登录访问者打开 `/library`、`/reader` 或 `/reader/manage`
- **THEN** 进入 `/login`，认证前不显示受保护的文件或提示词，不显示登录后的产品大标题、导航或登出

#### Scenario: Long workspace content scrolls independently of the sidebar

- **WHEN** 桌面浏览器中的主内容超过视口高度，用户滚动右侧到页面末尾并返回顶部
- **THEN** 只有主内容的滚动位置变化，左栏和用户名、登出的视口位置保持稳定，登出仍可操作

#### Scenario: Narrow workspace keeps management controls reachable

- **WHEN** 用户在 320 CSS 像素宽的视口打开助手管理或阅读助手，并滚动到表单底部
- **THEN** 顶部导航、用户名、登出与表单控件都可到达，页面无需横向滚动
