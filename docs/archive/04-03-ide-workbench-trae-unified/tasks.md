# Tasks — IDE 工作台 Trae 统一版

> **关联 Spec**: [spec.md](./spec.md) v0.4.0
> **创建**: 2026-06-25
> **状态**: Phase 0-5 计划排定，待执行
> **原则**: 后端编排闭环先行；每个任务完成后 grep 验证无 mock 残留；禁止占位 UI

---

## 执行顺序总览

```
Phase 0: 后端编排闭环 (BE-ORCH)        ← 决定前端编排能否去 mock
    ↓
Phase 1: 后端透明化+文件树 (BE-CTX/FILE) ← 决定前端透明化/文件树能否接真实
    ↓
Phase 2: 前端布局骨架+文件树+编排接真实   ← 第一个可演示里程碑
    ↓
Phase 3: 前端透明化+多视图+行内Diff      ← 第二个可演示里程碑
    ↓
Phase 4: 后端基础设施 (BE-INFRA)
    ↓
Phase 5: 前端基础设施接真实+深化
```

**里程碑定义**：
- M1（Phase 2 完成）：Trae 布局（TaskPanel 左 | Editor 中 | 文件树右）+ 编排闭环可运行（非 mock）
- M2（Phase 3 完成）：透明化双层 + 多视图完整 + 行内 Diff
- M3（Phase 5 完成）：全部基础设施接真实，无任何 mock

---

## Phase 0: 后端编排闭环（CRITICAL，阻塞前端）

> **目标**：打通 task_planner → API → 执行器 → SSE 闭环。前端编排去 mock 的前提。

### BE-ORCH-01: task/plan API
- **描述**：新增 `POST /api/v1/writing/{novelId}/task/plan`，调用 `task_planner.analyze_and_plan()` 拆解用户自然语言指令为任务 DAG
- **文件**：
  - `backend/interfaces/api/v1/writing.py` — 新增路由
  - `backend/engine/task_planner.py` — 确认 `analyze_and_plan()` 可用，补全参数
- **输入**：`{instruction: string, novel_id: string, context?: {chapter_num?, agent_id?}}`
- **输出**：`{tasks: BuilderTask[], plan_summary: string}`
- **依赖**：无
- **状态**：⬜ 待开始
- **验证**：curl 调用返回真实任务列表（非 mock）

### BE-ORCH-02: task/builder/run API
- **描述**：新增 `POST /api/v1/writing/{novelId}/task/builder/run`，接收任务 DAG，后端调度执行，SSE 流式推送进度
- **文件**：
  - `backend/interfaces/api/v1/writing.py` — 新增 SSE 路由
  - `backend/engine/task_executor.py` — **新建**，DAG 执行器（拓扑排序 + 并行同层 + onFailure）
- **输入**：`{tasks: BuilderTask[], novel_id: string}`
- **输出**：SSE 流，事件类型 `task_started`/`task_progress`/`task_completed`/`task_failed`/`all_done`
- **依赖**：BE-ORCH-01（复用 task_chat 执行单任务）
- **状态**：⬜ 待开始
- **验证**：提交 3 任务 DAG，SSE 收到 3 个 completed 事件

### BE-ORCH-03: task/templates/{id}/execute API ✅
- **描述**：新增 `POST /api/v1/writing/{novelId}/task/templates/{id}/execute`，加载模板并执行
- **文件**：`backend/interfaces/api/v1/writing.py`
- **依赖**：BE-ORCH-02（复用执行器）
- **状态**：⬜ 待开始

### BE-ORCH-04: agent_router 接真实 LLM
- **描述**：`agent_router.route_agent_call()` 去掉 `_mock_llm_call`，调用真实 LLM Client
- **文件**：`backend/engine/agent_router.py`
- **依赖**：无
- **状态**：⬜ 待开始
- **验证**：调用返回真实 LLM 响应（非 mock 字符串）

### BE-ORCH-05: task_executor.py 执行器 ✅
- **描述**：新建后端 DAG 执行器，复用前端 useTaskOrchestrator 的 Kahn 拓扑逻辑
- **文件**：`backend/engine/task_executor.py` — **新建**
- **能力**：
  - 拓扑排序（Kahn 算法，检测环）
  - 并行同层任务（asyncio.gather）
  - onFailure 策略（stop_all / skip_continue / retry）
  - 每任务调用 `task_chat.run_task_chat()` 执行
  - SSE 推送进度
- **依赖**：BE-ORCH-01
- **状态**：⬜ 待开始

---

## Phase 1: 后端透明化 + 文件树（P0，阻塞前端）

> **目标**：为前端透明化和文件树提供真实 API。

### BE-CTX-01: 章节上下文 GET/PUT API
- **描述**：`GET/PUT /api/v1/writing/{novelId}/chapter/{n}/context`
- **文件**：
  - `backend/interfaces/api/v1/writing.py`
  - `backend/engine/context/builder.py` — **新建**，从 chapter_writing_nodes.context_node 抽取
- **GET 输出**：四层上下文 `{t0_hard, t1_triggered, t2_categorical, t3_dynamic, characters, rules, dimensions, full_prompt}`
- **PUT 输入**：`{locked_items, weight_overrides, removed_items, injected_rules, edited_items}`
- **依赖**：无
- **状态**：⬜ 待开始

### BE-CTX-02: 上下文快照 API
- **描述**：`POST/GET /api/v1/writing/{novelId}/context/snapshots`
- **文件**：`backend/interfaces/api/v1/writing.py`
- **依赖**：BE-CTX-01
- **状态**：⬜ 待开始

### BE-CTX-03: 抽取 context 独立模块
- **描述**：将 `chapter_writing_nodes.context_node` 的四层上下文逻辑抽取为 `engine/context/builder.py`，供 API 和图节点共用
- **文件**：
  - `backend/engine/context/builder.py` — **新建**
  - `backend/engine/graph/chapter_writing_nodes.py` — 改为调用 builder
- **依赖**：无
- **状态**：⬜ 待开始
- **验证**：章节写作图仍正常工作（回归测试）

### BE-FILE-01: 文件树 GET API
- **描述**：`GET /api/v1/writing/{novelId}/files/tree`，返回树状结构
- **文件**：
  - `backend/interfaces/api/v1/writing.py`
  - 新建 `file_tree` 表（见 spec §6）
  - `backend/engine/file_tree_service.py` — **新建**
- **输出**：`FileNode[]` 树状 JSON
- **依赖**：建表
- **状态**：⬜ 待开始

### BE-FILE-02: 文件树 CRUD API ✅
- **描述**：`POST/PUT/DELETE /api/v1/writing/{novelId}/files/{id}`
- **文件**：`backend/interfaces/api/v1/writing.py`
- **依赖**：BE-FILE-01
- **状态**：⬜ 待开始

### BE-FILE-03: 文件移动 API ✅
- **描述**：`POST /api/v1/writing/{novelId}/files/{id}/move`，拖拽改归属
- **文件**：`backend/interfaces/api/v1/writing.py`
- **依赖**：BE-FILE-01
- **状态**：⬜ 待开始

---

## Phase 2: 前端布局骨架 + 文件树 + 编排接真实（里程碑 M1）

> **目标**：第一个可演示里程碑——Trae 布局（TaskPanel 左 | Editor 中 | 文件树右）+ 编排闭环可运行。

### FE-LAYOUT-01: 新建 WorkbenchLayoutUnified.vue ✅
- **描述**：基于 WorkbenchLayoutTrae.vue 重构，采用 adv 布局（TaskPanel 左 | AgentChat+Editor 中 | 右侧切换面板）
- **文件**：`frontend/src/layouts/WorkbenchLayoutUnified.vue` — **新建**
- **布局**：TaskPanel(左260) | AgentChat(中左320) + Editor(中flex) | 右侧切换面板(右260: 📁文件/🔍检查器) | BottomPanel | StatusBar
- **依赖**：无
- **状态**：⬜ 待开始

### FE-LAYOUT-02: 路由切换
- **描述**：`/workbench-unified` → WorkbenchLayoutUnified.vue
- **文件**：`frontend/src/router/index.ts`
- **依赖**：FE-LAYOUT-01
- **状态**：⬜ 待开始

### FE-FILE-01: FileTree 接真实 API
- **描述**：FileTree.vue 去掉 defaultTree mock，调用 `files/tree` API
- **文件**：`frontend/src/components/workbench/FileTree.vue`
- **依赖**：BE-FILE-01
- **状态**：⬜ 待开始
- **验证**：grep 确认无 `defaultTree`/`mock` 残留

### FE-FILE-02: 文件操作接真实 API
- **描述**：新建/重命名/删除/移动调用真实 files API
- **文件**：`frontend/src/components/workbench/FileTree.vue`
- **依赖**：BE-FILE-02, BE-FILE-03
- **状态**：⬜ 待开始

### FE-ORCH-01: useTaskOrchestrator 去 mock ✅
- **描述**：去掉 `sleep(ms)` mockExecute，调用 `task/builder/run` SSE API
- **文件**：`frontend/src/composables/useTaskOrchestrator.ts`
- **依赖**：BE-ORCH-02
- **状态**：⬜ 待开始
- **验证**：grep 确认无 `sleep`/`mockExecute` 残留

### FE-ORCH-02: TaskPanelBuilder 智能拆解接真实
- **描述**：`planFromInstruction` 关键词 mock 改为调用 `task/plan` API
- **文件**：`frontend/src/components/workbench/TaskPanelBuilder.vue`
- **依赖**：BE-ORCH-01
- **状态**：⬜ 待开始

### FE-ORCH-03: 任务进度接 SSE ✅
- **描述**：任务执行状态接 SSE 流式更新
- **文件**：`frontend/src/composables/useTaskOrchestrator.ts`
- **依赖**：FE-ORCH-01
- **状态**：⬜ 待开始

### FE-M1-VERIFY: 里程碑 M1 验证 ✅
- **描述**：grep 验证前端无 mock/sleep 残留；E2E 验证编排闭环可运行
- **依赖**：FE-FILE-01~02, FE-ORCH-01~03
- **状态**：⬜ 待开始

---

## Phase 3: 前端透明化 + 多视图 + 行内 Diff（里程碑 M2）

> **目标**：第二个可演示里程碑——透明化双层 + 多视图完整 + 行内 Diff。

### FE-CTX-01: ContextInspector 恢复并接真实
- **描述**：恢复 adv 删减的 ContextInspector，接 `chapter/{n}/context` API
- **文件**：
  - `frontend/src/components/workbench/ContextInspector.vue` — 升级
  - `frontend/src/composables/useContextInspector.ts` — **新建**
- **能力**：锁定/权重/移除/注入/编辑/快照
- **依赖**：BE-CTX-01, BE-CTX-02
- **状态**：⬜ 待开始

### FE-CTX-02: 章节级透明化
- **描述**：Editor 打开章节时，Inspector 自动加载四层上下文 + 完整 Prompt 预览
- **文件**：`frontend/src/components/workbench/ContextInspector.vue`
- **依赖**：FE-CTX-01
- **状态**：⬜ 待开始
- **验证**：打开章节 → Inspector 显示角色/伏笔/规则/维度/Prompt

### FE-VIEW-01: 关系图迁移到 workbench
- **描述**：将 `views/GraphView.vue` 完整实现迁移到 `components/workbench/views/GraphView.vue`，替换占位符
- **文件**：`frontend/src/components/workbench/views/GraphView.vue`
- **依赖**：无
- **状态**：⬜ 待开始
- **验证**：grep 确认无 "P2 阶段" 占位文本

### FE-VIEW-02: 数据表视图接真实 ✅
- **描述**：TableView 去掉 mock 5 角色，接真实 characters API
- **文件**：`frontend/src/components/workbench/views/TableView.vue`
- **依赖**：无（characters API 已存在）
- **状态**：⬜ 待开始

### FE-EDIT-01: EditorView 升级
- **描述**：textarea 升级为支持 Diff 内联 + @agent 召唤 + 流式插入
- **文件**：`frontend/src/components/workbench/views/EditorView.vue`
- **能力**：
  - Diff 内联展示（绿色新增/红色删除/黄色修改）
  - @agent /skill 召唤（已有，保留）
  - 流式输出实时插入（接 SSE）
  - 段落作者标记
- **依赖**：BE-CTX-01（上下文）
- **状态**：⬜ 待开始

### FE-EDIT-02: DiffSuggestion 内联集成
- **描述**：DiffSuggestion 从卡片模式改为编辑器内联模式
- **文件**：
  - `frontend/src/components/workbench/DiffSuggestion.vue`
  - `frontend/src/components/workbench/views/EditorView.vue`
- **依赖**：FE-EDIT-01
- **状态**：⬜ 待开始

### FE-AGENT-01: AgentBuilder 测试运行接真实 ✅
- **描述**：测试运行按钮从 alert mock 改为调用 `agents/{id}/test` API
- **文件**：`frontend/src/components/workbench/AgentBuilder.vue`
- **依赖**：BE-INFRA-07（可延后到 Phase 4）
- **状态**：⬜ 待开始

### FE-M2-VERIFY: 里程碑 M2 验证
- **描述**：grep 验证无占位；E2E 验证透明化 + 多视图 + Diff
- **依赖**：FE-CTX-01~02, FE-VIEW-01~02, FE-EDIT-01~02
- **状态**：⬜ 待开始

---

## Phase 4: 后端基础设施（P1）

> **目标**：为前端基础设施提供真实 API。

### BE-INFRA-01: skills CRUD API (v2) ✅
- **描述**：`CRUD /api/v1/settings/skills`，支持升级版 Skill 定义
- **文件**：
  - `backend/interfaces/api/v1/skills.py` — **新建**
  - 建 `skills` 表（见 spec §6）
- **状态**：✅ 完成

### BE-INFRA-02: skills preview API ✅
- **描述**：`POST /api/v1/settings/skills/{id}/preview`，预览渲染后 Prompt
- **文件**：`backend/interfaces/api/v1/skills.py`
- **依赖**：BE-INFRA-01
- **状态**：✅ 完成

### BE-INFRA-03: subculture-library CRUD API ✅
- **描述**：`CRUD /api/v1/subculture-library`，亚文化库管理（区别于包管理）
- **文件**：
  - `backend/interfaces/api/v1/subculture.py` — 新增库路由
  - 建 `subculture_library` 表
- **状态**：✅ 完成

### BE-INFRA-04: subculture-library extract API ✅
- **描述**：`POST /api/v1/subculture-library/extract`，从包提取
- **文件**：`backend/interfaces/api/v1/subculture.py`
- **依赖**：BE-INFRA-03
- **状态**：✅ 完成

### BE-INFRA-05: index/status API ✅
- **描述**：`GET /api/v1/settings/index/status`，返回真实覆盖率（基于 ChromaDB）
- **文件**：`backend/interfaces/api/v1/settings.py`
- **状态**：✅ 完成

### BE-INFRA-06: suggestions API ✅
- **描述**：`GET /api/v1/writing/{novelId}/suggestions`，AI 主动建议
- **文件**：`backend/interfaces/api/v1/writing.py`
- **状态**：✅ 完成

### BE-INFRA-07: agents test API ✅
- **描述**：`POST /api/v1/settings/agents/{id}/test` 接真实 LLM
- **文件**：`backend/interfaces/api/v1/agents.py`
- **状态**：✅ 完成

---

## Phase 5: 前端基础设施接真实 + 深化（里程碑 M3）

> **目标**：全部接真实，无任何 mock。

### FE-INFRA-01: SkillManager 接真实 ✅
- **描述**：去 mock，接 skills API
- **文件**：`frontend/src/views/settings/SkillManager.vue`
- **依赖**：BE-INFRA-01, BE-INFRA-02
- **状态**：✅ 完成

### FE-INFRA-02: 亚文化库页面 ✅
- **描述**：新建亚文化库管理页面
- **文件**：`frontend/src/views/settings/SubcultureLibrary.vue` — **新建**
- **依赖**：BE-INFRA-03, BE-INFRA-04
- **状态**：✅ 完成

### FE-INFRA-03: IndexPanel 接真实 ✅
- **描述**：去 mock，接 index/status API，嵌入 ModeTabs
- **文件**：`frontend/src/components/workbench/IndexPanel.vue`
- **依赖**：BE-INFRA-05
- **状态**：✅ 完成

### FE-INFRA-04: AI 主动建议接真实 ✅
- **描述**：StatusBar 建议条接 suggestions API
- **文件**：`frontend/src/layouts/WorkbenchLayoutUnified.vue`
- **依赖**：BE-INFRA-06
- **状态**：✅ 完成

### FE-INFRA-05: RuleManager 嵌入 workbench ✅
- **描述**：从独立路由改为 workbench 内面板
- **文件**：`frontend/src/views/settings/RuleManager.vue` → 迁移
- **状态**：✅ 完成

### FE-DEEP-01: PipelineView 接真实 SSE ✅
- **描述**：去 mock 流式事件，接真实 LangGraph SSE
- **文件**：`frontend/src/components/workbench/views/PipelineView.vue`
- **依赖**：无（后端 SSE 已实现）
- **状态**：✅ 完成

### FE-DEEP-02: 终端 xterm.js 集成 ✅
- **描述**：BottomPanel 终端从 mock 改为 xterm.js
- **文件**：`frontend/src/components/workbench/TerminalPanel.vue`
- **状态**：✅ 完成

### FE-DEEP-03: 页面清理 — 过时页面标记 ✅
- **描述**：在 M3 里程碑完成后，对独立路由页面进行标记和清理
- **文件**：逐页面操作
- **步骤**：
  1. 在页面组件顶部添加 `<!-- deprecated: v0.4 统一工作台完成后移除 -->` 注释
  2. 标记范围：独立全屏页面（GraphView/CastView/ChapterWrite 等已迁移到工作台的）、旧版工作台路由（`/workbench-trae`）、独立设置页面（`/settings/rules`、`/settings/skills`）
  3. **已确认保留**：`/subculture-library`（亚文化库）、`/packages/:id/docs/:docId`（文档查看器）
- **依赖**：所有 FE-INFRA + FE-DEEP 任务完成
- **状态**：⬜ 待开始

### FE-M3-VERIFY: 里程碑 M3 最终验证
- **描述**：
  - grep 全前端确认无 `mock`/`sleep`/`TODO`/`占位`/`敬请期待` 残留
  - E2E 全流程通过
  - 所有 ModeTab 有实际面板
  - 所有按钮有真实功能
- **依赖**：所有 FE-INFRA + FE-DEEP
- **状态**：⬜ 待开始

---

## 任务统计

| Phase | 任务数 | 后端 | 前端 | 阻塞关系 |
|-------|--------|------|------|---------|
| Phase 0 编排闭环 | 5 | 5 | 0 | 阻塞 Phase 2 前端编排 |
| Phase 1 透明化+文件树 | 6 | 6 | 0 | 阻塞 Phase 2/3 前端 |
| Phase 2 布局+编排接真实 | 8 | 0 | 8 | 里程碑 M1 |
| Phase 3 透明化+多视图 | 8 | 0 | 8 | 里程碑 M2 |
| Phase 4 基础设施后端 | 7 | 7 | 0 | 阻塞 Phase 5 |
| Phase 5 基础设施前端 | 9 | 0 | 9 | 里程碑 M3 |
| **合计** | **47** | **19** | **28** | — |

---

## 执行建议

1. **Phase 0 + Phase 1 可并行**：后端编排闭环和透明化/文件树无依赖，可同时推进
2. **Phase 2 等 Phase 0/1 完成**：前端去 mock 依赖后端 API
3. **Phase 3 等 Phase 2 完成**：透明化和多视图依赖布局骨架
4. **Phase 4 可与 Phase 3 并行**：基础设施后端不依赖前端
5. **每个 Phase 完成后 grep 验证**：`grep -r "mock\|sleep\|TODO\|占位\|敬请期待" frontend/src/` 确认无残留

---

## 变更记录

| 日期 | 变更 | 作者 |
|------|------|------|
| 2026-06-25 | 初始计划：6 Phase / 42 任务 / 3 里程碑 | AI Planner |
| 2026-06-25 | 审核Agent编排 + 页面清理 + 布局修正 + Skills入口 + 面板折叠：6 Phase / 47 任务 | AI Planner |
