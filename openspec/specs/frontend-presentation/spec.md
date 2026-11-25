# frontend-presentation Specification

## Purpose

让个人研究者在统一、清晰、适合长时间使用的浅色界面中管理和阅读自己的文献。通过明确的页面层次、可辨认的状态、键盘操作与窄屏适配，使现有上传、预览、下载和删除功能易于发现和使用。

## Requirements

### Requirement: Consistent authenticated workspace

登录后的文献库与阅读助手 SHALL 使用统一的导航区和主内容区，展示产品标题与两个现有入口。当前入口 MUST 同时具有视觉选中状态和可被辅助技术识别的当前页标记。桌面侧栏底部 MUST 在登出按钮上方显示当前用户名；两页 MUST 可操作登出。窄屏 SHALL 在内容上方提供导航、用户名和登出，不遮挡主内容。页面 SHALL 采用统一的浅色背景、字体层次和控件样式。

#### Scenario: Navigate between authenticated pages

- **WHEN** 已登录用户在文献库与阅读助手之间切换
- **THEN** 两页共享相同导航和视觉样式，当前入口被正确标记，主内容与导航区域可区分，侧栏底部在登出上方显示当前用户名且登出仍可操作

#### Scenario: Unauthenticated visitor sees only authentication

- **WHEN** 未登录访问者打开 `/library` 或 `/reader`
- **THEN** 进入 `/login`，不闪现受保护的文件信息，不显示登录后的产品大标题、导航或登出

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

登录页 SHALL 使用与工作区一致的字体、颜色与表单样式，同时保留注册和登录两个可辨认的表单、输入标签与规则说明。它 MUST 遵守现有登录页不显示产品大标题和登录后菜单的约定。阅读助手 SHALL 在统一工作区内提供明确空状态及返回文献库的路径，并说明提问功能尚未开放；MUST NOT 展示可用的提问输入、假回答、假检索结果或虚构统计。

#### Scenario: Authentication forms remain clear after restyling

- **WHEN** 访问者打开登录页并提交一个表单
- **THEN** 登录与注册区域均可辨认，输入有对应标签，规则可读，提交中和错误反馈属于正确表单且遵守既有认证行为

#### Scenario: Reader empty state does not imply implemented chat

- **WHEN** 已登录用户进入尚未实现提问的阅读助手
- **THEN** 页面展示明确空状态和返回文献库入口，没有可提交的问题输入、模型回答或虚构文献

### Requirement: Layout remains usable at supported viewport boundaries

页面 SHALL 在 320 至 1440 CSS 像素宽度范围内保持主要内容和操作可读可达；页面级别 MUST 不因长文件名、表单、导航或确认框出现横向滚动。窄屏 SHALL 将文件元数据和操作换行排列。桌面浏览器放大至 200% 时 MUST 继续提供可达的导航、上传、文件操作和关闭预览入口。原 PDF 自身内容可以在阅读区域内滚动。

#### Scenario: Narrow viewport retains all library actions

- **WHEN** 在 320 CSS 像素宽的视口查看带长文件名的文献库、预览或删除确认
- **THEN** 页面无需横向滚动即可到达导航、上传、文件操作和确认控件，内容不互相覆盖

#### Scenario: Desktop zoom retains navigation and controls

- **WHEN** 桌面浏览器在 1440 CSS 像素初始宽度下放大至 200%
- **THEN** 布局适配可用空间，导航与主要操作仍可见或可纵向滚动到达，PDF 不被拉伸
