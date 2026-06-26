# Spec — 文件清理（Deprecated Layout + Mock 数据删除）

> **关联 Proposal**: [../../proposal.md](../../proposal.md)
> **创建**: 2026-06-25 | **改写**: 2026-06-25（方向从"mock 清除接入 store"改为"deprecated 文件及引用清理"）
> **编号体系**: L0-L4，续自 04-22（L0:001+），本 capability 起始 L0-003

---

## ADDED Requirements

### [L0-003] Requirement: WorkbenchLayout.vue 文件删除

`WorkbenchLayout.vue` 是全 mock 驱动的旧版工作台布局，已被 `WorkbenchLayoutUnified.vue` 完全取代。其通过 `App.vue` 的 `isWritingRoute` 条件渲染挂载，删除后该位置替换为统一 workbench。

#### Scenario: 文件已物理删除

- **WHEN** 执行 `Test-Path frontend/src/layouts/WorkbenchLayout.vue`
- **THEN** 结果 SHALL 为 `False`

#### Scenario: App.vue 中 import 已移除

- **WHEN** 审查 `frontend/src/App.vue` 的 `<script setup>` 区域
- **THEN** SHALL NOT 存在 `import WorkbenchLayout from "./layouts/WorkbenchLayout.vue"`

#### Scenario: App.vue 模板中旧 layout 条件渲染已迁移

- **WHEN** 审查 `frontend/src/App.vue` 模板
- **THEN** SHALL NOT 存在 `<WorkbenchLayout v-if="isWritingRoute">` 标签
- **AND** `isWritingRoute` 路径 SHALL 渲染统一 workbench（`WorkbenchLayoutUnified` 或路由驱动的等价视图）

#### Scenario: 文件内联 mock 数据随文件一并删除

- **WHEN** 执行 `rg "mockPipelineNodes|mockStreamEvents" frontend/src/`
- **THEN** 结果 SHALL 返回空

---

### [L0-004] Requirement: WorkbenchLayoutTrae.vue 文件删除

`WorkbenchLayoutTrae.vue` 已标记 `<!-- deprecated: v0.4 统一工作台完成后移除 -->`，当前 `/workbench-trae` 路由已重定向至 `/workbench-unified`。删除文件及其路由注册。

#### Scenario: 文件已物理删除

- **WHEN** 执行 `Test-Path frontend/src/layouts/WorkbenchLayoutTrae.vue`
- **THEN** 结果 SHALL 为 `False`

#### Scenario: `/workbench-trae` 路由已删除

- **WHEN** 审查 `frontend/src/router/index.ts`
- **THEN** SHALL NOT 存在 `path: '/workbench-trae'` 的路由注册（含 redirect）

#### Scenario: 文件内联 mock 数据随文件一并删除

- **WHEN** 执行 `rg "mockTasks|mockMessages|mockMarkdownLines" frontend/src/`
- **THEN** 结果 SHALL 返回空

---

### [L0-005] Requirement: Trae 专属子组件删除

`WorkbenchTraeLeftPanel.vue` 仅被 `WorkbenchLayoutTrae.vue` 引用，删除 layout 后该组件无任何其他引用，应一并删除。

#### Scenario: WorkbenchTraeLeftPanel.vue 已删除

- **WHEN** 执行 `Test-Path frontend/src/components/workbench/WorkbenchTraeLeftPanel.vue`
- **THEN** 结果 SHALL 为 `False`

#### Scenario: 无残留引用

- **WHEN** 执行 `rg "WorkbenchTraeLeftPanel" frontend/src/`
- **THEN** 结果 SHALL 返回空

---

### [L0-006] Requirement: 全局引用清理验证

删除后项目不得存在对已删除文件的残余 import、require、或懒加载引用。

#### Scenario: grep 无 WorkbenchLayout 残留引用

- **WHEN** 执行 `rg "WorkbenchLayout\.vue" frontend/src/`
- **THEN** 结果 SHALL 返回空（App.vue 中的 import 已移除，无其他引用）

#### Scenario: grep 无 WorkbenchLayoutTrae 残留引用

- **WHEN** 执行 `rg "WorkbenchLayoutTrae" frontend/src/`
- **THEN** 结果 SHALL 返回空

#### Scenario: 类型检查通过

- **WHEN** 执行 `npm run typecheck`（即 `vue-tsc --noEmit`）
- **THEN** 退出码 SHALL 为 0
- **AND** 输出 SHALL NOT 包含与 `WorkbenchLayout` 或 `WorkbenchLayoutTrae` 相关的类型错误

#### Scenario: 构建通过

- **WHEN** 执行 `npm run build`
- **THEN** 退出码 SHALL 为 0
- **AND** 构建产物 SHALL NOT 包含已删除 layout 的 chunk

#### Scenario: E2E 路由清单更新

- **WHEN** 执行 `npm run test:e2e:manifest`
- **THEN** 生成的路由清单 SHALL NOT 包含对 `WorkbenchLayout.vue` 或 `WorkbenchLayoutTrae.vue` 的引用

---

### [L0-007] Requirement: 便利模式 / 专家模式不受影响

删除的两个 layout 不应被便利模式（`/writing/novels`）或专家模式（`/workbench-unified`）的任何路径所依赖。

#### Scenario: 便利模式不依赖被删除文件

- **WHEN** 执行 `rg -l "WorkbenchLayout\.vue|WorkbenchLayoutTrae" frontend/src/views/writing/`
- **THEN** 结果 SHALL 返回空

#### Scenario: 专家模式不依赖被删除文件

- **WHEN** 执行 `rg -l "WorkbenchLayout\.vue|WorkbenchLayoutTrae" frontend/src/layouts/WorkbenchLayoutUnified.vue`
- **THEN** 结果 SHALL 返回空

---

## 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| `App.vue` 中 `isWritingRoute` 路径依赖旧 layout | HIGH | 删除后该路径替换为路由驱动的 `WorkbenchLayoutUnified`，或删除条件分支直接走 `<router-view />` |
| `FileTree.vue` 注释中引用 `WorkbenchLayout` | LOW | 仅注释文本（`// --- Emit to parent (e.g. WorkbenchLayout) ---`），非代码依赖，无需处理 |
| E2E manifest.json 缓存旧引用 | LOW | 文件清理完成后执行 `npm run test:e2e:manifest` 重新扫描 |
| `frontend/e2e/fixtures/manifest.json` 包含 16 条 `WorkbenchLayout.vue` 引用 | LOW | manifest 为生成文件，文件清理后重新生成即可 |
