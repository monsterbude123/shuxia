# Proposal — 工作台双模式切换：便利模式 / 专家模式

> **创建**: 2026-06-25 | **状态**: draft（v2 改版）
> **关联**:
>   - [04-22-workbench-integration-final](../04-22-workbench-integration-final/proposal.md) — 工作台后端整合（已完成，orchestrator 已交付）
>   - [04-22-workbench-integration-final/specs/workbench-integration/spec.md](../04-22-workbench-integration-final/specs/workbench-integration/spec.md) — BDD 参考规格
>   - [docs/modules/engine.md](../../../modules/engine.md) — 写作引擎模块文档
>   - [docs/modules/interfaces.md](../../../modules/interfaces.md) — 接口层模块文档
> **变更性质**: 前端架构收敛 + 双模式 UI 分化，后端不动，纯前端差异

---

## Why — 为什么做

当前项目存在 3 个 workbench layout 文件，其中 2 个是死代码：

| 文件 | 状态 | 数据源 | 路由 |
|------|------|--------|------|
| `WorkbenchLayout.vue` | 旧版，未使用 | ActivityBar + mockPipelineNodes（纯假数据） | 无路由直接使用 |
| `WorkbenchLayoutTrae.vue` | deprecated | mockTasks + mockMessages（纯 fake data） | `/workbench-trae` → 重定向到 unified |
| `WorkbenchLayoutUnified.vue` | v0.4 统一版 | taskPanelStore + tabStore + useModelRouter | `/workbench-unified` |

同时，用户存在两个差异悬殊的使用场景，3 layout 方案无法覆盖：

| 场景 | 用户画像 | 核心诉求 | 当前缺失 |
|------|---------|---------|---------|
| **日常写作** | "一键操作"型，跟着固定流程走 | 简洁编辑器 + Agent 对话 + 伏笔警告，预置提示词模板，低认知负荷 | Old/Trae 布局都不匹配，`/writing/:novelId` 渲染的是卡片入口页而非工作视图 |
| **深度编排** | 对 AI 任务编排灵活度和适应能力要求高 | 完整 Trae IDE 布局，7 ModeTab + DAG Builder + ContextInspector + 文件树 | Unified 已覆盖，但缺少与便利模式的切换入口 |

**决策**：删除 Old + Trae 两个废弃 layout，保留 Unified 作为**专家模式**，增强 `/writing/novels` 作为**便利模式**，用 Switch 控件一键切换。后端 orchestrator（04-22 已交付）不变。

## What — 做什么

### 核心变更

1. **删除 deprecated layout 文件**：`WorkbenchLayout.vue`（旧版）和 `WorkbenchLayoutTrae.vue`（已标记 deprecated），连带清除其关联的 mock 数据（`mockPipelineNodes`、`mockStreamEvents`、`mockTasks`、`mockMessages`、`mockMarkdownLines`）
2. **便利模式 = `/writing/novels` 视图增强**：编辑器主体 + AgentChat 右侧面板 + 伏笔警告底栏。预置提示词模板（"扩写这段"、"润色文笔"、"生成伏笔"等），一键操作，面向固定的创作流程
3. **专家模式 = `/workbench-unified`**（`WorkbenchLayoutUnified.vue`）：完整 Trae IDE 布局，7 ModeTab + DAG Builder + ContextInspector + 文件树 + 底栏多面板，面向高级编排
4. **Switch 控件**：一个开关控件（Toggle/Switch），用户一键在便利模式和专家模式间切换，偏好持久化到 localStorage（`shuxia-workbench-mode`）
5. **数据层统一**：便利模式和专家模式共享同一套 store（`taskPanelStore + tabStore + useModelRouter`），差异纯在 UI 层
6. **路由改造**：`/writing/:novelId` 根据当前模式加载对应视图（便利 → WritingWorkspaceView 增强版，专家 → WorkbenchLayoutUnified），模式切换时无需跳路由

### 不变

- 后端 orchestrator、API 端点、数据表一概不动（04-22 已完成）
- Unified 的 7 个 ModeTab、StatusBar 写作语义化已由 04-22 覆盖，不重复
- 文件树 CRUD、ContextInspector、AgentBuilder 测试运行等 04-22 的能力不重复
- 编辑器内联 Diff 不在此范围（04-22 P0 已覆盖）

---

## Capabilities

| 能力 | 规格 | 优先级 |
|------|------|--------|
| 模式切换机制 | [specs/mode-switching/spec.md](specs/mode-switching/spec.md) | P0 |
| 便利模式预设模板 | [specs/convenience-presets/spec.md](specs/convenience-presets/spec.md) | P0 |
| Mock 清除 + 文件删除 | [specs/mock-removal/spec.md](specs/mock-removal/spec.md) | P0 |
| 数据层统一 | [specs/data-layer-unification/spec.md](specs/data-layer-unification/spec.md) | P0 |
| 路由改造 | [specs/route-refactoring/spec.md](specs/route-refactoring/spec.md) | P1 |

## Non-Goals

- 不修改后端 orchestrator（04-22 已交付，便利/专家差异纯前端）
- 不新增后端 API
- 不改变 Unified 布局结构（`WorkbenchLayoutUnified.vue` = 专家模式最终形态）
- 不新增 ModeTabs
- 不引入新的外部依赖
- 不修改已有 spec 文件（spec 更新由 spec-writer 后续处理）

## 里程碑

| 里程碑 | 内容 | 验收 |
|--------|------|------|
| M1 | 文件清理 | `WorkbenchLayout.vue` + `WorkbenchLayoutTrae.vue` 已删除，关联 mock 数据已清除，`vue-tsc --noEmit` 0 error |
| M2 | 模式切换 | Switch 控件可用，便利↔专家一键切换，偏好持久化到 localStorage，后台无报错 |
| M3 | 便利模式预设 | `/writing/novels` 视图增强：编辑器 + AgentChat 右侧面板 + 伏笔警告底栏 + 预置提示词模板可用，一键触发 |
| M4 | 全量验收 | `npm run typecheck` 0 + E2E 双模式路由加载 + vision-audit 便利/专家模式 UI 审查通过 |
