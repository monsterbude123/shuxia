# subculture-actionable-empty-state

> L4-214
> 来源 Proposal: docs/specs/changes/06-26-subculture-ux-redesign/proposal.md
> 状态: draft
> 类型: NEW

系统 SHALL 在亚文化库右栏未选中条目、列表筛选无结果、库全空三种空态场景渲染可操作引导卡片（替代纯文字"未选择条目"），每卡包含「最近导入 / 示例包 / 快速操作」三类引导，满足 ui-ux-pro-max `Empty States: Show helpful message and action` 法则（Medium 严重度）。

## ADDED Requirements

### Requirement: 右栏未选中态引导卡

当用户进入库页但未选中任何条目时，右栏 SHALL 渲染引导卡片（替代纯文字"未选择条目"），引导用户开始操作。

#### Scenario: 未选中条目显示引导卡

- **GIVEN** 用户导航到 `/subculture-library` 且 URL 无 `entry` query
- **WHEN** 右栏渲染
- **THEN** 右栏 SHALL 渲染 `EmptyStateGuide` 引导卡片
- **AND** 卡片 SHALL 包含三段：「快速操作」「最近导入」「示例包」
- **AND** SHALL NOT 显示纯文字"未选择条目 / 点击中栏条目查看详情与解析对比"
- **AND** SHALL NOT 渲染 ParseDiffPanel

#### Scenario: 快速操作段

- **GIVEN** 引导卡渲染完成
- **WHEN** 用户查看「快速操作」段
- **THEN** SHALL 显示至少 3 个操作入口：「导入新包」（主 CTA，橙色按钮）/「新建条目」（次按钮）/「打开命令面板 ⌘K」（次按钮）
- **AND** 点击「导入新包」SHALL 导航到 `/import`
- **AND** 点击「新建条目」SHALL 在右栏切换为新建条目编辑表单
- **AND** 点击「打开命令面板 ⌘K」SHALL 唤起命令面板（详见 L4-210）

#### Scenario: 最近导入段

- **GIVEN** 用户过去 7 天内导入过 2 个包
- **WHEN** 渲染「最近导入」段
- **THEN** SHALL 列出最近导入的包（最多 3 个），每项显示包名 + 导入时间 + 条目数
- **AND** 点击某包 SHALL 导航到 `/subculture-library?package={pkg-id}` 并选中该包筛选
- **AND** 若 7 天内无导入记录，SHALL 显示"暂无最近导入，点击「导入新包」开始"提示
- **AND** 数据来源 SHALL 复用现有包列表 API（按 `created_at` 倒序取前 3），SHALL NOT 新增端点

#### Scenario: 示例包段

- **GIVEN** 引导卡渲染完成
- **WHEN** 用户查看「示例包」段
- **THEN** SHALL 显示 1-2 个示例包入口（如"赛博朋克2077 示例" / "古风仙侠示例"）
- **AND** 每个示例 SHALL 包含简短描述（如"包含 32 个术语、8 个梗，适合演示解析对比"）
- **AND** 点击示例 SHALL 导航到该示例包的库筛选视图
- **AND** 若无内置示例包，SHALL 隐藏该段（不留空白）

### Requirement: 列表筛选无结果引导

当中栏 KPI 卡列表因筛选条件无匹配条目时，中栏 SHALL 渲染筛选无结果引导卡（区别于右栏未选中态）。

#### Scenario: 筛选无结果

- **GIVEN** 用户在「包」组选中「玄黄界基础设定」，在「类型」组选中「梗」，但该包无梗条目
- **WHEN** 中栏渲染
- **THEN** 中栏 SHALL 显示筛选无结果引导卡
- **AND** 引导卡 SHALL 显示"当前筛选无匹配条目"主文案
- **AND** SHALL 显示当前筛选条件摘要（"包: 玄黄界基础设定 / 类型: 梗"）
- **AND** SHALL 提供两个操作：「清除筛选」（主按钮）/「导入含梗的包」（次按钮）
- **AND** SHALL NOT 显示空白区域或 `undefined`

#### Scenario: 清除筛选恢复列表

- **GIVEN** 中栏显示筛选无结果引导卡
- **WHEN** 用户点击「清除筛选」按钮
- **THEN** URL SHALL 移除 `package` 与 `type` query
- **AND** chip 行 SHALL 重置为「全部」+「全部」选中
- **AND** 中栏 SHALL 重新渲染全部条目列表
- **AND** 引导卡 SHALL 消失

#### Scenario: 搜索关键词无结果

- **GIVEN** 用户通过命令面板搜索 "notexist123" 跳转到库页
- **WHEN** 中栏无匹配条目
- **THEN** 中栏 SHALL 显示搜索无结果引导卡
- **AND** 引导卡 SHALL 显示"未找到包含 'notexist123' 的条目"
- **AND** SHALL 提供「清除搜索」按钮（移除 `?q=notexist123`）与「导入新包」按钮
- **AND** SHALL NOT 显示与筛选无结果引导卡完全相同的文案（区分场景）

### Requirement: 库全空引导

当亚文化库完全无任何条目（首次使用或全删除后）时，SHALL 渲染库全空引导卡，引导用户完成首次导入。

#### Scenario: 首次使用空库

- **GIVEN** 亚文化库 `subculture_library` 表为空（0 条记录）
- **WHEN** 用户导航到 `/subculture-library`
- **THEN** 中栏 SHALL 显示库全空引导卡（占据中栏主要区域）
- **AND** 右栏 SHALL NOT 渲染右栏未选中态引导卡（避免双引导卡冲突）
- **AND** 引导卡 SHALL 显示欢迎文案"欢迎使用亚文化库，开始导入第一个包"
- **AND** SHALL 提供分步引导：1.导入包 → 2.自动提取条目 → 3.解析对比审计
- **AND** 主 CTA「导入新包」SHALL 突出显示（橙色大按钮）

#### Scenario: 空库引导卡操作

- **GIVEN** 库全空引导卡渲染
- **WHEN** 用户点击「导入新包」
- **THEN** SHALL 导航到 `/import`
- **AND** ImportView 的 D7 串行流程 SHALL 不受影响
- **AND** 导入完成后跳回库页时，引导卡 SHALL 消失（因库已非空）

#### Scenario: 空库 chip 行状态

- **GIVEN** 库全空
- **WHEN** chip 行渲染
- **THEN** 「包」组 SHALL 仅显示「全部」chip（灰色不可点击，因无包）
- **AND** 「类型」组 SHALL 显示 5 个 chip 均为"· 0"灰色不可点击
- **AND** SHALL NOT 隐藏 chip 行（保持结构一致）

### Requirement: 引导卡视觉规范

引导卡 SHALL 遵循 Data-Dense Dashboard + Minimal & Direct 风格，SHALL NOT 使用过度装饰或插画。

#### Scenario: 视觉风格

- **GIVEN** 任意空态引导卡渲染
- **WHEN** 用户查看卡片
- **THEN** 卡片 SHALL 使用浅紫背景 `#FAF5FF` 或白色 + 紫色描边
- **AND** 主文案 SHALL 使用大字号（≥ 18px）+ 加粗
- **AND** 操作按钮 SHALL 使用紫色 `#7C3AED` 或橙色 `#F97316`（主 CTA）
- **AND** SHALL NOT 使用大型插画或 emoji 占位（保持 Data-Dense 风格）
- **AND** SHALL 可使用小尺寸 SVG 图标作为视觉辅助（如 `PackageIcon` 表示导入）

#### Scenario: 引导卡响应式

- **GIVEN** 视口宽度 < 1024px
- **WHEN** 引导卡渲染
- **THEN** 引导卡 SHALL 占满中栏宽度
- **AND** 三段（快速操作 / 最近导入 / 示例包）SHALL 垂直堆叠（非横向并排）
- **AND** 按钮 SHALL 全宽显示（便于触摸点击）

### Requirement: 引导卡与命令面板联动

引导卡中的「打开命令面板」入口 SHALL 与 L4-210 命令面板联动，提供一致的快捷操作路径。

#### Scenario: 从引导卡唤起命令面板

- **GIVEN** 右栏显示未选中态引导卡
- **WHEN** 用户点击「打开命令面板 ⌘K」按钮
- **THEN** 系统 SHALL 唤起命令面板（与 `Cmd+K` 等价）
- **AND** 命令面板「操作」组 SHALL 优先展示库页可用操作
- **AND** 引导卡 SHALL 保持显示（命令面板关闭后仍可见）

#### Scenario: 引导卡提示快捷键

- **GIVEN** 引导卡渲染
- **WHEN** 用户查看「打开命令面板」按钮
- **THEN** 按钮文字 SHALL 包含 `⌘K` 或 `Ctrl+K` 提示（根据平台）
- **AND** 鼠标悬浮按钮 SHALL 显示 tooltip"快捷键 Cmd+K / Ctrl+K"
- **AND** SHALL 满足 ui-ux-pro-max `Keyboard Navigation` 法则可发现性

## Open Questions

- 「最近导入」数据是否需要持久化用户导入历史？还是仅基于包 `created_at` 字段推断？建议后者（不动后端），若包未删除则 `created_at` 即导入时间。
- 「示例包」是否需要预置在仓库内（如 `examples/` 目录）？建议列为 Non-Goal，初版若无示例包则隐藏该段，后续 P2 提供。
- 空库引导卡是否应自动检测并提示"检测到您已安装示例包，是否导入"？建议 Non-Goal，避免隐式行为。
