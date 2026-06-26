# subculture-kpi-entry-card

> L4-212
> 来源 Proposal: docs/specs/changes/06-26-subculture-ux-redesign/proposal.md
> 状态: draft
> 类型: NEW

中栏条目列表 SHALL 将扁平的 key/value 行重构为 KPI 化卡片（Data-Dense Dashboard 风格），每卡显示「类型徽章（5 类型 5 色 + SVG 图标 + 文字）+ 来源包徽章 + 引用次数 sparkline + 最近操作时间」，所有 KPI 数据基于现有字段静态展示，SHALL NOT 新增后端端点。

## ADDED Requirements

### Requirement: 5 类型徽章配色（Q3 Color Only 法则）

类型徽章 SHALL 采用 5 色饱和方案，每个徽章 = 颜色 + SVG 图标 + 文字（满足 ui-ux-pro-max `Color Only` 法则 High 严重度），SHALL NOT 仅靠颜色区分类型。

#### Scenario: 5 类型徽章配色映射

- **GIVEN** 亚文化库存在 5 种类型条目
- **WHEN** 渲染类型徽章
- **THEN** 术语 `terminology` SHALL 使用蓝色 `#3B82F6` + 对应 SVG 图标（如 `Tag` 图标）+ 文字"术语"
- **AND** 梗 `meme` SHALL 使用橙色 `#F97316` + 对应 SVG 图标（如 `Zap` 图标）+ 文字"梗"
- **AND** 风格 `style` SHALL 使用紫色 `#7C3AED` + 对应 SVG 图标（如 `Palette` 图标）+ 文字"风格"
- **AND** 参考 `reference` SHALL 使用绿色 `#10B981` + 对应 SVG 图标（如 `Bookmark` 图标）+ 文字"参考"
- **AND** 圈层偏好 `preference` SHALL 使用黄色 `#EAB308` + 对应 SVG 图标（如 `Users` 图标）+ 文字"圈层"
- **AND** 每个徽章 SHALL 同时包含背景色、SVG 图标、文字三者，缺一不可

#### Scenario: 未知类型回退

- **GIVEN** 某条目 `type` 字段不在 5 种已知类型内（数据异常）
- **WHEN** 渲染类型徽章
- **THEN** SHALL 使用灰色 `#9CA3AF` + 默认 `QuestionMark` 图标 + 文字"未知"
- **AND** SHALL NOT 抛错或中断列表渲染
- **AND** SHALL 在控制台输出 warn 日志便于排查

#### Scenario: 色盲可达性

- **GIVEN** 用户为色盲（红绿色盲 / 蓝黄色盲）
- **WHEN** 查看 5 类型徽章
- **THEN** 用户 SHALL 能通过 SVG 图标形状区分类型（不依赖颜色）
- **AND** 用户 SHALL 能通过文字标签区分类型（不依赖颜色）
- **AND** 颜色 SHALL 作为辅助强调，非唯一区分维度

### Requirement: KPI 卡片信息层级

每张 KPI 卡 SHALL 按 Data-Dense Dashboard `KPI cards with large key metrics` 组织信息层级，主指标突出，次指标紧凑。

#### Scenario: 卡片完整信息展示

- **GIVEN** 条目 `edgerunner`（type=meme, source_package_id=pkg-001, referenced_count=5, updated_at=2026-06-26T10:00:00Z, name="赛博朋克2077 · 梗"）
- **WHEN** 渲染 KPI 卡
- **THEN** 卡片左上角 SHALL 显示类型徽章（橙色 + Zap 图标 + "梗"）
- **AND** 卡片主标题 SHALL 显示条目名称"赛博朋克2077 · 梗"（大字号、加粗）
- **AND** 卡片次行 SHALL 显示来源包徽章（如 `pkg-001` 包名缩写或全名）
- **AND** 卡片右下角 SHALL 显示引用次数 sparkline + 数字 "5"
- **AND** 卡片底栏 SHALL 显示最近操作时间"2026-06-26 10:00"（相对时间或绝对时间）
- **AND** SHALL NOT 显示完整 `content.entries[]` JSON（点击进入右栏详情才展开）

#### Scenario: 高亮主指标

- **GIVEN** KPI 卡渲染完成
- **WHEN** 用户扫视卡片
- **THEN** 引用次数数字 SHALL 为卡片最大字号（≥ 20px）
- **AND** 类型徽章 SHALL 视觉权重次之
- **AND** 来源包徽章与时间 SHALL 为小字号辅助信息
- **AND** 所有同级卡片 SHALL 视觉权重一致（无单个卡异常突出）

### Requirement: 引用次数 sparkline 静态展示（Q2 不动后端）

引用次数 sparkline SHALL 基于现有 `referenced_count` 字段静态展示，SHALL NOT 调用新后端端点，SHALL NOT 模拟历史趋势数据。

#### Scenario: 引用次数大于 0 显示 sparkline

- **GIVEN** 条目 `referenced_count=5`
- **WHEN** 渲染 KPI 卡右下角
- **THEN** SHALL 显示一个 sparkline 微图（SVG 折线或柱状）
- **AND** sparkline 数据 SHALL 仅基于当前 `referenced_count` 单点静态绘制（无历史时间序列）
- **AND** 旁边 SHALL 显示数字 "5"
- **AND** SHALL NOT 调用 `GET /api/v1/subculture/entries/{id}/metrics` 等新端点

#### Scenario: 引用次数为 0

- **GIVEN** 条目 `referenced_count=0`（新建或从未被引用）
- **WHEN** 渲染 sparkline 区域
- **THEN** SHALL 显示灰色横线（占位 sparkline）+ 数字 "0"
- **AND** SHALL NOT 显示空 SVG 或 `undefined`
- **AND** 鼠标悬浮 SHALL 显示 tooltip"该条目尚未被任何文档引用"

#### Scenario: 引用次数缺失

- **GIVEN** 条目无 `referenced_count` 字段（历史数据或字段缺失）
- **WHEN** 渲染 sparkline 区域
- **THEN** SHALL 显示灰色横线 + 数字 "0"（回退为 0）
- **AND** SHALL NOT 显示 "NaN" 或 "undefined"
- **AND** SHALL NOT 调用后端补全字段

### Requirement: 来源包徽章

来源包徽章 SHALL 显示条目来源包名（或缩写），手工条目（无 `source_package_id`）SHALL 显示"手工"徽章。

#### Scenario: 包来源条目显示包徽章

- **GIVEN** 条目 `source_package_id="pkg-001"`，包名"玄黄界基础设定"
- **WHEN** 渲染来源包徽章
- **THEN** 徽章 SHALL 显示包名"玄黄界基础设定"（或合理截断）
- **AND** 鼠标悬浮 SHALL 显示完整包名 + 包 ID tooltip
- **AND** 点击徽章 SHALL 触发包筛选（详见 subculture-filter-chips L4-213）

#### Scenario: 手工条目显示手工徽章

- **GIVEN** 条目 `source_package_id=null`（手工创建）
- **WHEN** 渲染来源包徽章
- **THEN** SHALL 显示"手工"徽章（灰色 + `Edit` 图标 + 文字）
- **AND** SHALL NOT 显示空徽章或"null"
- **AND** 点击 SHALL NOT 触发包筛选

### Requirement: 卡片交互与选中态

KPI 卡 SHALL 支持点击选中、hover 高亮、多选复选框（与 L4-201 批量操作兼容），选中态符合 ui-ux-pro-max `Active State` 法则。

#### Scenario: 点击卡片选中

- **GIVEN** 中栏列表显示多张 KPI 卡
- **WHEN** 用户点击 `edgerunner` 卡片
- **THEN** 该卡 SHALL 显示选中态（紫色左边框 + 浅紫背景）
- **AND** 右栏 SHALL 渲染该条目详情（ParseDiffPanel split-view，详见 L4-211）
- **AND** URL SHALL 追加 `&entry=item-abc`（D8）
- **AND** 其他卡片 SHALL 保持默认态

#### Scenario: hover 高亮

- **GIVEN** 鼠标未悬浮任何卡片
- **WHEN** 用户将鼠标移到某卡片上
- **THEN** 该卡 SHALL 显示 hover 态（浅灰背景或紫色描边）
- **AND** 鼠标移出 SHALL 恢复默认态
- **AND** hover 态 SHALL NOT 触发右栏切换（仅点击才切换）

#### Scenario: 多选复选框

- **GIVEN** 中栏列表显示多张 KPI 卡
- **WHEN** 用户勾选 3 张卡的复选框
- **THEN** 底部 SHALL 出现批量操作栏（与 L4-201 兼容）
- **AND** 已勾选卡 SHALL 显示勾选态（紫色填充复选框）
- **AND** 单击卡片主体（非复选框）SHALL 仍触发右栏切换，但 SHALL NOT 取消已勾选状态

#### Scenario: 移动端卡片点击

- **GIVEN** 视口 < 1024px，中栏单栏显示
- **WHEN** 用户点击某 KPI 卡
- **THEN** 右栏抽屉 SHALL 滑入显示该条目详情
- **AND** 卡片选中态 SHALL 保持（抽屉关闭后仍可见）

### Requirement: 卡片列表虚拟滚动（性能）

当条目数 > 100 时，KPI 卡列表 SHALL 启用虚拟滚动，保证渲染性能。

#### Scenario: 大数据量虚拟滚动

- **GIVEN** 当前筛选条件下有 200 个条目
- **WHEN** 渲染中栏列表
- **THEN** SHALL 仅渲染可视区域内的 KPI 卡（约 10-20 张）
- **AND** 滚动 SHALL 流畅（FPS ≥ 50）
- **AND** SHALL NOT 一次性渲染全部 200 张卡导致卡顿

#### Scenario: 搜索后虚拟滚动重置

- **GIVEN** 列表虚拟滚动到第 50 项
- **WHEN** 用户在命令面板搜索 "edge" 触发过滤，结果剩 5 项
- **THEN** 列表 SHALL 重置滚动位置到顶部
- **AND** SHALL 渲染全部 5 项（无需虚拟滚动）
- **AND** 选中态 SHALL 清除（原选中项可能已不在结果中）

## Open Questions

- sparkline 是否需要支持点击跳转到"引用该条目的文档列表"？proposal 未提及，建议列为 P2，初版仅静态展示。
- KPI 卡是否需要支持用户自定义字段顺序（如把时间移到右上角）？建议 Non-Goal，保持一致布局。
- 类型徽章的 5 个 SVG 图标是否使用 Naive UI 内置 icon 还是自定义 SVG？建议优先用 Naive UI `n-icon` + 已有 icon 库，无则自定义。
