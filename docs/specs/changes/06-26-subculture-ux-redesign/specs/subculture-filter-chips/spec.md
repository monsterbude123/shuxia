# subculture-filter-chips

> L4-213
> 来源 Proposal: docs/specs/changes/06-26-subculture-ux-redesign/proposal.md
> 状态: draft
> 类型: MODIFIED
> 前置能力: subculture-library-browse (L4-201, 左栏包/分类树) → 本能力改为顶部 chip 行

SubcultureLibrary 页面 SHALL 取消左栏包/分类树，改为顶部 filter chip 行（类 Notion），按「包维度」与「类型维度」两组 chip 横向排列，消除"包与分类视觉同权"问题，影响中栏 KPI 卡列表过滤，并保留 D8 URL 状态同步。

## MODIFIED Requirements

### Requirement: 顶部 chip 行替代左栏树

> 来源: frontend/src/views/subculture/SubcultureLibrary.vue 左栏（L4-201 包/分类树 2fr）
> 变更: 删除左栏，改为顶部 filter chip 行，分「包」组与「类型」组横向排列

#### Scenario: 默认渲染 chip 行

- **GIVEN** 用户导航到 `/subculture-library`
- **WHEN** 页面渲染完成
- **THEN** 顶栏下方 SHALL 渲染 filter chip 行
- **AND** SHALL NOT 渲染左栏包/分类树
- **AND** chip 行 SHALL 分两组：「包」组（左侧）+「类型」组（右侧）
- **AND** 「包」组 SHALL 包含 chip：全部 / 玄黄界基础设定 / 万古余烬 / 手工条目
- **AND** 「类型」组 SHALL 包含 chip：全部 / 术语 / 梗 / 风格 / 参考 / 圈层
- **AND** 默认 SHALL 选中「包」组的「全部」与「类型」组的「全部」

#### Scenario: 包维度与类型维度视觉区分

- **GIVEN** chip 行渲染
- **WHEN** 用户查看两组 chip
- **THEN** 「包」组 chip SHALL 使用统一中性色（灰底 + 包名文字）
- **AND** 「类型」组 chip SHALL 使用对应 5 色（与 L4-212 类型徽章配色一致：术语蓝 / 梗橙 / 风格紫 / 参考绿 / 圈层黄）
- **AND** 两组之间 SHALL 有明确视觉分隔（如分隔线或间距）
- **AND** 每组前 SHALL 显示组标题"包" / "类型"（小字号灰色）
- **AND** SHALL 满足 ui-ux-pro-max `Use icons/text in addition to color` 法则（类型 chip 含图标 + 文字，非仅颜色）

#### Scenario: 单选语义

- **GIVEN** 「包」组当前选中「全部」
- **WHEN** 用户点击「玄黄界基础设定」chip
- **THEN** 「玄黄界基础设定」chip SHALL 切换为选中态（紫色背景或描边）
- **AND** 「全部」chip SHALL 切换为非选中态
- **AND** 「包」组内 SHALL 仅一个 chip 选中（单选语义）
- **AND** 中栏 KPI 卡列表 SHALL 实时过滤为该包的条目

#### Scenario: 包与类型组合筛选

- **GIVEN** 「包」组选中「玄黄界基础设定」，「类型」组选中「全部」
- **WHEN** 用户点击「类型」组的「梗」chip
- **THEN** 「梗」chip SHALL 选中，「全部」chip SHALL 取消选中
- **AND** 中栏列表 SHALL 过滤为 `source_package_id=玄黄界基础设定 AND type=meme` 的条目
- **AND** URL SHALL 更新为 `?package=pkg-001&type=meme`（D8 扩展）

### Requirement: 类型 chip 配色与图标联动（Q3）

类型组 5 个 chip SHALL 复用 L4-212 KPI 卡类型徽章的配色与图标，保证视觉一致性。

#### Scenario: 类型 chip 配色一致

- **GIVEN** 「类型」组渲染 5 个 chip
- **WHEN** 用户查看每个 chip
- **THEN** 「术语」chip 选中态 SHALL 使用蓝色 `#3B82F6` + `Tag` 图标 + "术语"文字
- **AND** 「梗」chip 选中态 SHALL 使用橙色 `#F97316` + `Zap` 图标 + "梗"文字
- **AND** 「风格」chip 选中态 SHALL 使用紫色 `#7C3AED` + `Palette` 图标 + "风格"文字
- **AND** 「参考」chip 选中态 SHALL 使用绿色 `#10B981` + `Bookmark` 图标 + "参考"文字
- **AND** 「圈层」chip 选中态 SHALL 使用黄色 `#EAB308` + `Users` 图标 + "圈层"文字
- **AND** 未选中态 SHALL 使用中性灰色，仅选中态显示对应颜色

#### Scenario: chip 计数显示

- **GIVEN** 「玄黄界基础设定」包下有 32 个术语、8 个梗、15 个风格、5 个参考、3 个圈层
- **WHEN** 「包」组选中「玄黄界基础设定」
- **THEN** 「类型」组每个 chip SHALL 显示对应计数（如"术语 · 32"）
- **AND** 计数为 0 的 chip SHALL 显示为灰色不可点击（如该包无梗则"梗 · 0"灰色）
- **AND** SHALL NOT 隐藏计数为 0 的 chip（保持 5 类型结构完整）

### Requirement: 包 chip 数据来源

包组 chip SHALL 基于现有 `GET /api/v1/subculture/packages` 列表动态生成，SHALL NOT 新增后端端点。

#### Scenario: 包列表加载

- **GIVEN** 用户进入库页
- **WHEN** filter chip 行渲染
- **THEN** 「包」组 SHALL 调用现有 `GET /api/v1/subculture/packages` 获取包列表
- **AND** 每个包 SHALL 渲染为一个 chip（chip 文字 = 包名）
- **AND** SHALL 额外渲染「全部」chip（默认选中）与「手工条目」chip（筛选 `source_package_id=null`）
- **AND** 包数量为 0 时 SHALL 仅显示「全部」+「手工条目」

#### Scenario: 包名过长截断

- **GIVEN** 某包名"玄黄界基础设定与世界观详解（含术语/梗/风格全套）"（超长）
- **WHEN** 渲染该包 chip
- **THEN** chip 文字 SHALL 截断显示（如"玄黄界基础设定与世界观详解..."）
- **AND** 鼠标悬浮 SHALL 显示完整包名 tooltip
- **AND** 截断 SHALL NOT 破坏 chip 行整体布局

### Requirement: chip 行响应式

chip 行 SHALL 在窄屏自动换行或横向滚动，SHALL NOT 强制单行导致溢出。

#### Scenario: 窄屏换行

- **GIVEN** 视口宽度 < 1024px 且包数量 > 5
- **WHEN** 渲染 chip 行
- **THEN** chip 行 SHALL 自动换行（多行排列）
- **AND** SHALL NOT 强制单行横向滚动
- **AND** 「包」组与「类型」组 SHALL 仍可视觉区分（组标题保留）

#### Scenario: 包数量过多横向滚动

- **GIVEN** 视口宽度 ≥ 1024px 且包数量 > 10（chip 总宽度超过视口）
- **WHEN** 渲染 chip 行
- **THEN** chip 行 SHALL 横向滚动（不换行）
- **AND** SHALL 显示左右滚动指示箭头
- **AND** 「类型」组 SHALL 固定在右侧（不随「包」组滚动）

### Requirement: URL 状态同步（D8 扩展）

chip 选中状态 SHALL 双向同步到 URL query，支持分享与刷新保留。

#### Scenario: 选 chip 写入 URL

- **GIVEN** 用户在「包」组选中「玄黄界基础设定」
- **WHEN** chip 选中态变化
- **THEN** URL SHALL 更新为 `?package=pkg-001`
- **AND** SHALL 使用 `router.replace`（不污染 history）
- **AND** 刷新页面 SHALL 自动恢复「玄黄界基础设定」选中态

#### Scenario: 类型筛选写入 URL

- **GIVEN** 用户在「类型」组选中「梗」
- **WHEN** chip 选中态变化
- **THEN** URL SHALL 追加 `&type=meme`
- **AND** 刷新 SHALL 恢复「梗」chip 选中态
- **AND** 中栏列表 SHALL 恢复 `type=meme` 过滤

#### Scenario: 清空筛选

- **GIVEN** URL 为 `?package=pkg-001&type=meme`
- **WHEN** 用户点击「包」组的「全部」chip
- **THEN** URL SHALL 移除 `package` query，变为 `?type=meme`
- **AND** 「包」组 SHALL 选中「全部」
- **AND** 中栏列表 SHALL 仅按 `type=meme` 过滤（不限制包）

#### Scenario: 反向跳转预筛选

- **GIVEN** 用户从 DocViewer"已被 N 个条目引用"徽标点击，URL 为 `/subculture-library?source_doc_file=glossary.md`
- **WHEN** 库页渲染
- **THEN** chip 行 SHALL NOT 自动选中某个包/类型 chip（`source_doc_file` 是独立维度）
- **AND** 中栏列表 SHALL 过滤为 `source_doc_file=glossary.md` 的条目
- **AND** 顶栏 SHALL 显示一个清除筛选 chip "来源文档: glossary.md ×"（独立于两组之外）

## Open Questions

- 「类型」组是否支持多选（如同时选「术语」+「梗」）？proposal 未明确，建议初版单选（与 L4-201 树节点单选语义一致），多选列为 P2。
- 「手工条目」chip 是否应归入「包」组？还是独立第三组？建议归入「包」组（语义为"无包来源"）。
- `source_doc_file` 筛选是否需要专用 chip 显示？建议是，作为独立清除 chip（见 scenario "反向跳转预筛选"）。
