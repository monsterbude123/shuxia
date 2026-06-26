# deadcode-cleanup

> L2-150
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C6
> 状态: draft
> 类型: MODIFIED

7 个死代码文件 SHALL 通过 `DeleteFile` 删除，删除前 SHALL 用 `Grep` 验证全仓 import 数 = 0；`ModeTabs.vue` 已被 06-27-fix 删除（无需处理）；`GraphView.vue` / `RuleManager.vue` 路由仍有效，**非 deprecated**，保留。**业务价值**：减少仓库存量代码与认知负担；删除后 E2E Phase 1 路由清单 SHALL 保持完整（25 路由不受影响）。

## ADDED Requirements

### Requirement: 7 死代码文件验证删除

> 来源: proposal §C6.1（gitnexus 验证：7 个非 8 个）
> 删除清单:
> - frontend/src/components/workbench/WorkbenchTraeEditorArea.vue
> - frontend/src/components/workbench/WorkbenchTraeBottomPanel.vue
> - frontend/src/views/writing/components/ChatLog.vue
> - frontend/src/views/settings/SkillList.vue
> - frontend/src/components/layout/BottomBar.vue
> - frontend/src/components/stats/StatsTopBar.vue
> - frontend/src/components/BreadcrumbNav.vue

#### Scenario: 7 文件全仓 import 验证

- **GIVEN** 死代码删除清单
- **WHEN** 删除前对每个文件执行 `Grep "from.*<FileName>"` + `Grep "import.*<FileName>"` 全仓扫描
- **THEN** 每个文件 SHALL 仅有 0 命中（无任何 import 引用）
- **AND** SHALL NOT 出现 ≥1 命中（否则需保留文件）

#### Scenario: 7 文件物理删除

- **GIVEN** 验证通过（0 命中）
- **WHEN** 执行 `DeleteFile` 7 次
- **THEN** SHALL 删除全部 7 文件
- **AND** SHALL NOT 误删其他文件（精确路径）

#### Scenario: 验证删除后无引用

- **GIVEN** 7 文件已删除
- **WHEN** 全仓 `Grep "WorkbenchTraeEditorArea|WorkbenchTraeBottomPanel|ChatLog|SkillList|BottomBar|StatsTopBar|BreadcrumbNav"`
- **THEN** SHALL 0 命中
- **AND** SHALL NOT 出现 `import.*BreadcrumbNav from` 残留

#### Scenario: E2E 路由清单回归

- **GIVEN** 7 文件已删除
- **WHEN** 跑 E2E Phase 1（22 路由全量）
- **THEN** SHALL 全部 22 路由通过
- **AND** SHALL NOT 因文件删除导致路由不匹配
- **AND** SHALL NOT 因 `vue-tsc` 类型检查失败

#### Scenario: 类型检查通过

- **GIVEN** 7 文件已删除
- **WHEN** 跑 `npm run typecheck`
- **THEN** SHALL 0 错误
- **AND** SHALL NOT 出现"找不到模块"错误

### Requirement: ModeTabs.vue 状态确认（无需操作）

> 来源: proposal §C6.2（已被 06-27-fix W01 删除）

#### Scenario: ModeTabs 已不存在

- **GIVEN** 06-27-fix W01 任务已完成
- **WHEN** 检查文件 `frontend/src/components/ModeTabs.vue`
- **THEN** SHALL 不存在
- **AND** SHALL NOT 需要二次删除

#### Scenario: ModeTabs 全仓无引用

- **GIVEN** ModeTabs.vue 已删除
- **WHEN** 全仓 `Grep "ModeTabs"`
- **THEN** SHALL 0 命中
- **AND** SHALL NOT 出现残留引用

### Requirement: 保留文件确认（非 dead code）

> 来源: proposal §C6.2

#### Scenario: GraphView.vue 保留

- **GIVEN** GraphView.vue 路由 `/packages/:id/graph` 仍有效
- **WHEN** 全仓验证
- **THEN** SHALL NOT 删除 GraphView.vue
- **AND** SHALL 保持路由可达
- **AND** SHALL 保持组件 import 链路（被路由引用）

#### Scenario: RuleManager.vue 保留

- **GIVEN** RuleManager.vue 路由 `/settings/rules` 仍有效
- **WHEN** 全仓验证
- **THEN** SHALL NOT 删除 RuleManager.vue
- **AND** SHALL 保持路由可达

### Requirement: 工作台命名统一（无需操作）

> 来源: proposal §C6.3

#### Scenario: 3 文件命名合规

- **GIVEN** 工作台 3 文件
- **WHEN** 检查命名
- **THEN** `WorkbenchLayoutUnified.vue` / `DynamicWorkbenchRouter.vue` / `ExpertModeDirect.vue` SHALL 保留
- **AND** SHALL NOT 需要重命名（已符合规范）

#### Scenario: 路由引用工作台文件

- **GIVEN** 路由表引用工作台组件
- **WHEN** 全仓 Grep
- **THEN** SHALL 命中 `WorkbenchLayoutUnified` / `DynamicWorkbenchRouter` / `ExpertModeDirect` 至少 1 次
- **AND** SHALL NOT 出现"被引用但文件不存在"

### Requirement: 删除顺序与回滚

#### Scenario: 按目录批量删除

- **GIVEN** 7 文件分散在 3 目录（workbench / writing/components / settings / layout / stats / root components）
- **WHEN** 执行删除
- **THEN** SHALL 按目录分组删除（一次 commit 涉及多目录时，git 可清晰追溯）
- **AND** SHALL NOT 单个 commit 包含其他变更（避免回滚复杂化）

#### Scenario: 删除前 Git 状态干净

- **GIVEN** 删除操作开始
- **WHEN** 检查 `git status`
- **THEN** SHALL 仅有 7 待删除文件（无其他未提交变更）
- **AND** SHALL NOT 与其他 spec 的代码变更混合

#### Scenario: 删除后可回滚

- **GIVEN** 删除完成后
- **WHEN** 用户要求回滚
- **THEN** SHALL 可通过 `git checkout HEAD~1 -- <files>` 恢复
- **AND** SHALL NOT 因删除导致数据丢失（无数据库/状态变更）

## Open Questions

- 7 文件删除是否需要在删除前保留 `.deprecated` 后缀的临时文件？倾向**直接删除**（git 历史可追溯，避免仓库存量）。
- 是否有其他 06-26 / 06-27 周期遗留的 dead code 未列入清单？删除前需 `npx gitnexus analyze` 跑一次完整索引，确保清单完整。
- 删除后是否需要在 CHANGELOG 标注"7 files removed"？项目无 CHANGELOG 规范，依赖 git commit message。
- 工作台 3 文件命名（`WorkbenchLayoutUnified` / `DynamicWorkbenchRouter` / `ExpertModeDirect`）虽不强制改名，但存在 3 种命名风格（统一/Unified/Direct/Expert），是否需要后续规范收敛？proposal 未要求，列为 Non-Goal。
