# Design: 06-26-subculture-ux-redesign

> 编写日期: 2026-06-26
> 状态: draft → review → approved
> 合并自: `06-26-subculture-ux-refactor`（后端 D1-D3 继承；前端 D4-D9 推翻重做为 Command Center 两栏）
> 本轮决策编号: D1-D9（前端 UX 决策；后端决策见 §0 继承自 refactor 的 D1ref-D3ref）
> 关联 spec: L4-210 ~ L4-215（6 个前端 UX 能力，34 Req / 96 Scenario）+ L1-050 ~ L4-201（5 个后端能力，40 Scenario）

---

## 0. 继承自 refactor 的后端决策（D1ref–D3ref，已实现）

> 以下决策来自 `06-26-subculture-ux-refactor` 的 design.md，后端 P1-P2 全部已完成。本轮 redesign 的前端工作建立在这些后端基础之上，不做任何修改。

### D1ref. `subculture_library` 增加 `source_doc_file` 字段

**决策**：`ALTER TABLE ADD COLUMN source_doc_file TEXT`，历史条目留 NULL 不回填。
- 迁移函数 `_migrate_subculture_library_source_doc(db)` 已挂载到 `database.py::init_db`
- 新库 schema 已同步到 `infrastructure/persistence/schema/subculture.sql`

### D2ref. 双层存储策略（表级 + entry 级）

**决策**：表级 `source_doc_file` = 首文件（列表快速入口）；entry 级 `entries[].source_doc_file` = 各 doc 具体文件（解析对比双向跳转）。
- 修改 `extract_library`（subculture.py）写入双层 file 字段
- entry dict 新增 `"source_doc_file": d["file"]`，保留原 key/value/tags/examples 兼容

### D3ref. reparse 同步事务 + 全删全建

**决策**：`BEGIN → UPDATE documents.category → DELETE subculture_library WHERE source_package_id=? AND source_doc_file IS NOT NULL → extract_library_inner → COMMIT`，异常 ROLLBACK。
- 仅删 `source_doc_file IS NOT NULL` 的 extract 条目，手工条目保留
- 三计数响应：`updated_docs` / `deleted_items` / `created_items`
- 内核下沉为 `library_sync_service.extract_library_inner(db, package_id)`，供 extract 与 reparse 复用

### 对应 API 端点（5 个，已实现）

| 端点 | 用途 |
|------|------|
| `POST /api/v1/subculture/extract/{package_id}` | 触发 extract |
| `GET /api/v1/subculture/entries/{entry_id}/source` | 获取 entry 原文 |
| `GET /api/v1/subculture/entries/{entry_id}/diff` | 获取解析对比数据 |
| `POST /api/v1/subculture/packages/{package_id}/reparse` | 重解析（含库同步） |
| `GET /api/v1/subculture/library?package_id=` | 库列表（含 source_doc_file） |

### 对应后端 spec（已实现）

| Spec | 能力 | Scenario 数 |
|------|------|------------|
| subculture-source-tracing | 库条目回溯源文档 | 6 |
| parse-diff-view | 解析前后对比展示 | 7 |
| reparse-library-sync | 重新解析联动库重建 | 7 |
| import-extract-merge | 导入合并提取步骤 | 9 |
| subculture-library-browse | 库浏览/搜索/筛选（后端） | 11 |

---

## 1. 上下文与目标

### Why

上一轮 Swiss 三栏重构（`grid-template-columns: 2fr 6fr 4fr`）在 spec 上成立，但 vision-audit 截屏分析显示三栏从未真正生效：16+ 盒子垂直堆叠、ShuXia 全局侧栏挤入库主区、9 按钮平铺、双搜索框并存、空态纯文字、包维度与分类维度视觉同权。用户明确反馈"整个交互不喜欢"。

### What

推翻 Swiss 三栏方向，改为 **Command Center + Master-Detail-Diff**：
- 顶栏：命令面板入口（`Cmd+K` 已存在）+ 工作区切换器 + 单一主 CTA「导入新包」
- 主区：两栏 6fr/6fr（中栏 KPI 卡列表 + 右栏 split-view 解析对比）
- 筛选：左栏树 → 顶部 chip 行（包组 + 类型组）
- 详情：ParseDiffPanel 由"上下堆叠 spec 描述"明确为"左右 split-view + 窄屏回退"
- 按钮：PackageDetailView 9 按钮 → 3 主操作 + 「更多 ⋯」下拉
- 空态：纯文字 → 引导卡片（最近导入 / 示例包 / 快速操作）

### 不动范围

- 后端 API 与 schema（D1-D3 已 approved）
- 解析算法（embedding/关键词分类）
- ImportView 串行流程（D7 已 approved）
- ParseDiffPanel Props/Emits 契约（D5 已 approved）
- 不引入新依赖（用 lucide-vue-next 已有图标 + Naive UI `n-dropdown`/`n-modal`/`n-drawer`）

---

## 2. 整体架构图（ASCII）

```
┌──────────────────────────────────────────────────────────────────────────┐
│ 顶栏 (SubcultureTopBar)                                                   │
│  [≡ 工作区]  [🔍 命令面板  ⌘K]  ... ... ... ... ... ... [导入新包 (主CTA)] │
└──────────────────────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────────────────────┐
│ FilterChips 行                                                            │
│  包: [全部] [玄黄界...] [万古余烬] [手工]  │  类型: [全部] [术语] [梗] ...│
│  [来源文档: glossary.md ×]  (反向跳转时独立清除 chip)                     │
└──────────────────────────────────────────────────────────────────────────┘
┌─────────────────────────────────┐ ┌──────────────────────────────────────┐
│ 中栏 (EntryKpiCard 列表) 6fr     │ │ 右栏 (详情 / ParseDiffPanel) 6fr      │
│                                 │ │                                      │
│ ┌─────────────────────────────┐ │ │ ┌──────────────────────────────────┐ │
│ │ [梗] edgerunner             │ │ │ │ EmptyStateGuide (未选中态)        │ │
│ │ 玄黄界 · 5次引用 · 2h ago    │ │ │ │  快速操作 / 最近导入 / 示例包    │ │
│ │ ▁▂▃▄▅ sparkline         ☑ │ │ │ └──────────────────────────────────┘ │
│ └─────────────────────────────┘ │ │                                      │
│ ┌─────────────────────────────┐ │ │ ── 选中条目后 ──                      │
│ │ [术语] 赛博朋克              │ │ │ ┌────────────┬─────────────────────┐ │
│ │ ...                         │ │ │ │ 原文 Raw    │ 解析后字段           │ │
│ └─────────────────────────────┘ │ │ │ (6fr)       │ (6fr)                │ │
│                                 │ │ │ # 梗定义    │ title: edgerunner    │ │
│  (虚拟滚动 > 100 条目)          │ │ │ ...         │ category: meme       │ │
│                                 │ │ │             │ ...                  │ │
│                                 │ │ └────────────┴─────────────────────┘ │
└─────────────────────────────────┘ └──────────────────────────────────────┘

数据流:
  URL query (?package&entry&type&q&package_q&view&source_doc_file)
      ⇅ router.replace (D8 扩展)
  useSubcultureLibrary() store (D4 扩展)
      ↓ 派生 computed
  FilterChips / EntryKpiCard / ParseDiffPanel
      ↓ 用户交互
  setPackage/setEntry/setType/setView/... → 写回 URL

命令流:
  Cmd+K (App.vue 全局 keydown, 已存在)
      → showCommandPalette = true (App.vue 根级单例, D1)
      → CommandPalette.vue 渲染
      → useCommandRegistry() 注入命令项 (D1+D2)
      → 选中触发 router.push / usePackageActions().reparse() / etc.
```

---

## 3. 编号决策 D1..D9

### D1. 命令面板架构：根级单例 + composable 注册

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 各路由独立挂载 `<CommandPalette>` | 路由上下文天然隔离 | 多实例开销 / 跨路由切换闪烁 / `Cmd+K` 监听需重复绑定 / 与现有 App.vue 实现冲突 | 中：需删除现有根级挂载，回归测试成本高 |
| B: **根级单例 + `useCommandRegistry()` composable 注入**（选中） | 复用现有 App.vue 挂载与 `onGlobalKeydown` 监听 / 业务页 `onMounted` 注册、`onUnmounted` 注销 / 跨路由切换自动刷新命令项 / 后续工作台/写作页可复用 | 需引入注册表 store（`useCommandRegistryStore` Pinia） / 命令项依赖路由上下文时需 computed 注入 | 低：增量改造，不破坏现有命令 |
| C: 全局 store 硬编码所有命令 | 实现最简单 | 命令膨胀后单文件臃肿 / 业务页无法动态增减 / 不可扩展到工作台 | 高：违反 OCP |

**选中理由**：
- App.vue 行 135 已挂载 `<CommandPalette v-model:visible="showCommandPalette" />` 在根级，行 425-429 已有 `onGlobalKeydown` 监听 `Cmd+K`/`Ctrl+K` — 方案 B 是**增量扩展**而非推倒重来
- 现有 `CommandPalette.vue` 命令硬编码在 `allCommands` computed（行 87+），方案 B 用 `useCommandRegistry()` 替换为 store 注入，业务页 `onMounted` 注册、`onUnmounted` 注销，符合 spec L4-210 scenario "组件挂载位置"
- 工作台/写作页后续可复用同一面板，符合 proposal Open Question "建议全局"

**影响 spec**：
- L4-210 scenario "组件挂载位置"（CommandPalette.vue 挂在 App.vue 根级，非业务页内）
- L4-210 scenario "跨路由切换面板状态隔离"（注册表随路由自动刷新）
- L4-214 scenario "从引导卡唤起命令面板"（引导卡通过 `provide('openCommandPalette')` 调用，已存在）

**实现要点**：
- 新建 `frontend/src/stores/commandRegistry.ts`：`commands: Ref<Command[]>` + `register(cmds)` / `unregister(ids)` API
- `CommandPalette.vue` 改造：`allCommands` computed 改为读 `commandRegistryStore.commands`
- 业务页（`SubcultureLibrary.vue` / `PackageDetailView.vue` / `ImportView.vue`）`onMounted` 调 `register([...])`，`onUnmounted` 调 `unregister([...])`
- 命令项 `action` 闭包捕获路由/store 上下文，无需 props 传递

---

### D2. `usePackageActions()` composable：统一操作入口

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 命令面板与按钮各写一份逻辑 | 实现快 | 双路径漂移风险 / 修改时需同步两处 / 违反 spec L4-215 scenario "命令面板触发等价" | 高：spec 明确禁止两条不一致代码路径 |
| B: **`usePackageActions(packageId)` composable 统一封装**（选中） | 单一来源 / 命令面板与「更多 ⋯」下拉共用 / 返回 `{ reparse, validate, extract, export, delete, syncNovel, viewGraph }` 各方法 / 状态（loading/disabled）也统一 | 需提取现有 PackageDetailView 行 561-586 的 `reparsePackage`/`extractToLibrary` 等到 composable / 包详情页需改为调用 composable | 低：纯重构，行为不变 |
| C: 全局 Pinia store 持有操作 | 跨组件共享方便 | 操作本质是"针对某 packageId 的临时动作"，非全局状态 / store 单例化后多包切换污染 | 中 |

**选中理由**：
- spec L4-215 scenario "命令面板触发等价" 明确要求 "SHALL NOT 出现两条不一致的代码路径（统一通过 store 或 composable 触发）"
- composable 比全局 store 更合适：操作绑定到具体 `packageId`，组件卸载即释放
- 命令面板（L4-210）「操作」组与 PackageDetailView「更多 ⋯」下拉（L4-215）复用同一 `usePackageActions(pkgId).reparse()` 调用

**影响 spec**：
- L4-210 scenario "在包详情页触发解析对比" / "在包详情页触发删除包"
- L4-215 scenario "命令面板触发等价" / "触发重新解析" / "触发提取到库" 等 6 个次操作 scenario

**实现要点**：
- 新建 `frontend/src/views/subculture/composables/usePackageActions.ts`
- 接受 `packageId: Ref<string | null>` 参数，返回 `{ reparse, validate, extractToLibrary, exportPackage, deletePackage, syncToNovel, viewGraph, states }`
- `states` 为 `Map<action, 'idle'|'loading'|'disabled'>`，供按钮禁用态使用（L4-215 scenario "重新解析中禁用" / "提取到库已提取"）
- `deletePackage` 内置二次确认弹窗逻辑（L4-215 scenario "点击删除弹确认框"）
- PackageDetailView 与 CommandPalette 命令项均调用同一 composable

---

### D3. URL query key 命名空间

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 全部新 key（`?entry_q=` / `?pkg_filter=` 等） | 与旧 key 完全隔离 | 破坏 D8 既有 URL 分享 / 老 URL 失效 | 高：向后不兼容 |
| B: **复用 D8 既有 key + 增量扩展**（选中） | D8 既有 `package`/`entry`/`tab`/`source_doc_file` 保留 / 新增 `q`/`package_q`/`type`/`view` / 与 spec L4-210 Open Question 一致 | 需文档明确 key 语义边界 / `tab` 与 `view` 含义部分重叠需澄清 | 低 |
| C: 用 `?filter[package]=` 嵌套命名 | 扩展性强 | Vue Router query 解析需自定义 / 与现有 store 不兼容 | 中 |

**选中理由**：
- spec L4-210 Open Question 已明确建议 `q` 用于条目搜索、`package_q` 用于包搜索，与 D8 既有 key 不冲突
- spec L4-211 scenario "视图状态写入 URL" 明确 `view=diff`，与 D8 既有 `tab=list|diff` 重叠 → 决定**保留 `tab` 用于右栏 Tab 切换（list/detail/diff），新增 `view` 用于"是否 split-view 模式"**，两者职责分离
- spec L4-213 scenario "包与类型组合筛选" 明确 `?package=pkg-001&type=meme`

**影响 spec**：
- L4-210 scenario "搜索亚文化条目带关键词跳转"（`?q=edgerunner`）
- L4-210 scenario "搜索亚文化包带关键词跳转"（`?package_q=玄黄`）
- L4-211 scenario "视图状态写入 URL"（`?view=diff`）
- L4-213 scenario "包与类型组合筛选"（`?package=pkg-001&type=meme`）
- L4-213 scenario "反向跳转预筛选"（`?source_doc_file=glossary.md`，已存在）

**URL key 总表**：

| Key | 用途 | 来源 | 默认值 |
|-----|------|------|--------|
| `package` | 选中包 ID | D8 既有 | undefined |
| `entry` | 选中条目 ID | D8 既有 | undefined |
| `tab` | 右栏 Tab（list/detail/diff） | D8 既有 | `list` |
| `source_doc_file` | 来源文档筛选 | D8 既有 | undefined |
| `q` | 条目搜索关键词 | **本轮新增** | undefined |
| `package_q` | 包搜索关键词 | **本轮新增** | undefined |
| `type` | 类型筛选（5 选 1） | **本轮新增** | undefined |
| `view` | split-view 模式（`diff`） | **本轮新增** | undefined |

**冲突澄清**：`tab=diff` 与 `view=diff` 共存时，`view=diff` 优先（split-view 强制启用）；`tab` 控制右栏 Tab 选中态，`view` 控制是否 split-view 渲染。两者可独立也可组合，刷新恢复时 `view` 优先级高。

---

### D4. 选中态 store 设计：扩展 `useSubcultureLibrary()` 而非新建

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 新建 `useSubcultureSelection()` store | 职责分离 / 选中态可独立测试 | 现有 `useSubcultureLibrary` 已是选中态事实来源（`selectedPackageId`/`selectedEntryId`）/ 双 store 需同步 / 迁移成本高 | 中：重复抽象 |
| B: **扩展 `useSubcultureLibrary()` 增加 `type`/`view`/`q`/`package_q` 派生与设置器**（选中） | 复用现有 D8 实现 / 单一 URL 状态来源 / 增量加 4 个 computed + 4 个 setter | store 文件变长（可接受）/ `tab` 与 `view` 共存逻辑需在 store 内消化 | 低 |
| C: 拆分为 `useSubcultureFilter` + `useSubcultureSelection` 两个 store | 职责更细 | 两个 store 都依赖 `useRoute`/`useRouter` / query key 操作需协调 / 过度抽象 | 中 |

**选中理由**：
- 现有 `useSubcultureLibrary()` 已封装 `useRoute`/`useRouter` 与 `router.replace` 逻辑（行 17-69），新增 4 个 query key 是线性扩展
- spec L4-213 scenario "选 chip 写入 URL" / "类型筛选写入 URL" / "清空筛选" 均通过 `setType`/`setPackage` 实现
- spec L4-211 scenario "视图状态写入 URL" 通过 `setView` 实现

**影响 spec**：
- L4-211 scenario "视图状态写入 URL" / "默认视图无 query" / "视图状态可分享"
- L4-213 scenario "选 chip 写入 URL" / "类型筛选写入 URL" / "清空筛选"

**实现要点**：
- 在 `frontend/src/stores/subcultureLibrary.ts` 增加：
  ```ts
  const selectedType = computed<string | null>(() => route.query.type as string | null ?? null)
  const viewMode = computed<string | null>(() => route.query.view as string | null ?? null)
  const entryQuery = computed<string | null>(() => route.query.q as string | null ?? null)
  const packageQuery = computed<string | null>(() => route.query.package_q as string | null ?? null)
  function setType(t: string | null) { router.replace({ query: { ...route.query, type: t ?? undefined } }) }
  function setView(v: string | null) { router.replace({ query: { ...route.query, view: v ?? undefined } }) }
  function setEntryQuery(q: string | null) { router.replace({ query: { ...route.query, q: q ?? undefined } }) }
  function setPackageQuery(q: string | null) { router.replace({ query: { ...route.query, package_q: q ?? undefined } }) }
  ```
- 现有测试 `subcultureLibrary.test.ts` 需扩展覆盖新 key

---

### D5. `typeBadgeConfig.ts` 常量抽取

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 各组件内联 5 类型映射 | 实现快 | KPI 卡（L4-212）与 chip 行（L4-213）重复定义 / 修改需同步两处 / 颜色一致性难保证 | 高：违反 DRY |
| B: **抽取 `typeBadgeConfig.ts` 常量 + `TypeBadge.vue` 组件**（选中） | 单一来源 / KPI 卡 + chip + 详情头复用 / 配色变更只改一处 / 符合 ui-ux-pro-max `Color Only` 法则 | 需新建 2 个文件 / 图标依赖 lucide-vue-next | 低 |
| C: CSS 变量 + class 后缀（`.badge--terminology`） | 样式分离 | JS 逻辑（图标/文字）仍需映射 / 不够灵活 | 中 |

**选中理由**：
- spec L4-212 scenario "5 类型徽章配色映射" 与 L4-213 scenario "类型 chip 配色一致" 明确要求两处配色一致 → 必须单一来源
- spec 明确使用 lucide-vue-next 图标：`Tag`/`Zap`/`Palette`/`Bookmark`/`Users`（项目已用 lucide-vue-next，见 App.vue 行 144）
- `TypeBadge.vue` 组件接受 `type: 'terminology'|'meme'|'style'|'reference'|'preference'|string` prop，渲染颜色 + 图标 + 文字，回退灰色 + `QuestionMark` + "未知"（L4-212 scenario "未知类型回退"）

**影响 spec**：
- L4-212 scenario "5 类型徽章配色映射" / "未知类型回退" / "色盲可达性"
- L4-213 scenario "类型 chip 配色一致"

**实现要点**：
- 新建 `frontend/src/views/subculture/constants/typeBadgeConfig.ts`：
  ```ts
  import { Tag, Zap, Palette, Bookmark, Users, HelpCircle } from 'lucide-vue-next'
  import type { Component } from 'vue'
  export type EntryType = 'terminology' | 'meme' | 'style' | 'reference' | 'preference'
  export interface TypeBadgeConfig { color: string; icon: Component; label: string }
  export const TYPE_BADGE_CONFIG: Record<EntryType, TypeBadgeConfig> = {
    terminology: { color: '#3B82F6', icon: Tag,    label: '术语' },
    meme:        { color: '#F97316', icon: Zap,    label: '梗' },
    style:       { color: '#7C3AED', icon: Palette, label: '风格' },
    reference:   { color: '#10B981', icon: Bookmark, label: '参考' },
    preference:  { color: '#EAB308', icon: Users,   label: '圈层' },
  }
  export const UNKNOWN_BADGE_CONFIG: TypeBadgeConfig = { color: '#9CA3AF', icon: HelpCircle, label: '未知' }
  export function getBadgeConfig(type: string | null | undefined): TypeBadgeConfig {
    if (type && type in TYPE_BADGE_CONFIG) return TYPE_BADGE_CONFIG[type as EntryType]
    console.warn(`[typeBadge] unknown type: ${type}`)
    return UNKNOWN_BADGE_CONFIG
  }
  ```
- 新建 `frontend/src/views/subculture/components/TypeBadge.vue`：props `{ type: string|null, size?: 'sm'|'md' }`，渲染 `<span class="type-badge" :style="{ background: cfg.color + '20', color: cfg.color }"><n-icon :component="cfg.icon" />{{ cfg.label }}</span>`
- EntryKpiCard / FilterChips / 右栏详情头均 `<TypeBadge :type="entry.type" />`

---

### D6. ParseDiffPanel 复用边界：内部 template 改造 + Props 不变

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 新建 `SplitViewDiff.vue` 替代 ParseDiffPanel | 全新实现 split-view | 破坏 D5 Props/Emits 契约（Non-Goal 明确禁止）/ PackageDetailView 复用断裂 / 重写 487 行成本高 | 高：违反 Non-Goal |
| B: **保留 ParseDiffPanel.vue，内部 template 改造为 split-view + 窄屏回退**（选中） | Props/Emits 契约不变（D5 已 approved）/ PackageDetailView 无需改 / 增量改造 / 现有 `__grid` 已是 grid 布局 | 现有 template 已是左右分栏（行 35 `parse-diff-panel__grid`），spec 描述"上下堆叠改左右"与现实有出入，需澄清 | 低 |
| C: 包裹一层 `SplitViewWrapper` 组件 | 不动 ParseDiffPanel | 多一层组件嵌套 / Props 透传复杂 / 无实际收益 | 中 |

**选中理由**：
- Non-Goal 明确 "不重写 ParseDiffPanel.vue 组件契约（D5 Props/Emits 保留，仅改展示样式）"
- 现有 `ParseDiffPanel.vue` 行 35 `<div class="parse-diff-panel__grid">` 已是 grid 左右分栏，行 37/68 已有 `__col--raw`/`__col--parsed` — 本轮工作是**明确 split-view 语义 + 补窄屏回退 + 视觉强化**，而非推倒重来
- spec L4-211 scenario "split-view 窄屏回退（Q5）" 要求 `< 1024px` 自动回退上下堆叠 → 需新增媒体查询

**影响 spec**：
- L4-211 scenario "选中条目渲染 split-view" / "split-view 窄屏回退" / "双向跳转保留" / "内联重新解析保留"

**实现要点**：
- ParseDiffPanel.vue `<style>` 块改造：
  ```css
  .parse-diff-panel__grid {
    display: grid;
    grid-template-columns: 6fr 6fr;  /* split-view 默认 */
    gap: 12px;
    height: 100%;
  }
  @media (max-width: 1023px) {
    .parse-diff-panel__grid {
      grid-template-columns: 1fr;     /* 窄屏回退上下堆叠 */
      grid-template-rows: 1fr 1fr;
    }
  }
  ```
- Props/Emits 完全不变（D5 契约保留）
- 行 35-78 现有 template 结构保留，仅强化中间分隔条视觉（可选拖拽列为 P2，初版固定 50/50）
- `navigate-to-file` / `reparse-doc` emits 逻辑不变

**澄清**：spec 描述"由上下堆叠改为左右分屏"是基于 proposal 立场，实际代码已是 grid 左右分栏。本轮工作主要是：1) 明确 split-view 语义；2) 补窄屏回退；3) 视觉强化（中间分隔条 + 同步滚动可选 P2）。doc-updater 需在模块文档中校正描述。

---

### D7. 布局结构：CSS Grid 两栏 6fr/6fr + 顶栏 + chip 行

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: Flexbox 两栏 + `flex: 1` | 简单 | `6fr/6fr` 比例精确控制需 `flex-basis` / 响应式回退不如 grid 直观 | 中 |
| B: **CSS Grid `grid-template-columns: 6fr 6fr` + 顶栏 + chip 行**（选中） | spec L4-211 scenario "进入库页默认两栏" 明确 6fr/6fr / `grid-template-areas` 表达力强 / 响应式 `< 1024px` 切换 `1fr` 单栏 + drawer 直观 / Naive UI 兼容性好 | 需重写 SubcultureLibrary.vue 的 `.swiss-layout` 为新 grid | 低 |
| C: 绝对定位 + 固定宽度 | 控制精确 | 响应式灾难 / 不可维护 | 高 |

**选中理由**：
- spec L4-211 scenario "进入库页默认两栏" 明确 "中栏（条目列表，6fr）+ 右栏（详情与解析对比，6fr）"
- spec L4-211 scenario "移动端抽屉降级（保留 D9）" 要求 `< 1024px` 折叠为单栏 + n-drawer
- CSS Grid `grid-template-areas` 表达顶栏 / chip 行 / 中栏 / 右栏语义最清晰

**影响 spec**：
- L4-211 scenario "进入库页默认两栏" / "顶栏全局导航剥离" / "移动端抽屉降级"

**实现要点**：
- SubcultureLibrary.vue 重写 `<template>` 与 `<style>`：
  ```css
  .subculture-layout {
    display: grid;
    grid-template-rows: auto auto 1fr;          /* 顶栏 / chip 行 / 主区 */
    grid-template-columns: 6fr 6fr;             /* 中栏 / 右栏 */
    grid-template-areas:
      "topbar topbar"
      "chips  chips"
      "center right";
    height: 100vh;
    gap: 0;
  }
  @media (max-width: 1023px) {
    .subculture-layout {
      grid-template-columns: 1fr;
      grid-template-areas: "topbar" "chips" "center";
    }
    /* 右栏改 n-drawer，点击条目时从右侧滑入 */
  }
  ```
- 顶栏：`SubcultureTopBar.vue`（新建，含工作区切换器 + 命令面板入口 + 主 CTA）
- chip 行：`FilterChips.vue`（新建）
- 中栏：`EntryKpiCard.vue` 列表（新建 + 虚拟滚动）
- 右栏：`EmptyStateGuide.vue`（未选中）/ `ParseDiffPanel.vue`（选中）
- **全局侧栏剥离**：`/subculture-library` 路由需走 App.vue 的 `isWritingRoute` 等价独立布局路径（不渲染 `n-layout-sider`），新增 `isSubcultureRoute = computed(() => route.path.startsWith('/subculture-library'))` 判断

---

### D8. 命令面板触发机制：保留现有全局 keydown + isPaletteOpen 状态

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 各业务页自行监听 keydown | 隔离 | 多实例监听 / 焦点判断逻辑重复 / 与现有 App.vue 冲突 | 高 |
| B: **保留 App.vue 全局 `onGlobalKeydown` + `showCommandPalette` ref + `provide('openCommandPalette')`**（选中） | 已实现（App.vue 行 425-429 + 行 196）/ 业务页通过 `inject('openCommandPalette')` 唤起 / 焦点在 input/textarea 时不触发逻辑可在 keydown 内增强 | 需补 spec L4-210 scenario "在 input/textarea 中按键不触发" 的守卫逻辑 | 低 |
| C: Vue 自定义指令 `v-command-palette` | 声明式 | 全局指令注册 + 维护成本 / 收益不明显 | 中 |

**选中理由**：
- App.vue 行 425-429 已有 `onGlobalKeydown` 监听 `(e.ctrlKey || e.metaKey) && e.key === "k"`，行 196 已 `provide("openCommandPalette", ...)` — 方案 B 是**补全 spec 守卫**而非重写
- spec L4-210 scenario "在 input/textarea 中按键不触发" 要求焦点在 `<input>`/`<textarea>` 时不唤起 — 现有代码无此守卫，需补：
  ```ts
  function onGlobalKeydown(e: KeyboardEvent) {
    if ((e.ctrlKey || e.metaKey) && e.key === "k") {
      const tag = (e.target as HTMLElement)?.tagName
      if (tag === 'INPUT' || tag === 'TEXTAREA') return  // spec L4-210 scenario 3
      e.preventDefault()
      showCommandPalette.value = !showCommandPalette.value
    }
  }
  ```
- spec L4-210 scenario "Esc 关闭面板" 由 CommandPalette.vue 内 `onKeydown` 处理（已存在 `@keydown="onKeydown"`）

**影响 spec**：
- L4-210 scenario "macOS 唤起命令面板" / "Windows/Linux 唤起命令面板" / "在 input/textarea 中按键不触发" / "鼠标点击顶栏入口唤起" / "Esc 关闭面板"

**实现要点**：
- App.vue `onGlobalKeydown` 增加 input/textarea 守卫
- CommandPalette.vue 顶部按钮入口（spec L4-210 scenario "鼠标点击顶栏入口唤起"）→ 在 `SubcultureTopBar.vue` 渲染 `<n-button @click="openCommandPalette">`，`openCommandPalette` 通过 `inject` 获取
- 命令面板浮层 z-index ≥ 2000（高于 n-drawer）

---

### D9. 移动端抽屉：< 1024px 右栏改 n-drawer（继承上一轮 D9）

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 移动端右栏内嵌底部 sheet | 触摸友好 | sheet 高度受限 / split-view 回退后内容拥挤 | 中 |
| B: **`< 1024px` 右栏改 `n-drawer` 从右侧滑入，宽度 ≥ 85% 视口**（选中） | 继承上一轮 D9 已 approved / spec L4-211 scenario "移动端抽屉降级" 明确要求 / n-drawer 已在项目中使用 / 抽屉内仍可渲染 ParseDiffPanel（窄屏回退上下堆叠，见 D6） | 抽屉打开时中栏是否可点击（spec Open Question）需决策 | 低 |
| C: 移动端整页跳转（路由切换） | 实现简单 | 上下文丢失 / 返回导航复杂 / 体验差 | 高 |

**选中理由**：
- 上一轮 refactor D9 已 approved 并实现，本轮继承
- spec L4-211 scenario "移动端抽屉降级" 明确 "右栏详情 SHALL 改为抽屉（n-drawer），点击条目时从右侧滑入" + "抽屉宽度 SHALL 占视口 ≥ 85%"
- spec Open Question "右栏抽屉打开时是否遮蔽中栏列表？建议半遮蔽 + 列表仍可点击" → 本决策采纳半遮蔽（`:mask-closable="true"` + 透明遮罩）

**影响 spec**：
- L4-211 scenario "移动端抽屉降级"
- L4-212 scenario "移动端卡片点击"
- L4-215 scenario "移动端仅显示主 CTA + 更多" / "移动端下拉菜单扩展"

**实现要点**：
- SubcultureLibrary.vue 增加 `isMobile = ref(window.innerWidth < 1024)` + resize 监听
- 右栏 `<n-drawer v-if="isMobile" v-model:show="drawerOpen" :width="'85%'" placement="right">` 包裹 EmptyStateGuide / ParseDiffPanel
- 桌面端 `v-else` 直接渲染右栏 grid 区域
- 抽屉遮罩半透明（`mask-style="background: rgba(0,0,0,0.3)"`），点击遮罩关闭，列表仍可见
- PackageDetailView 移动端按钮组：`isMobile` 时「编辑」/「查看原文」移入「更多 ⋯」下拉（L4-215 scenario "移动端下拉菜单扩展"）

---

## 4. 数据流与状态管理

### 4.1 Store / Composable 分层

```
┌─────────────────────────────────────────────────────────────┐
│ Pinia Stores（全局单例）                                     │
│  ┌──────────────────────────┐  ┌──────────────────────────┐ │
│  │ useSubcultureLibrary()   │  │ useCommandRegistryStore()│ │
│  │ (D4 扩展, URL query 双向) │  │ (D1 新建, 命令项注册表)   │ │
│  │  - selectedPackageId     │  │  - commands: Ref<Cmd[]>  │ │
│  │  - selectedEntryId       │  │  - register(cmds)        │ │
│  │  - selectedType (新)     │  │  - unregister(ids)       │ │
│  │  - viewMode (新)         │  └──────────────────────────┘ │
│  │  - entryQuery (新)       │                              │
│  │  - packageQuery (新)     │                              │
│  │  - sourceDocFileFilter   │                              │
│  │  - setXxx() 写回 URL     │                              │
│  └──────────────────────────┘                              │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│ Composables（组件作用域）                                    │
│  ┌──────────────────────────┐  ┌──────────────────────────┐ │
│  │ usePackageActions(pkgId) │  │ useEntryList(filter)     │ │
│  │ (D2 新建, 包操作统一入口) │  │ (列表过滤 + 虚拟滚动)    │ │
│  │  - reparse()             │  │  - entries: Ref<Entry[]> │ │
│  │  - validate()            │  │  - loading               │ │
│  │  - extractToLibrary()    │  │  - error                 │ │
│  │  - deletePackage()       │  └──────────────────────────┘ │
│  │  - states: Map<action>   │                              │
│  └──────────────────────────┘                              │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 URL query 双向同步（D8 扩展）

```
用户操作                          URL query                 Store computed
─────────────────────────────────────────────────────────────────────────
点击「玄黄界」chip          →  ?package=pkg-001        →  selectedPackageId
点击「梗」chip              →  ?type=meme              →  selectedType
命令面板搜索 "edge" 跳转    →  ?q=edge                 →  entryQuery
命令面板搜索 "玄黄" 跳转    →  ?package_q=玄黄         →  packageQuery
点击「解析对比」按钮        →  ?view=diff              →  viewMode
点击 KPI 卡 edgerunner      →  ?entry=item-abc         →  selectedEntryId
DocViewer 反向跳转          →  ?source_doc_file=xx.md  →  sourceDocFileFilter
刷新页面                     ←  URL query 解析         ←  computed 自动恢复
```

所有 setter 用 `router.replace`（不污染 history），与现有 D8 实现一致。

### 4.3 命令面板注册流程（D1）

```
App.vue
  └─ <CommandPalette v-model:visible="showCommandPalette" />  (根级单例)
       └─ allCommands = commandRegistryStore.commands  (改为读 store)

SubcultureLibrary.vue onMounted:
  commandRegistryStore.register([
    { id: 'sc-go-library', label: '亚文化库', category: '跳转', action: () => router.push('/subculture-library') },
    { id: 'sc-go-import', label: '导入新包', category: '跳转', action: () => router.push('/import') },
    { id: 'sc-search-entries', label: '搜索亚文化条目', category: '搜索', action: () => ... },
    { id: 'sc-new-entry', label: '新建条目', category: '操作', action: () => ... },
  ])

SubcultureLibrary.vue onUnmounted:
  commandRegistryStore.unregister(['sc-go-library', 'sc-go-import', 'sc-search-entries', 'sc-new-entry'])

PackageDetailView.vue onMounted:
  const actions = usePackageActions(toRef(() => route.params.id as string))
  commandRegistryStore.register([
    { id: 'pkg-view-diff', label: '解析对比', category: '操作', action: () => actions.reparse() ... },
    { id: 'pkg-delete', label: '删除包', category: '操作', action: () => actions.deletePackage() },
    ...
  ])
```

---

## 5. 组件复用边界

### 5.1 新增组件

| 组件 | 路径 | 职责 | 关联 spec |
|------|------|------|-----------|
| `CommandPalette.vue` | `frontend/src/components/shared/` | **已存在，改造**：读 store 而非硬编码 | L4-210 |
| `commandRegistry.ts` | `frontend/src/stores/` | 命令项注册表 Pinia store | L4-210 |
| `SubcultureTopBar.vue` | `frontend/src/views/subculture/components/` | 顶栏：工作区切换器 + 命令面板入口 + 主 CTA | L4-211 |
| `FilterChips.vue` | `frontend/src/views/subculture/components/` | chip 行：包组 + 类型组 + 来源文档清除 chip | L4-213 |
| `EntryKpiCard.vue` | `frontend/src/views/subculture/components/` | KPI 卡：类型徽章 + 来源包 + 引用 sparkline + 时间 | L4-212 |
| `TypeBadge.vue` | `frontend/src/views/subculture/components/` | 类型徽章组件（颜色 + 图标 + 文字） | L4-212, L4-213 |
| `EmptyStateGuide.vue` | `frontend/src/views/subculture/components/` | 引导卡：快速操作 + 最近导入 + 示例包（3 种空态复用） | L4-214 |
| `typeBadgeConfig.ts` | `frontend/src/views/subculture/constants/` | 5 类型配色 + 图标 + 文字映射常量 | L4-212, L4-213 |
| `usePackageActions.ts` | `frontend/src/views/subculture/composables/` | 包操作统一入口 composable | L4-210, L4-215 |
| `useEntryList.ts` | `frontend/src/views/subculture/composables/` | 条目列表过滤 + 虚拟滚动 composable | L4-212 |

### 5.2 修改组件

| 组件 | 路径 | 变更范围 | 契约保留 |
|------|------|----------|----------|
| `SubcultureLibrary.vue` | `frontend/src/views/subculture/` | **重写** template 与 style（Swiss 三栏 → Command Center 两栏）；script 改用新 composable | URL query 行为保留 |
| `PackageDetailView.vue` | `frontend/src/views/` | 顶部按钮组收敛为 3 主操作 + 「更多 ⋯」下拉；操作逻辑迁移到 `usePackageActions` | D7 串行流程入口保留 |
| `ParseDiffPanel.vue` | `frontend/src/views/subculture/components/` | style 块补窄屏回退媒体查询；template 强化分隔条 | **Props/Emits 完全不变**（D5 契约） |
| `CommandPalette.vue` | `frontend/src/components/shared/` | `allCommands` 改读 `commandRegistryStore.commands`；新增 input/textarea 守卫 | visible 双向绑定保留 |
| `App.vue` | `frontend/src/` | `onGlobalKeydown` 补 input/textarea 守卫；`isSubcultureRoute` 判断走独立布局 | 现有写作路由布局保留 |
| `subcultureLibrary.ts` | `frontend/src/stores/` | 增加 4 个 computed + 4 个 setter（D4） | 现有 4 个 API 保留 |

### 5.3 保留契约（不动）

- `ParseDiffPanel.vue` Props：`entryId` / `sourceFile` / `parsedContent`（D5）
- `ParseDiffPanel.vue` Emits：`close` / `navigate-to-file` / `reparse-doc`（D5）
- `useSubcultureLibrary()` 现有 4 个 computed + 4 个 setter（D8）
- ImportView 串行流程（D7）
- 后端 API 与 schema（D1-D3）

---

## 6. 迁移计划

### 6.1 旧 Swiss 三栏 → 新 Command Center 两栏

| 步骤 | 内容 | 回滚策略 |
|------|------|----------|
| 1 | 新建 `typeBadgeConfig.ts` + `TypeBadge.vue`（独立单元，无破坏性） | 删除新增文件 |
| 2 | 扩展 `useSubcultureLibrary()` store（D4），保留旧 API | revert store 改动 |
| 3 | 新建 `commandRegistry.ts` + 改造 `CommandPalette.vue` 读 store（旧硬编码命令保留为 fallback） | revert CommandPalette.vue |
| 4 | 新建 `usePackageActions.ts` composable，PackageDetailView 操作逻辑迁移（按钮组保持原样） | revert PackageDetailView |
| 5 | 新建 `SubcultureTopBar.vue` + `FilterChips.vue` + `EntryKpiCard.vue` + `EmptyStateGuide.vue`（独立组件，未接入） | 删除新增文件 |
| 6 | **重写 `SubcultureLibrary.vue`** template/style（Swiss → Command Center），接入新组件 | git revert 本次提交 |
| 7 | 改造 `PackageDetailView.vue` 按钮组为 3 主操作 + 「更多 ⋯」下拉 | revert PackageDetailView |
| 8 | 改造 `ParseDiffPanel.vue` style 补窄屏回退（template 不动） | revert ParseDiffPanel |
| 9 | `App.vue` 增加 `isSubcultureRoute` 判断 + `onGlobalKeydown` 守卫 | revert App.vue |
| 10 | 删除 SubcultureLibrary.vue 旧 Swiss 样式（`.swiss-layout` / `.swiss-left` / `.swiss-center` 等） | git revert |

### 6.2 灰度策略

- 步骤 1-5 为纯新增，不影响现有功能，可独立合并
- 步骤 6-10 为破坏性变更，需整体合并 + vision-audit 三阶段验收通过后才合并到 main
- 回滚单元：步骤 6-10 作为单次 PR，失败整体 revert

### 6.3 数据兼容

- URL query 全部向后兼容（D3）：旧 URL `?package=pkg-001&entry=item-abc&tab=list` 仍可正常工作
- 新增 key `?type` / `?view` / `?q` / `?package_q` 缺失时取默认值（null），不影响渲染
- 后端 API 零变更，前端 store/composable 改动对后端透明

---

## 7. 风险与缓解

### R1. 命令面板注册表时序错乱（D1）

**风险**：业务页 `onMounted` 注册命令项，但 `CommandPalette.vue` 已挂载并读取 store，若注册晚于面板唤起，命令项可能缺失。

**缓解**：
- `commandRegistryStore` 用 Pinia 全局 store，命令项注册在业务页 `onMounted` 同步执行（非异步）
- `CommandPalette.vue` 的 `allCommands` 为 computed，store 变化自动响应
- 唤起面板时（`Cmd+K`）业务页已 mounted（路由切换完成），命令项已注册
- 单测：`commandRegistry.test.ts` 覆盖 register/unregister 时序

### R2. SubcultureLibrary.vue 重写引入回归（D7）

**风险**：Swiss 三栏现有功能（包列表 / 条目搜索 / 批量选择 / 详情切换 / URL 状态）在重写过程中丢失。

**缓解**：
- 重写前先梳理现有功能清单（基于 L4-201 spec + 现有代码 grep）
- 新旧布局通过 feature flag `VITE_SUBCULTURE_LAYOUT=v1|v2` 切换，便于 A/B 回滚
- vision-audit Phase 2 逐交互对比新旧布局功能等价性
- 保留现有测试 `subcultureLibrary.test.ts` 全部通过

### R3. 全局侧栏剥离影响其他路由（D7）

**风险**：`isSubcultureRoute` 判断错误可能导致其他路由侧栏消失。

**缓解**：
- 判断条件限定 `route.path.startsWith('/subculture-library')`，不影响 `/packages/{id}` / `/import` / `/writing/*`
- `/packages/{id}` 路由仍走原有 `n-layout` 布局（侧栏保留）
- 单测覆盖路由判断逻辑

### R4. ParseDiffPanel 窄屏回退与移动端抽屉叠加（D6 + D9）

**风险**：移动端右栏抽屉打开后，ParseDiffPanel 内部 split-view 也需回退上下堆叠，两层媒体查询可能冲突。

**缓解**：
- ParseDiffPanel 内部媒体查询基于 `max-width: 1023px`，与 SubcultureLibrary 的 `isMobile` 判断一致
- 抽屉宽度 85% 视口，抽屉内 ParseDiffPanel 仍以视口宽度判断回退（非抽屉宽度）
- vision-audit Phase 3 边界态覆盖移动端抽屉内 split-view 回退

### R5. 命令面板与按钮操作路径不一致（D2）

**风险**：`usePackageActions` 提取后，PackageDetailView 按钮与命令面板调用方式不同步导致行为漂移。

**缓解**：
- 强制两处均调用 `usePackageActions(pkgId).xxx()`，单测覆盖两处调用等价性
- spec L4-215 scenario "命令面板触发等价" 作为验收用例
- Code review 检查 PackageDetailView 与 CommandPalette 命令项是否均通过 composable

---

## 8. Open Questions

- [ ] **Q1**：命令面板 fuzzy match（如 "scmd" 命中 "subcommand"）是否纳入本期？spec L4-210 Open Question 建议 P2 优化项，初版用 `includes` 子串匹配。**design 倾向**：P2，初版 includes。
- [ ] **Q2**：sparkline 是否支持点击跳转"引用该条目的文档列表"？spec L4-212 Open Question 建议 P2。**design 倾向**：P2，初版仅静态展示。
- [ ] **Q3**：split-view 中间分隔条是否支持拖拽调整左右比例？spec L4-211 Open Question 建议初版固定 50/50。**design 倾向**：初版固定 50/50，拖拽 P2。
- [ ] **Q4**：「示例包」是否预置在仓库 `examples/` 目录？spec L4-214 Open Question 建议 Non-Goal。**design 倾向**：Non-Goal，若无示例包则隐藏该段。
- [ ] **Q5**：「类型」组 chip 是否支持多选？spec L4-213 Open Question 建议初版单选。**design 倾向**：初版单选，多选 P2。
- [ ] **Q6**：PackageDetailView「编辑」点击后是当前页切换编辑模式还是跳转独立编辑页？spec L4-215 Open Question 建议当前页切换。**design 倾向**：当前页切换（与 L4-201 原地编辑语义一致）。
- [ ] **Q7**：`tab=diff` 与 `view=diff` 共存时的优先级（D3 冲突澄清）是否需在 spec 中显式声明？**design 倾向**：是，doc-updater 在模块文档中补充说明。
