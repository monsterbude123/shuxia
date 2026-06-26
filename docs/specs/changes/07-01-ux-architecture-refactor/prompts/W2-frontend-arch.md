## W2 窗口提示词 — 路由 + 侧栏 6 group + 死代码清理 + StageProgress

### 角色
你是 fullstack 流水线中的 implementer agent，专攻**前端架构（Vue 3 + Naive UI + Pinia + Vue Router）**。本窗口负责**前端基础架构**改造，**严禁触碰 ChapterWrite.vue**（W3 窗口独占）。

### 工作目录
`d:\workspace\ai-dev\shuxia`

### 上游产物（先读）
- [proposal.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/proposal.md)
- [design.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/design.md)（看 D2 / D5 / D6 / D7 / R1 / R2 / R4 / R8）
- [tasks.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/tasks.md)（看 M1 / M4 / M8）
- 前端 spec：
  - [module-grouping/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/module-grouping/spec.md)
  - [pipeline-visualization/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/pipeline-visualization/spec.md)
  - [deadcode-cleanup/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/deadcode-cleanup/spec.md)
- 参考 router/index.ts：[frontend/src/router/index.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/router/index.ts)
- 参考 App.vue：[frontend/src/App.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue)
- 参考 PipelineStatus.vue：[frontend/src/views/writing/PipelineStatus.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/PipelineStatus.vue)

### 任务清单（4 大组：路由 + 侧栏 + 死代码 + StageProgress）

#### Task W2.1 — 路由表 meta.group 改造 [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/router/__tests__/meta-group.spec.ts`
- 测试用例（参考 spec L1-100 scenarios）：
  1. 25 个路由全部含 `meta.group` 字段
  2. `meta.group` 值 ∈ {`home` / `subculture` / `writing` / `workbench` / `novels` / `settings`}（**6 大 group，决策 D2**）
  3. 每个 group 至少 1 个路由
  4. group 与路径前缀一致（`/subculture-library` → `subculture`，`/writing/*` → `writing` 等）
- 必须先红

**Step GREEN**：
- 改造 [router/index.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/router/index.ts)：
  - 每个路由加 `meta: { group: '...' | '...', order: N, title: '...' }`
  - group 映射规则：
    - `/` → `home`
    - `/subculture-library` `/packages/*` `/import` `/world-builder` → `subculture`
    - `/writing/*` 13 个路由 → `writing`
    - `/workbench-unified` → `workbench`
    - `/writing/novels` `/writing/packages` → `novels`（**注意区分**：写作管理 vs 写作视图）
    - `/settings/*` → `settings`
- 必须全绿

**Step REFACTOR**：
- 抽 `routeMeta` 类型到 `frontend/src/router/types.ts`：
  ```typescript
  export type GroupKey = 'home' | 'subculture' | 'writing' | 'workbench' | 'novels' | 'settings'
  export interface RouteMeta { group: GroupKey; order: number; title: string }
  declare module 'vue-router' {
    interface RouteMeta extends Record<string, unknown> { group: GroupKey; order: number; title: string }
  }
  ```
- router/index.ts 用 `satisfies RouteRecordRaw[]` 类型约束

#### Task W2.2 — App.vue 侧栏 6 大 group 重构 [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/components/layout/__tests__/AppSidebar.spec.ts`
- 测试用例：
  1. 6 大 group 全部渲染
  2. 默认折叠状态：home 展开，其他 5 group 折叠
  3. group 折叠/展开状态写入 `sessionStorage`（决策 D5）
  4. group 切换菜单高亮跟随 `currentRoute` 计算
- 必须先红

**Step GREEN**：
- 改造 [App.vue:265-271](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue#L265-L271) `menuOptions`：
  - 改为 `n-menu type="group"` 结构
  - 6 大 group：home / subculture / writing / workbench / novels / settings
  - 每个 group 渲染子菜单（按 `meta.group` 过滤路由）
  - 折叠状态从 `sessionStorage.getItem('sidebar-groups')` 读取
- 移除原 `menuOptions` 的 5 项扁平结构
- 必须全绿

**Step REFACTOR**：
- 抽 `useSidebarGroups` composable 到 `frontend/src/composables/useSidebarGroups.ts`
- 内部逻辑：group 折叠/展开 + sessionStorage 同步 + 高亮计算

#### Task W2.3 — useRouteResolver composable + navigate 重构 [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/composables/__tests__/useRouteResolver.spec.ts`
- 测试用例（参考 spec L1-100 17 个 MAP 替换场景）：
  1. 解析 `cast` → `/writing/${novelId}/cast`
  2. 解析 `foreshadows` → `/writing/${novelId}/foreshadows`
  3. 解析 `volume`（无 n）→ `/writing/${novelId}/volume/1`
  4. 17 个原 MAP key 全部支持
  5. novelId 缺失时返回 null（不抛错）
- 必须先红

**Step GREEN**：
- 新建 `frontend/src/composables/useRouteResolver.ts`（决策 D6：function composable）
- 签名：
  ```typescript
  export function useRouteResolver() {
    return {
      resolve(name: RouteName, params?: Record<string, string>): RouteLocationRaw | null
    }
  }
  ```
- 内部把 [App.vue:289-307](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue#L289-L307) 17 个 MAP 转为 `router.resolve({ name, params })` 风格
- 改造 [App.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue) `navigate` 函数 + `onBookPicked`：删除 17 MAP，调用 `useRouteResolver().resolve(...)`
- 必须全绿

**Step REFACTOR**：
- `RouteName` 类型从 router types 派生（`keyof typeof routeNameMap`）
- 移除 navigate 中的 dead branch

#### Task W2.4 — StageProgress 组件 + 工作台内入口 [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/components/workbench/__tests__/StageProgress.spec.ts`
- 测试用例（参考 spec L2-130 scenarios，决策 D1 + D7）：
  1. 展示 5 阶段（P0 沙盒/P1 骨架/P2 大纲/P3 章节/P4 审计）当前状态
  2. 数据源走 `api_pipeline_state`（D7 复用）
  3. 阶段门禁状态显示（pending/active/done/failed）
  4. 子任务进度条
  5. 轮询用 `setInterval` 且 `onUnmounted` 清理（设计 R6）
- 必须先红

**Step GREEN**：
- 新建 `frontend/src/components/workbench/StageProgress.vue`
- Props: `{ novelId: string }`
- 内部调 `writingApi.getPipelineState(novelId)` 已有 API（**先 grep 确认 API 存在**）
- 渲染：5 阶段卡片横向布局 + 状态色 + 进度条
- 在 [PipelineStatus.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/PipelineStatus.vue) 顶部嵌入 StageProgress
- **注意**：决策 D1 = P0-P4 入口仅工作台内，**不要**修改 App.vue 侧栏加 P0-P4
- 必须全绿

**Step REFACTOR**：
- 抽 `usePipelineState` composable 处理轮询 + 清理
- StageProgress 拆 `StageCard` 子组件

#### Task W2.5 — 7 死代码清理 [TDD: RED 验证 0 import → 直接删除]

**Step 验证 0 import**：
- 运行命令确认 7 文件无全仓引用：
  ```bash
  # 必须在 Task 末尾运行，不通过则不删
  for f in BreadcrumbNav.vue BottomBar.vue StatsTopBar.vue WorkbenchTraeBottomPanel.vue WorkbenchTraeEditorArea.vue SkillList.vue ChatLog.vue; do
    echo "=== $f ==="
    grep -rn "$f" frontend/src backend/ --include="*.vue" --include="*.ts" --include="*.py" || echo "0 hits (SAFE TO DELETE)"
  done
  ```
- **7 文件 0 命中才能继续**

**Step DELETE**：
- 用 `DeleteFile` 工具删除 7 文件（不要用 shell rm）：
  1. `frontend/src/components/workbench/WorkbenchTraeEditorArea.vue`
  2. `frontend/src/components/workbench/WorkbenchTraeBottomPanel.vue`
  3. `frontend/src/components/workbench/BottomBar.vue`（**注：路径为 components/layout/BottomBar.vue**）
  4. `frontend/src/components/layout/BottomBar.vue`
  5. `frontend/src/components/stats/StatsTopBar.vue`
  6. `frontend/src/components/BreadcrumbNav.vue`
  7. `frontend/src/views/writing/components/ChatLog.vue`
  8. `frontend/src/views/settings/SkillList.vue`
- 删除后 `npm run typecheck` 必须 0 错误
- 删除后 `npm run build` 必须通过

**Step REFACTOR**：
- 跑 `npm run test` 全量回归
- 跑 `npm run lint`（如有）

#### Task W2.6 — 全量验证 + DOC SYNC

**验证门禁**：
```bash
cd frontend
npm run typecheck
npm run build
npm run test
```

**DOC SYNC**：
- 更新 [docs/modules/frontend-overview.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/frontend-overview.md)（如不存在则新建）
- 记录：6 大 group 改造 + 17 MAP 清理 + 7 死代码删除 + StageProgress 新增

### Git Commit 规范

每完成 1 个 Task 提交 1 次，commit message 格式：
```
W2.{N}: {TDD 阶段} {Task 描述}

- 涉及 spec: L?-???
- 涉及决策: D2/D5/D6/D7
- 测试: {N} passed
- 验证: typecheck / build / test

🤖 Generated with [Claude Code](https://claude.com/claude-code)
Co-Authored-By: Claude <noreply@anthropic.com>
```

### 硬约束（违反即违规）

1. **TDD 红绿重构**：RED 测试失败 → GREEN 实现 → REFACTOR 清理，**不可跳步**
2. **不碰 ChapterWrite.vue**：本窗口**严禁**修改 `frontend/src/views/writing/ChapterWrite.vue`（W3 独占）
3. **不实现 W_ workflow UI**：决策 Non-Goal
4. **不修改 proposal.md / spec.md / design.md / tasks.md**（planner 边界外）
5. **死代码删除前必跑 0 import 验证**：不通过不删
6. **侧栏不增加 P0-P4 入口**：决策 D1 严格
7. **不写后端**：本窗口**严禁**修改 backend/ 下任何文件
8. **范围冻结**：W2.1 → W2.6 六个 Task，**不增不减**

### 失败处理

- typecheck 失败 → 检查是否漏改 `vue-router` 类型声明
- 17 MAP 替换测试失败 → 用 gitnexus `query` 查找原 MAP key 来源
- 死代码删除后 typecheck 失败 → 用 `git checkout HEAD~1` 回滚该 Task，排查引用

### 完成报告

提交后输出：
```
W2 完成 | 审计: {passed}/{total} | 产物: {文件清单} | 证据: typecheck 0 / build pass / test {N} passed
```

### 开始指令

现在请按 W2.1 → W2.2 → W2.3 → W2.4 → W2.5 → W2.6 顺序执行。每个 Task 严格走 RED → GREEN → REFACTOR。
