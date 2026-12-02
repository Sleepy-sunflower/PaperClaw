## MODIFIED Requirements

### Requirement: Consistent authenticated workspace

登录后的文献库和阅读助手 SHALL 使用统一的导航区和主内容区。主导航 MUST 只含「文献库」和「阅读助手」。阅读助手内部 MUST 提供「提问」与「助手管理」两个页签，分别对应 `/reader` 和 `/reader/manage`。点击主导航中的「阅读助手」进入 `/reader`，直接打开地址或使用浏览器返回、前进时 MUST 显示与地址对应的页签。在两个页签中，主导航 MUST 均将「阅读助手」标记为当前工作区。当前主入口和当前页签 MUST 同时有视觉标记和可供辅助技术识别的标记，且页签可用键盘导航。

桌面侧栏 MUST 固定在可视区域内，底部在登出按钮上方显示当前用户名。主内容出现长消息、长列表、编辑表单或 PDF 预览时，MUST 只在右侧滚动，侧栏、用户名及登出的位置保持稳定。窄屏 SHALL 在内容上方提供导航、用户名和登出，保持页签与主内容控件可达。页面 SHALL 采用统一的浅色背景、字体层次和控件样式。

#### Scenario: Navigate between authenticated pages

- **WHEN** 已登录用户从文献库进入阅读助手，再点击「助手管理」页签
- **THEN** 主导航只显示两个入口，进入阅读助手时默认打开「提问」，切换页签后主导航仍标记「阅读助手」，页签当前状态可辨认

#### Scenario: Reader tabs follow their existing URLs

- **WHEN** 已登录用户直接打开 `/reader/manage`，再用键盘切换到「提问」，随后使用浏览器返回和前进
- **THEN** 管理页签能直接打开，切换后地址为 `/reader`，返回和前进时地址、页签选中状态和内容一致

#### Scenario: Unauthenticated visitor sees only authentication

- **WHEN** 未登录访问者打开 `/library`、`/reader` 或 `/reader/manage`
- **THEN** 进入 `/login`，认证前不显示受保护的文献、问答或提示词，不显示登录后的产品大标题、导航或登出

#### Scenario: Long workspace content scrolls independently of the sidebar

- **WHEN** 桌面浏览器中的对话、管理表单或 PDF 内容超过视口高度，用户滚动右侧到页面末尾并返回顶部
- **THEN** 左栏和用户名、登出的视口位置保持稳定，登出仍可操作

#### Scenario: Narrow workspace keeps management controls reachable

- **WHEN** 用户在 320 CSS 像素宽的视口打开阅读助手并切换到助手管理
- **THEN** 顶部导航、用户名、登出、页签与表单控件均可到达，页面无需横向滚动

## ADDED Requirements

### Requirement: Agent editing uses the space below its item

点击「编辑 Agent」后，编辑表单 SHALL 在对应 Agent 条目下方紧接着展开，置于 Agent 区内和 Skill 区之前。表单 MUST 使用 Agent 列表内容区的可用宽度，名称、角色提示词等主要输入可在该区域内伸展。窄屏时绑定控件与保存、取消按钮 MUST 换行或纵向排列，长提示词、名称及文件名 MUST 保持可读，不使页面横向溢出。打开时焦点 MUST 进入表单，关闭后回到仍可操作的编辑按钮或附近标题。Skill 的编辑表单仍归在 Skill 区内。

#### Scenario: The chosen agent expands above the skill list

- **WHEN** 同一页列有多项 Agent 和 Skill，用户通过键盘或指针点击其中一个「编辑 Agent」
- **THEN** 对应表单紧邻该 Agent 的条目，位于 Skill 区之前，正确载入其内容并获得焦点。切换编辑目标时正确显示新目标的表单

#### Scenario: The agent editor uses the available width

- **WHEN** 用户分别在桌面和 320 CSS 像素宽的视口编辑包含长文本的 Agent
- **THEN** 桌面表单跨越整行，名称和角色提示词可充分利用可用宽度。窄屏中所有绑定控件、保存和取消按钮仍可操作，页面没有横向滚动
