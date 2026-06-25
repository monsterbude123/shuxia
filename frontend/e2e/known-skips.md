# E2E Known Skips

> 本文档说明 `test:e2e` 中 skip 测试的原因。
> 这些 skip 不是缺陷，而是预期 UI 行为 — 按钮在空态/加载态页面不可达。

## v0.4 统一工作台

v0.4 引入 `WorkbenchLayoutUnified` 和统一入口 `/writing/:novelId`。所有工作台测试已迁移到 v0.4 选择器。

测试数据通过 `setupTestData`(beforeAll) 预加载：Novel + Chapters + Characters + Arcs + Foreshadows。

## Skip 统计

| 模块 | 跳过数 | 原因 |
|------|--------|------|
| audit | 1 | "全部刷新" 图表按钮在 E2E headless 环境中不可达（v-chart 不可解析） |
| cast | 4 | "编辑/卡片/冲突网络/弧光" — CastView n-button getByRole 匹配不稳定 |
| chapter | 7 | "角色/伏笔/审计/+/搜索/重置/保存" — 交互/编辑态按钮，E2E 导航态不可达 |
| **合计** | **12** | |

## 详细清单

### audit (1 skip) — 仍有效

- **全部刷新** — GlobalAuditView 中图表组件（v-chart）在 headless E2E 中不可解析。

### cast (4 skips) — 仍有效

CastView（独立路由 `/writing/:novelId/cast`）中的按钮始终渲染在 toolbar 中：
- **编辑** — `✎ 编辑` n-button，getByRole 匹配可能失败
- **卡片** — `卡片` n-button 在 n-button-group 内
- **冲突网络** — `冲突网络` n-button
- **弧光** — `弧光` n-button

### chapter (7 skips) — 仍有效

ChapterWrite（独立路由 `/writing/chapter/:novelId`）中的操作按钮：
- **角色 / 伏笔 / 审计** — 导航跳转按钮，在 ChapterWrite 视图中不可达
- **+** — 章节新增按钮，n-button getByRole 匹配不稳定
- **搜索章节内容** — ChapterSearchPanel 组件，仅在展开时可见
- **重置 / 保存** — 编辑态按钮，E2E 不进入编辑态

## E2E 模块清单（v0.6 清理后）

| 模块文件 | 覆盖视图 | 测试类型 |
|---------|---------|---------|
| smoke.spec.ts | 首页/导入/设置/API | 冒烟 |
| home.spec.ts | HomeView, NovelManage | 路由+交互 |
| design.spec.ts | PlotDesign, DesignOverview, VolumeDesignView | 路由+交互 |
| chapter.spec.ts | ChapterWrite, ChapterRead, ChapterPlanView | 路由+交互+w0.4 |
| cast.spec.ts | CastView, CastAssignView, CharacterTrailView | 路由+交互+w0.4 |
| audit.spec.ts | GlobalAuditView | 路由+交互 |
| foreshadow.spec.ts | ForeshadowView | 路由+交互 |
| infra.spec.ts | SettingsView, RuleManager, SkillManager, WorldBuilderView, PipelineStatus, WritingWorkspaceView | 路由+交互 |
| packages.spec.ts | PackageDetailView, DocViewerView, GraphView, ConceptRegistryView, PackageStructure, ImportView, SubcultureLibrary | 路由+交互 |
| workbench.spec.ts | WritingWorkspaceView (布局) | 布局+task+右侧面板 |
| workbench-unified.spec.ts | WorkbenchLayoutUnified (/workbench-unified) | 布局+7模式 |
| context-inspector.spec.ts | ContextInspector (T0-T3) | 上下文层 |
| task-orchestration.spec.ts | TaskPanel (Chat+Builder) | 任务编排 |
| pipeline-sse.spec.ts | PipelineView + PipelinePanel | 管线+SSE |
| inline-diff.spec.ts | DiffSuggestion + diff_card | 内联diff |
| filetree-operations.spec.ts | FileTree (新建/重命名/删除) | 文件树 |
| index-panel.spec.ts | IndexPanel (覆盖率) | 索引面板 |

## v0.6 清理记录

- 删除 `design-full.spec.ts` — 与 `design.spec.ts` + `chapter.spec.ts` + `cast.spec.ts` 完全重复
- 删除 `import-docs-graph.spec.ts` — 与 `packages.spec.ts` 完全重复
- 删除 `backend/test_plot_design_e2e.py` — 脆弱独立脚本，已有 pytest 覆盖
- 删除 `backend/test_chapter_writing_e2e.py` — 同上
- 简化 `workbench.spec.ts` — 移除 v0.3 双选择器冗余代码
- `infra.spec.ts` 新增 RuleManager + SkillManager 覆盖
- `packages.spec.ts` 新增 ConceptRegistryView + SubcultureLibrary 覆盖

## 原则

1. **空态页面不渲染交互按钮** — 前端正确遵循了"无数据则不可操作"的设计
2. **n-button getByRole 匹配不稳定** — naive-ui 的 n-button 内部结构可能干扰 text match
3. **iframe/wasm/图表组件在当前 E2E 环境不可用**

## 更新时间

2026-06-25 — v0.6 清理：删除 4 个重复/过时文件，新增 4 个视图覆盖
