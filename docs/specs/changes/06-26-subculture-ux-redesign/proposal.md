# Proposal: 06-26-subculture-ux-redesign

> 创建日期: 2026-06-26
> 状态: draft → review → approved
> 合并自: `06-26-subculture-ux-refactor`（已整合后端 D1-D3 + 前端 D4-D9 推翻重做为 Command Center 两栏）
> 评估依据: ui-ux-pro-max 设计系统数据库 + 三路由截图 vision-audit 分析

## 变更演进说明

本变更为两轮迭代的合并结果：

1. **原 refactor**：完成后端基础（schema `source_doc_file` 迁移、双层存储、reparse 同步事务）+ 前端 Swiss 三栏骨架 + ParseDiffPanel 组件 + ImportView 串行流程 + URL 状态管理。后端 P1-P2 全部实现完毕，前端 P3-P6 Swiss 三栏也已完成。
2. **本轮 redesign**：vision-audit 发现 Swiss 三栏从未真正生效（全局侧栏挤入库主区、16+ 盒子垂直堆叠），用户反馈"整个交互不喜欢"。推翻 Swiss 三栏，改为 Command Center + Master-Detail-Diff 两栏模式。

**合并后**：后端工作（D1-D3）来自 refactor 且已实现完毕；前端工作（Command Center 两栏 + 命令面板 + KPI 卡 + chip 行 + 按钮收敛 + 空态引导）为本轮 redesign 的实现范围，所有 P1-P8 已完成。

---

## Why（为什么）

上一轮 Swiss 三栏重构（D4 `grid-template-columns: 2fr 6fr 4fr`）在 spec 上成立，但实际截屏（`debug/screenshots/subculture-ux-redesign/current-*.png`）经 vision-audit 分析后呈现的真相是：

1. **三栏从未真正生效** — `current-library.png` 显示库主界面被 16+ 个独立白色盒子**垂直堆叠**（顶栏 / 品牌区 / 统计卡 / 切换书籍 / 首页 / 创作流水线 P0-P4 / 工作台 / 亚文化包 / 设置 / 后端在线 / 按钮组 / 搜索包 / 包列表 / 分类列表 / 搜索条目 / 条目列表 / 未选择条目），没有任何 2fr 6fr 4fr 网格痕迹。全局 ShuXia 侧栏（首页/创作流水线/工作台/亚文化包/设置）**挤入库主区**，库自身的包/分类树被压缩到中段狭窄列。
2. **包详情顶部 9 个按钮一行平铺** — `current-package-detail.png` 显示"返回 / 验证 / 重新解析 / 依赖图 / 编辑 / 导出 / 提取到库 / 同步到 Novel / 删除"无主次、无分组、无下拉收起，违反 ui-ux-pro-max "Single primary CTA" 与 "Minimal chrome" 原则。
3. **视觉层级全面缺失** — 所有卡片同等视觉权重（白底同边框），无字重 / 大小 / 颜色对比，违反 Swiss Modernism 2.0 "high contrast, clear hierarchy" 与 Data-Dense Dashboard "KPI cards with large key metrics"。
4. **双搜索框并存** — "搜索包..." 与 "搜索条目 (key/value/tags)..." 同时占据视觉焦点，违反 "Single search bar" 与 Swiss "minimal decoration"。
5. **空态纯文字** — 右栏"未选择条目 / 点击中栏条目查看详情与解析对比"无引导图示、无示例、无快捷操作，违反 ui-ux-pro-max "Empty States: Show helpful message and action"（Medium 严重度）。
6. **包维度与分类维度视觉同权** — "包 全部(2) 玄黄界基础设定 万古余烬" 与 "分类 术语 梗 风格 参考作品 圈层偏好" 同样白底列项，用户无法区分"来源维度"与"类型维度"，违反 "Use icons/text in addition to color"（High 严重度）。
7. **与业界差距** — 对比 Linear（命令面板 + 键盘优先）、Notion（嵌入式 block + 嵌套筛选 chip）、Obsidian（中栏列表 + 右栏预览）、Arc（垂直 Tab + 工作区切换），当前界面落后一个时代——既无命令面板、无键盘流、无 KPI 可视化、无引导态。

不做会怎样：用户继续拒绝使用亚文化库，引擎式驱动的核心数据资产（5 类型素材库）沦为黑盒，导入→解析→编辑→回溯闭环不可用，写作引擎拿不到结构化亚文化上下文。

---

## What Changes（具体变更）

### 后端基础（来自 refactor，已完成）

- **Schema**: `subculture_library` 新增 `source_doc_file` 字段，打通"条目 ↔ 原文"双向链接
- **双层存储**: 表级 `source_doc_file`（首文件）+ entry 级 `entries[].source_doc_file`（具体文件）
- **重新解析联动**: `reparse` 完成后按 `source_package_id` 全删全建库条目（仅 `source_doc_file IS NOT NULL` 的 extract 条目），消除孤儿
- **ImportView 串行**: 导入成功后自动 extract 并跳库，消除三页割裂
- **5 个新 API 端点**: extract/{pkg_id} / entries/{id}/source / entries/{id}/diff / packages/{id}/reparse（含库同步）/ library?package_id=

### 前端 UX 重设计（本轮 redesign，已完成）

**推翻方向**：放弃 Swiss 三栏网格，改为 **"Command Center + Master-Detail-Diff"** 模式，由 ui-ux-pro-max `Data-Dense Dashboard` 风格 + Linear/Notion 命令面板 + Obsidian master-detail 三层叠加驱动。

- **顶栏**：全局命令面板（类 Linear `Cmd+K`）+ 工作区切换器 + 单一主 CTA「导入新包」；摒弃当前 9 按钮平铺，次级操作收敛为「更多 ⋯」下拉。
- **主区**：**两栏**（中栏条目列表 6fr + 右栏详情与解析对比 6fr），左栏"包/分类树"改为**顶部筛选 chip 行**（类 Notion `filter`），消除视觉割裂；移动端右栏改抽屉。
- **条目卡片 KPI 化**：每条目卡片显示 类型徽章（5 类型 5 色 + SVG 图标）+ 来源包徽章 + 引用次数 sparkline + 最近操作时间，按 Data-Dense Dashboard `KPI cards with large key metrics` 实现。
- **详情区 split-view**：原文 raw 与解析后字段用 **左右分屏 diff**（类 VS Code diff editor，非上下堆叠），双向跳转保持。
- **空态可操作化**：引导卡片（最近导入 / 示例包 / 快速操作），非纯文字提示。
- **包详情顶部按钮收敛**：9 按钮 → 主操作（编辑 / 解析对比 / 查看原文）+ 「更多 ⋯」下拉（验证 / 重新解析 / 依赖图 / 导出 / 提取到库 / 同步到 Novel / 删除）。
- **顶栏侧栏剥离**：库主界面不再嵌入 ShuXia 全局侧栏，全局导航收为顶部工作区切换器；库独占视口。

---

## Capabilities（能力声明）

### 后端能力（来自 refactor，已实现）

| 能力 | 描述 | 类型 |
|------|------|------|
| subculture-source-tracing | 库条目可回溯到源文档原文，支持双向跳转 | NEW |
| parse-diff-view | 解析前/解析后内容对比展示（raw markdown ↔ 结构化字段） | NEW |
| reparse-library-sync | 重新解析后自动重建库条目，保证无孤儿 | MODIFIED |
| import-extract-merge | 导入与提取步骤合并，消除三页割裂 | MODIFIED |
| subculture-library-browse | 亚文化库浏览/搜索/筛选/批量操作（后端 API 层） | MODIFIED |

### 前端 UX 能力（本轮 redesign，已实现）

| 能力 | 描述 | 类型 |
|------|------|------|
| subculture-command-palette | 全局命令面板，搜索/跳转/操作三合一，键盘可达 | NEW |
| subculture-master-detail-diff | 两栏 master-detail + 内嵌 split-view 解析对比 | MODIFIED |
| subculture-kpi-entry-card | 条目卡片 KPI 化（类型/来源/引用/时间），Data-Dense 风格 | NEW |
| subculture-filter-chips | 包/分类筛选改为顶部 chip 行，消除左栏 | MODIFIED |
| subculture-actionable-empty-state | 空态引导卡片（最近导入/示例包/快速操作） | NEW |
| subculture-action-overflow | 9 按钮收敛为主操作 + 更多下拉 | MODIFIED |

---

## Non-Goals（不在本次范围）

- 不修改解析算法本身（embedding/关键词分类逻辑保持）
- 不引入新依赖（用 CSS grid split-view + Naive UI 已有组件实现）
- 不做权限/多用户协作/实时同步
- 不动概念注册表、依赖图、维度管理等其他 Tab
- 不重构后端 9→5 类型映射（`_CATEGORY_TO_TYPE`）
- 不引入新的亚文化分类体系

---

## Impact（影响面）

| 维度 | 内容 |
|------|------|
| 后端代码 | `database.py`（migration）/ `subculture.py`（双层存储 + 5 新 API）/ `packages.py`（reparse 同步事务）/ 新增 `library_sync_service.py` |
| 前端代码 | `SubcultureLibrary.vue`（重写布局：Swiss → Command Center）/ `PackageDetailView.vue`（按钮收敛）/ `ParseDiffPanel.vue`（split-view 改造）/ `ImportView.vue`（串行流程）/ 新增 `CommandPalette.vue` / `EntryKpiCard.vue` / `EmptyStateGuide.vue` / `FilterChips.vue` / `SubcultureTopBar.vue` / `TypeBadge.vue` / `commandRegistry.ts` / `usePackageActions.ts` / `useEntryList.ts` / `typeBadgeConfig.ts` / `subcultureLibrary.ts`（store 扩展） |
| API 变更 | `subculture_library` schema 加 `source_doc_file`；reparse 响应新增三计数；5 个新端点 |
| 模块文档 | `docs/modules/subculture.md`（Schema + Extract + Reparse + 前端视图 + 组件章节）/ `docs/modules/interfaces.md` / `docs/architecture.md` / `docs/CODEMAPS/subculture.md` |
| 验收 | vision-audit Phase 1/2/3（页面级 / 交互级 / 边界态） |

---

## 当前界面核心问题清单（基于截图 + ui-ux-pro-max 评估）

| # | 问题 | 证据 | 违反原则 |
|---|------|------|----------|
| 1 | 三栏布局从未生效，16+ 盒子垂直堆叠 | `current-library.png` vision-audit ASCII 图 | Swiss Modernism 2.0 "strict grid system" |
| 2 | 全局侧栏挤入库主区，库空间被吞噬 | 同上，左侧出现"首页/创作流水线/工作台/亚文化包/设置" | Data-Dense Dashboard "space-efficient, maximum data visibility" |
| 3 | 包详情顶部 9 按钮一行平铺 | `current-package-detail.png` | "Single primary CTA" / "Minimal chrome" |
| 4 | 所有卡片同等视觉权重，无层级 | 三截图通用 | Swiss "high contrast, clear hierarchy" / Data-Dense "KPI cards large metrics" |
| 5 | 双搜索框并存（包/条目） | `current-library.png` | "Single search bar" / Swiss "minimal decoration" |
| 6 | 空态纯文字，无可操作引导 | 右栏"未选择条目" | Empty States "Show helpful message and action" (Medium) |
| 7 | 包维度与分类维度视觉同权 | 同截图 | "Use icons/text in addition to color" (High) |
| 8 | 缺键盘流与命令面板 | 无 `Cmd+K` 入口 | "All functionality accessible via keyboard" (High) |

---

## 新设计方向（ui-ux-pro-max 原则驱动）

### 一句话总结

**Command Center + Master-Detail-Diff**：顶栏命令面板 + 工作区切换器；主区两栏（中栏 KPI 化条目列表 + 右栏 split-view 解析对比）；筛选改 chip 行；按钮收敛为主操作 + 更多下拉；空态可操作。

### 参考的优秀产品 / 设计模式

| 来源 | 借鉴点 | ui-ux-pro-max 出处 |
|------|--------|---------------------|
| Linear | 顶栏命令面板 `Cmd+K` + 单一主 CTA + 次操作下拉 | `style: Minimal & Direct` "one CTA, no decorative elements" |
| Notion | 顶部 filter chip 行替代左栏树 | `style: Flat Design` "icon-heavy, typography-focused" |
| Obsidian | 中栏列表 + 右栏预览 master-detail | `style: Data-Dense Dashboard` "Multiple widgets, grid layout" |
| VS Code | split-view diff editor（原文 ↔ 解析后） | `style: Data-Dense` "data tables, KPI cards" |
| Data-Dense Dashboard | 条目卡片 KPI 化（类型徽章/来源/引用 sparkline/时间） | `product: Analytics Dashboard` "Drill-Down Analytics + Comparative" |
| Executive Dashboard | 顶部统计 KPI 卡 + status indicators | `style: Executive Dashboard` "large KPI cards, trend sparklines" |
| Empty States 法则 | 引导卡片（最近导入/示例包/快速操作） | `ux: Empty States` "Show helpful message and action" |
| Keyboard Navigation 法则 | 命令面板全键盘可达 | `ux: Keyboard Navigation` "All functionality accessible via keyboard" (High) |
| Color Only 法则 | 5 类型徽章 = 颜色 + 图标 + 文字 | `ux: Color Only` "Use icons/text in addition to color" (High) |
| Active State 法则 | 当前选中包/分类/条目三重视觉指示 | `ux: Active State` "Highlight active nav item with color/underline" |
| Deep Linking 法则 | URL query 反映筛选/选中状态（保留 D8） | `ux: Deep Linking` "Update URL on state/view changes" |

### 设计系统参数（沿用 ui-ux-pro-max 推荐）

```
PATTERN:   Data-Dense Dashboard（KPI 卡 + sparkline + drill-down）
STYLE:     Data-Dense + Executive Dashboard（条目卡 KPI 化）+ Minimal & Direct（顶栏极简）
COLORS:    #7C3AED（primary 紫，沿用）/ #A78BFA（secondary）/ #F97316（CTA 橙，沿用）/ #FAF5FF（bg）/ #4C1D95（text）
TYPOGRAPHY: Fira Code / Fira Sans（沿用，dashboard/data 语义）
EFFECTS:   row highlighting on hover / smooth filter animations / data loading spinners
AVOID:     Ornate design + No filtering（ui-ux-pro-max 显式反模式）
```

### 与上一轮 Swiss 三栏的关键差异

| 维度 | 上一轮 06-26-ux-refactor | 本轮 06-26-ux-redesign |
|------|--------------------------|------------------------|
| 布局 | CSS Grid `2fr 6fr 4fr` 三栏（树 / 列表 / 详情） | 两栏（列表 6fr / 详情 6fr）+ 顶栏命令面板 + 顶部 chip 行 |
| 左栏 | 包/分类树独立左栏（2fr） | 取消，改为顶部 filter chip 行（类 Notion） |
| 顶栏 | ShuXia 全局侧栏挤入 | 全局导航收为工作区切换器，库独占视口 |
| 主操作 | 按钮组平铺（"从亚文化包提取 / 导入新包 / + 新建条目"） | 单一主 CTA「导入新包」+ 命令面板 `Cmd+K` |
| 包详情按钮 | 9 按钮一行平铺 | 主操作 3 个（编辑/解析对比/原文）+ 「更多 ⋯」下拉 |
| 条目卡片 | 扁平列表（key/value + 删除按钮） | KPI 卡（类型徽章/来源/引用 sparkline/时间） |
| 解析对比 | ParseDiffPanel 上下堆叠（D5） | split-view 左右分屏（类 VS Code diff） |
| 空态 | 纯文字"未选择条目" | 引导卡片（最近导入/示例包/快速操作） |
| 搜索 | 双搜索框（包/条目） | 单一命令面板（包/条目/操作三合一） |
| 键盘流 | 无 | `Cmd+K` 命令面板全键盘可达 |
| 数据可视化 | 无 | 引用次数 sparkline + 类型徽章 + 时间戳 |
| 移动端 | n-drawer 抽屉式降级（D9） | 保留 D9，右栏改抽屉 |
| URL 状态 | query string（D8） | 保留 D8，新增 `?view=diff` 等视图状态 |

---

## Open Questions

- [ ] 命令面板是否纳入全局（跨亚文化库/包详情/导入页），还是仅库内？建议全局，后续工作台/写作页可复用。
- [ ] KPI 卡片 sparkline 数据来源：是否需要后端新增 `GET /api/v1/subculture/entries/{id}/metrics` 端点返回引用历史？还是前端基于现有 `referenced_count` 静态展示？
- [ ] 5 类型徽章配色方案：沿用上一轮紫主调，还是按 Flat Design 推荐 5 色饱和（术语蓝/梗橙/风格紫/参考绿/圈层黄）？建议后者，避免单一紫色无法区分。
- [ ] 命令面板是否需要"最近操作"历史项？还是仅搜索/跳转/操作三类？
- [ ] split-view 解析对比是否在窄屏（< 1024px）自动回退为上下堆叠？建议是。
- [ ] 用户是否优先选定"Command Center 两栏"方向再出 spec？或直接进入 spec 编写？
