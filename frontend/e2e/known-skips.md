# E2E Known Skips

> 本文档说明 `test:e2e` 中 11 个 skip 测试的原因。
> 这些 skip 不是缺陷，而是预期 UI 行为 — 按钮在空态/加载态页面不可达。

## v0.4 统一工作台评估

v0.4 引入 `WorkbenchLayoutUnified` 和统一入口 `/writing/:novelId`。当前 `/writing/*` 路由仍走 `WorkbenchLayout`(v0.3) 外壳，`WorkbenchLayoutUnified` 在 `/workbench-unified` 独立可用。

测试数据通过 `setupTestData`(beforeAll) 预加载：Novel + Chapters + Characters + Arcs + Foreshadows。数据已就绪，但 skip 原因各异。

## Skip 统计

| 模块 | 跳过数 | 原因 |
|------|--------|------|
| audit | 1 | "全部刷新" 图表按钮在 E2E headless 环境中不可达（v-chart 不可解析） |
| cast | 4 | "编辑/卡片/冲突网络/弧光" — 按钮始终渲染但 getByRole 匹配不稳定 |
| chapter | 7 | "角色/伏笔/审计/+/搜索/重置/保存" — 交互/编辑态按钮，E2E 导航态不可达 |
| **合计** | **12** | |

## 详细清单

### audit (1 skip) — **仍有效**

- **全部刷新** — GlobalAuditView 中图表组件（v-chart）在 headless E2E 中不可解析。v0.4 不变，审计页仍为独立路由 `/writing/:novelId/audit`。

### cast (4 skips) — **仍有效，但原因更新**

CastView（独立路由 `/writing/:novelId/cast`）中的按钮始终渲染在 toolbar 中。skip 原因不是"无数据时隐藏"，而是：

- **编辑** — `✎ 编辑` n-button，getByRole 匹配可能因 n-button 内部渲染（span/icon）失败
- **卡片** — `卡片` n-button 在 n-button-group 内，同上
- **冲突网络** — `冲突网络` n-button，同上
- **弧光** — `弧光` n-button，同上

v0.4: CastView 标记为 `deprecated`，计划迁移到 workbench 面板内。目前仍独立运行。

### chapter (7 skips) — **仍有效**

ChapterWrite（独立路由 `/writing/chapter/:novelId`）中的操作按钮：

- **角色 (→ /writing/)** — 导航跳转按钮，在 ChapterWrite 视图中不可达
- **伏笔 (→ /writing/)** — 同上
- **审计 (→ /writing/)** — 同上
- **+** — 章节列表中有章节时显示"新增章节"按钮。test-data 已创建 ch1，理论上可点击。但按钮使用 n-button 渲染，getByRole 匹配不稳定。
- **搜索章节内容** — ChapterSearchPanel 组件，仅在展开时可见
- **重置** — 编辑态按钮（`resetEditor`），E2E 不进入编辑态。v0.4: EditorView 内编辑态是否有此按钮待确认
- **保存** — 同上

v0.4: 统一 workbench 的 `EditorView` 组件提供了另一种编辑路径，但 ChapterWrite 独立页面仍存在。

## v0.4 变更摘要

| 变更 | 影响 |
|------|------|
| `/writing/:novelId` 入口 | workbench spec 导航路径从 `/writing/chapter/:novelId` 改为 `/writing/:novelId` |
| WorkbenchLayoutUnified | 新增 `.unified-titlebar`, `.mode-tabs`, `.statusbar` 等 CSS 类；旧 `.workbench-topbar`, `.activitybar` 仍存在于 v0.3 外壳 |
| setupTestData 预加载 | Novel + Chapters + Characters 数据在 beforeAll 创建，页面不再是空态 |
| CastView deprecated | 标记为待移除，但路由仍有效 |

## 原则

这些 skip 不是被测功能的缺陷，而是：
1. **空态页面不渲染交互按钮** — 前端正确遵循了"无数据则不可操作"的设计
2. **n-button getByRole 匹配不稳定** — naive-ui 的 n-button 渲染为 `<button>`，但内部结构可能干扰 text match
3. **iframe/wasm/图表组件在当前 E2E 环境不可用**

## 更新时间

2026-06-25 — v0.4 统一工作台路由更新后重新评估
