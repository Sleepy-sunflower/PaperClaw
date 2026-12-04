# frontend-presentation Specification

## Purpose

让个人研究者在统一、清晰、适合长时间使用的浅色界面中管理和阅读自己的文献。通过明确的页面层次、可辨认的状态、键盘操作与窄屏适配，使现有上传、预览、下载和删除功能易于发现和使用。

## Requirements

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

### Requirement: Readable file list and discoverable upload

文献库 SHALL 将页面标题、上传区域、任务反馈及文件列表分成可辨认的区域。上传控件 MUST 标明只接受 PDF 及 20 MiB 的大小上限。文件名 MUST 是每项的主要信息，大小以 B、KB、MB 等便于阅读的单位显示，页数、上传时间和处理状态为次要信息；四种状态 MUST 同时有文字标识，不能只靠颜色区分。每项 MUST 提供有文字或可访问名称的预览、下载和删除操作，不能仅在鼠标悬停后才能发现。文件名 MUST 仍作为文本呈现；截断时 MUST 有可用鼠标、触摸或键盘读取完整名称的方式。

#### Scenario: Scan a library containing all processing states

- **WHEN** 当前用户有待处理、处理中、已可检索和失败的文件并打开文献库
- **THEN** 上传入口与文件列表易于区分，每项包含文件名、大小、页数或「页数待确认」、上传时间和文字状态，并可找到三项文件操作

#### Scenario: Long filename remains readable and inert

- **WHEN** 文件名达到 200 个字符并包含引号或 HTML 标签
- **THEN** 文件名不挤掉元数据或操作，用户可读取完整名称，标签不被执行

### Requirement: Distinct loading empty and failure feedback

文件列表与文件操作 SHALL 以一致的反馈样式呈现加载、空、正常和错误状态。加载 MUST 有文字说明；空状态 MUST 提示上传第一份文献；失败 MUST 说明发生了什么、可能原因和可执行的下一步。列表或预览失败后 MUST 有可操作的重试入口。相关请求进行中 MUST 显示对应的操作状态，并阻止同一操作重复提交；预览或下载期间不相关文件的操作不能因单个文件请求而全部锁住。模态删除确认期间按确认框的焦点约束操作。错误 MUST 可被辅助技术发现，不能只用颜色表示。重试成功后 MUST 清除对应的过期错误。

#### Scenario: Loading and empty library have clear next steps

- **WHEN** 文件列表尚未返回，随后返回空数组
- **THEN** 页面先显示加载提示，再显示空状态与上传入口，不同时显示互相矛盾的正常或错误提示

#### Scenario: Failed list can recover visibly

- **WHEN** 文件列表请求失败，用户点击重试且新请求成功
- **THEN** 页面先显示含原因与下一步的错误，再恢复正确列表或空状态并移除旧错误

#### Scenario: Repeated action is blocked while its request is pending

- **WHEN** 用户已经提交上传或某文件的预览、下载、删除请求，响应尚未返回
- **THEN** 对应控件显示忙碌状态且再次操作不产生同一动作的重复请求；预览或下载进行中其他文件的独立操作仍然可用，删除确认期间焦点留在确认框内

### Requirement: Spacious in-page PDF reading

预览 SHALL 位于有明确标题的页面内阅读区域，保持文件名、关闭、当前页码及翻页操作易于识别。PDF MUST 按比例显示，翻页后 MUST 展示对应页；首页和末页的越界按钮 MUST 不可用。窄屏时工具栏 MUST 可换行，原文区域可在自身范围内滚动，不能迫使整个页面横向滚动。读取原件仍 MUST 使用当前 Bearer 令牌，关闭或替换预览后 MUST 释放旧临时对象地址。

#### Scenario: Read and turn pages of a real PDF

- **WHEN** 用户预览自己的一份至少两页的 PDF 并翻到下一页
- **THEN** 页面内可见真实 PDF 内容，页码和内容一起更新，翻页边界正确，关闭后阅读区域消失且旧对象地址被释放

#### Scenario: Failed PDF preview offers recovery

- **WHEN** 读取原件或绘制 PDF 失败
- **THEN** 阅读区域或其对应操作显示可发现的错误和重试方式，不永久停留在加载中，也不显示上一份文件为本次成功结果

### Requirement: Keyboard-accessible destructive confirmation

文件操作与表单 MUST 使用可通过键盘访问且有可访问名称的控件，键盘焦点 MUST 清楚可见。删除确认出现时 MUST 将焦点移入确认框，并把键盘焦点限制在框内；请求尚未提交时按 Escape 或取消 MUST 关闭确认且不发删除请求，并把焦点送回触发按钮。删除进行中 MUST 阻止重复确认；失败后 MUST 保留文件、显示错误并允许再次操作。成功后 MUST 把焦点移到仍然存在的邻近操作或列表标题。

#### Scenario: Cancel deletion using the keyboard

- **WHEN** 用户通过键盘打开删除确认、在确认框内切换焦点并按 Escape
- **THEN** 焦点没有离开确认框，关闭后回到原删除按钮，没有发出删除请求

#### Scenario: Delete failure retains a usable confirmation

- **WHEN** 用户确认删除而请求失败
- **THEN** 文件仍在，错误可被辅助技术发现，确认控件恢复可用且用户可重试或取消

### Requirement: Styled authentication and honest reader empty state

登录页 SHALL 使用与工作区一致的字体、颜色与表单样式，同时保留注册和登录两个可辨认的表单、输入标签与规则说明。它 MUST 遵守现有登录页不显示产品大标题和登录后菜单的约定。阅读助手 SHALL 沿用统一工作区，提供真实的提问入口及返回文献库的路径。没有已入库文献时 MUST 提示如何准备资料，并且页面 MUST NOT 显示可提交的提问控件、假回答、假检索结果或虚构统计。

#### Scenario: Authentication forms remain clear after restyling

- **WHEN** 访问者打开登录页并提交一个表单
- **THEN** 登录与注册区域均可辨认，输入有对应标签，规则可读，提交中和错误反馈属于正确表单且遵守既有认证行为

#### Scenario: Reader empty state does not imply implemented chat

- **WHEN** 已登录用户暂无已入库文献并进入阅读助手
- **THEN** 页面说明需先入库文献，提供返回文献库的入口，没有可提交的问题输入、模型回答或虚构文献

### Requirement: Layout remains usable at supported viewport boundaries

页面 SHALL 在 320 至 1440 CSS 像素宽度范围内保持主要内容和操作可读可达；页面级别 MUST 不因长文件名、表单、导航或确认框出现横向滚动。窄屏 SHALL 将文件元数据和操作换行排列。桌面浏览器放大至 200% 时 MUST 继续提供可达的导航、上传、文件操作和关闭预览入口。原 PDF 自身内容可以在阅读区域内滚动。

#### Scenario: Narrow viewport retains all library actions

- **WHEN** 在 320 CSS 像素宽的视口查看带长文件名的文献库、预览或删除确认
- **THEN** 页面无需横向滚动即可到达导航、上传、文件操作和确认控件，内容不互相覆盖

#### Scenario: Desktop zoom retains navigation and controls

- **WHEN** 桌面浏览器在 1440 CSS 像素初始宽度下放大至 200%
- **THEN** 布局适配可用空间，导航与主要操作仍可见或可纵向滚动到达，PDF 不被拉伸

### Requirement: Agent editing uses the space below its item

点击「编辑 Agent」后，编辑表单 SHALL 在对应 Agent 条目下方紧接着展开，置于 Agent 区内和 Skill 区之前。表单 MUST 使用 Agent 列表内容区的可用宽度，名称、角色提示词等主要输入可在该区域内伸展。窄屏时绑定控件与保存、取消按钮 MUST 换行或纵向排列，长提示词、名称及文件名 MUST 保持可读，不使页面横向溢出。打开时焦点 MUST 进入表单，关闭后回到仍可操作的编辑按钮或附近标题。Skill 的编辑表单仍归在 Skill 区内。

#### Scenario: The chosen agent expands above the skill list

- **WHEN** 同一页列有多项 Agent 和 Skill，用户通过键盘或指针点击其中一个「编辑 Agent」
- **THEN** 对应表单紧邻该 Agent 的条目，位于 Skill 区之前，正确载入其内容并获得焦点。切换编辑目标时正确显示新目标的表单

#### Scenario: The agent editor uses the available width

- **WHEN** 用户分别在桌面和 320 CSS 像素宽的视口编辑包含长文本的 Agent
- **THEN** 桌面表单跨越整行，名称和角色提示词可充分利用可用宽度。窄屏中所有绑定控件、保存和取消按钮仍可操作，页面没有横向滚动
