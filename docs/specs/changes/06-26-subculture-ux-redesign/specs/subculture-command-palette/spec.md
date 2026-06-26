# subculture-command-palette

> L4-210
> 来源 Proposal: docs/specs/changes/06-26-subculture-ux-redesign/proposal.md
> 状态: draft
> 类型: NEW

系统 SHALL 提供全局命令面板（`Cmd+K` / `Ctrl+K` 唤起），跨亚文化库 / 包详情 / 导入页统一入口，以搜索 / 跳转 / 操作三合一替代双搜索框与按钮平铺，全键盘可达，且后续工作台 / 写作页可复用。

## ADDED Requirements

### Requirement: 全局唤起与作用域

命令面板 SHALL 在亚文化域任意路由（`/subculture-library` / `/packages/{id}` / `/import`）通过 `Cmd+K`（macOS）或 `Ctrl+K`（Windows/Linux）全局唤起，并支持鼠标点击顶栏入口按钮作为兜底。

#### Scenario: macOS 唤起命令面板

- **GIVEN** 用户位于 `/subculture-library` 且焦点不在 input/textarea
- **WHEN** 用户按下 `Cmd+K`
- **THEN** 系统 SHALL 在视口中央渲染命令面板浮层（modal）
- **AND** 浮层 SHALL 顶部显示单一搜索输入框并自动获得焦点
- **AND** 输入框下方 SHALL 显示三段分组：「跳转」「搜索」「操作」，初始显示最近可用的项
- **AND** 背景 SHALL 出现半透明遮罩，但 SHALL NOT 完全遮挡底层页面内容

#### Scenario: Windows/Linux 唤起命令面板

- **GIVEN** 用户位于 `/packages/pkg-001` 详情页
- **WHEN** 用户按下 `Ctrl+K`
- **THEN** 系统 SHALL 渲染与 macOS 等价的命令面板浮层
- **AND** 面板内容 SHALL 随当前路由上下文调整（在包详情页优先展示该包相关操作）

#### Scenario: 在 input/textarea 中按键不触发

- **GIVEN** 用户焦点在某个 `<input>` 或 `<textarea>` 内
- **WHEN** 用户按下 `Cmd+K` / `Ctrl+K`
- **THEN** 系统 SHALL NOT 唤起命令面板
- **AND** 浏览器默认行为 SHALL 被保留（不阻止）

#### Scenario: 鼠标点击顶栏入口唤起

- **GIVEN** 顶栏渲染单一主 CTA 区与命令面板入口按钮（含 `Cmd+K` 提示文字）
- **WHEN** 用户点击命令面板入口按钮
- **THEN** 系统 SHALL 渲染与快捷键等价的命令面板浮层
- **AND** 入口按钮 SHALL 在亚文化域三个路由均可见

### Requirement: 三段分组与无历史项

面板 SHALL 仅展示「跳转」「搜索」「操作」三段分组，SHALL NOT 包含「最近操作」历史项（保持简单，避免状态污染）。

#### Scenario: 初始空查询展示三段

- **GIVEN** 命令面板已唤起且输入框为空
- **WHEN** 渲染面板内容
- **THEN** SHALL 显示三个分组标题：「跳转」「搜索」「操作」
- **AND** 「跳转」组 SHALL 列出：亚文化库 / 导入新包 / 当前包详情（若在包页）
- **AND** 「搜索」组 SHALL 列出：搜索亚文化条目 / 搜索亚文化包
- **AND** 「操作」组 SHALL 列出当前路由可用操作（库页：新建条目 / 批量导出；包页：解析对比 / 重新解析 / 提取到库 / 删除包；导入页：选择文件导入）
- **AND** SHALL NOT 出现「最近」「历史」字样或分组

#### Scenario: 跳转项可被关键词过滤

- **GIVEN** 面板已打开，输入框为空
- **WHEN** 用户输入 "lib"
- **THEN** 三组 SHALL 实时过滤，仅保留名称或描述包含 "lib" 的项
- **AND** 「跳转 → 亚文化库」SHALL 保留（描述含 "library"）
- **AND** 无匹配的分组 SHALL 整组隐藏（不留空分组标题）

### Requirement: 跳转类命令

「跳转」组 SHALL 支持路由级跳转，选中后关闭面板并 `router.push` 到目标路由。

#### Scenario: 跳转到亚文化库

- **GIVEN** 面板打开，用户高亮「跳转 → 亚文化库」
- **WHEN** 用户按 `Enter` 或点击该项
- **THEN** 系统 SHALL 关闭命令面板
- **AND** SHALL 导航到 `/subculture-library`
- **AND** URL query SHALL 保持默认空状态（不携带旧路由的 query）

#### Scenario: 跳转到导入页

- **GIVEN** 用户高亮「跳转 → 导入新包」
- **WHEN** 用户按 `Enter`
- **THEN** 系统 SHALL 关闭面板并导航到 `/import`
- **AND** ImportView 的 D7 串行流程 SHALL 不受影响（不自动触发导入）

### Requirement: 搜索类命令联动

「搜索」组选中后 SHALL 将关键词带入目标页面的搜索状态，复用现有筛选逻辑而非新增后端端点。

#### Scenario: 搜索亚文化条目带关键词跳转

- **GIVEN** 用户在面板输入 "edgerunner" 并高亮「搜索 → 搜索亚文化条目」
- **WHEN** 用户按 `Enter`
- **THEN** 系统 SHALL 关闭面板
- **AND** SHALL 导航到 `/subculture-library?q=edgerunner`
- **AND** 库页中栏条目列表 SHALL 以 "edgerunner" 为关键词过滤（名称 / `content.entries[].key|value` / `tags` 任一命中）
- **AND** URL query `q` SHALL 可被刷新保留

#### Scenario: 搜索亚文化包带关键词跳转

- **GIVEN** 用户在面板输入 "玄黄" 并高亮「搜索 → 搜索亚文化包」
- **WHEN** 用户按 `Enter`
- **THEN** 系统 SHALL 导航到 `/subculture-library?package_q=玄黄`
- **AND** 顶栏筛选 chip 行 SHALL 高亮匹配包名含 "玄黄" 的 chip

### Requirement: 操作类命令触发对应动作

「操作」组 SHALL 根据当前路由上下文触发对应操作，复用 `subculture-action-overflow` 的操作集合，不重复实现业务逻辑。

#### Scenario: 在库页触发新建条目

- **GIVEN** 用户位于 `/subculture-library` 且面板已打开
- **WHEN** 用户高亮「操作 → 新建条目」并按 `Enter`
- **THEN** 系统 SHALL 关闭面板
- **AND** SHALL 在右栏详情区进入新建条目编辑表单（与点击 KPI 卡片编辑等价）
- **AND** SHALL NOT 调用后端 API，仅切换 UI 状态

#### Scenario: 在包详情页触发解析对比

- **GIVEN** 用户位于 `/packages/pkg-001` 且面板已打开
- **WHEN** 用户高亮「操作 → 解析对比」并按 `Enter`
- **THEN** 系统 SHALL 关闭面板
- **AND** SHALL 导航到 `/packages/pkg-001?view=diff`（D8 URL 状态扩展）
- **AND** ParseDiffPanel SHALL 以 split-view 渲染

#### Scenario: 在包详情页触发删除包（危险操作二次确认）

- **GIVEN** 用户位于 `/packages/pkg-001` 且面板已打开
- **WHEN** 用户高亮「操作 → 删除包」并按 `Enter`
- **THEN** 系统 SHALL 关闭面板
- **AND** SHALL 弹出二次确认弹窗（"删除后不可恢复，确认删除包 pkg-001？"）
- **AND** SHALL NOT 直接调用 DELETE API（危险操作必须经 `subculture-action-overflow` 同款确认流程）

### Requirement: 键盘导航全可达

面板内所有交互 SHALL 全键盘可达，符合 ui-ux-pro-max `Keyboard Navigation` 法则（High 严重度）。

#### Scenario: 上下键切换高亮

- **GIVEN** 面板已打开且三段分组共显示 8 项
- **WHEN** 用户按 `↓` 三次
- **THEN** 高亮 SHALL 从第一项移动到第四项
- **AND** 高亮项 SHALL 有明显视觉指示（紫色背景 + 左侧色条）
- **AND** 面板 SHALL 自动滚动以保证高亮项可见

#### Scenario: 跨分组跳转

- **GIVEN** 高亮项位于「跳转」组最后一项
- **WHEN** 用户按 `↓`
- **THEN** 高亮 SHALL 移动到「搜索」组第一项
- **AND** SHALL NOT 停留在原组

#### Scenario: Esc 关闭面板

- **GIVEN** 面板已打开
- **WHEN** 用户按 `Esc`
- **THEN** 系统 SHALL 关闭面板
- **AND** 焦点 SHALL 回到唤起前的元素
- **AND** 底层页面状态 SHALL 保持不变（不触发任何跳转 / 操作）

#### Scenario: Tab 在输入框与列表间切换

- **GIVEN** 面板已打开，焦点在搜索输入框
- **WHEN** 用户按 `Tab`
- **THEN** 焦点 SHALL 移动到列表第一项
- **AND** 再次按 `Shift+Tab` SHALL 回到输入框
- **AND** SHALL NOT 跳出面板到背景页面

### Requirement: 全局单例与可复用

命令面板组件 SHALL 设计为全局单例挂载（App.vue 根级），亚文化域三路由复用同一实例，后续工作台 / 写作页扩展时只需注册命令项。

#### Scenario: 跨路由切换面板状态隔离

- **GIVEN** 用户在 `/subculture-library` 打开面板输入 "edge"
- **WHEN** 用户不关闭面板直接通过地址栏跳转到 `/packages/pkg-001`
- **THEN** 面板 SHALL 自动关闭
- **AND** 再次唤起时输入框 SHALL 为空（不保留跨路由的输入历史）
- **AND** 「操作」组 SHALL 刷新为包详情页上下文

#### Scenario: 组件挂载位置

- **GIVEN** 应用启动
- **WHEN** 渲染 App.vue 根组件
- **THEN** `CommandPalette.vue` SHALL 挂载在根级，而非各业务页面内
- **AND** 命令项注册 SHALL 通过 composable（如 `useCommandRegistry()`）注入，业务页面 onMounted 时注册、onUnmounted 时注销

## Open Questions

- 命令面板是否需要 fuzzy match（如 `subcommand` 输入 "scmd" 命中）？proposal 未明确，建议列为 P2 优化项，初版用 `includes` 子串匹配。
- `?q=` 与现有 `useSubcultureLibrary` store 的 query key 是否冲突？需在 design.md 确认 key 命名空间（建议 `q` 用于条目搜索，`package_q` 用于包搜索，与 D8 既有 `package` / `entry` / `tab` / `source_doc_file` 不冲突）。
