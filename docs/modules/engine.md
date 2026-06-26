# 模块: 写作引擎 (engine)

> 域: engine | DDD 层: 核心域
> 关联: specs/writing-pipeline/spec.md | specs/tool-ecosystem/spec.md

---

## 职责

通过 LangGraph 多 Agent 管线驱动"总纲→分卷→章节"的全流程 AI 辅助写作，管理角色、伏笔、上下文组装和审查。

## 子模块

| 子模块 | 路径 | 状态 |
|--------|------|------|
| Supervisor | `engine/graph/supervisor.py` | ✅ |
| PlotDesignGraph | `engine/graph/plot_design_graph.py` | ✅ v0.3 |
| PlotDesign Nodes | `engine/graph/plot_design_nodes.py` | ✅ v0.3 |
| ChapterWritingGraph | `engine/graph/chapter_writing_graph.py` | ✅ v0.3 |
| ChapterWriting Nodes | `engine/graph/chapter_writing_nodes.py` | ✅ v0.3 |
| States | `engine/graph/states.py` | ✅ v0.3 |
| Subculture Importer | `engine/graph/subculture_importer.py` | ✅ v0.3 |
| Checkpoint | `engine/graph/checkpoint.py` | ✅ |
| Context Builder | `engine/context/` | ✅ v0.3 |
| CPMS | `infrastructure/ai/cpms/manager.py` | ✅ |
| LLM Providers | `infrastructure/ai/providers/` | ✅ |
| Task Chat | `engine/task_chat.py` | ✅ v0.4 |
| Orchestrator | `engine/orchestrator.py` | ✅ v0.4 |
| Task Planner | `engine/task_planner.py` | ✅ v0.4 |
| Task Executor | `engine/task_executor.py` | ✅ v0.4 |

## 数据表

| 表 | DDL | 状态 |
|----|-----|------|
| novels | `infrastructure/persistence/schema/writing.sql` | ✅ |
| chapters | 同上 | ✅ |
| beat_sheets | 同上 | ✅ |
| storylines | 同上 | ✅ |
| foreshadows | 同上 | ✅ |
| bibles | 同上 | ✅ |
| prompt_nodes | 同上 | ✅ |
| llm_configs | 同上 | ✅ |
| novel_snapshots | 同上 | ✅ |
| outlines | 同上 | ⚠️ v0.6 |
| volume_skeletons | 同上 | ⚠️ v0.6 |
| chapter_cast | 同上 | ⚠️ v0.6 |
| character_arcs | 同上 | ⚠️ v0.6 |
| character_trails | 同上 | ⚠️ v0.6 |
| chat_logs | 同上 | ⚠️ v0.6 |
| agents | 同上 | ✅ v0.4 |
| skills | 同上 | ✅ v0.4 |
| rules | 同上 | ✅ v0.4 |
| agent_skills | 同上 | ✅ v0.4 |
| agent_rules | 同上 | ✅ v0.4 |
| agent_tools | 同上 | ✅ v0.4 |
| task_templates | 同上 | ✅ v0.4 |
| task_history | 同上 | ✅ v0.4 |

## 前端视图

| 视图 | 路径 | 状态 |
|------|------|------|
| WritingWorkspaceView | `views/writing/WritingWorkspaceView.vue` | ⚠️ v0.6 |
| NovelManage | `views/writing/NovelManage.vue` | ⚠️ v0.6 加映射预览 |
| DesignOverview | `views/writing/DesignOverview.vue` | ⚠️ v0.6 |
| PlotDesign | `views/writing/PlotDesign.vue` | ⚠️ v0.6 |
| VolumeDesignView | `views/writing/VolumeDesignView.vue` | ⚠️ v0.6 |
| CastAssignView | `views/writing/CastAssignView.vue` | ⚠️ v0.6 |
| CastView | `views/writing/CastView.vue` | ⚠️ v0.6 |
| ForeshadowView | `views/writing/ForeshadowView.vue` | ⚠️ v0.6 |
| CharacterTrailView | `views/writing/CharacterTrailView.vue` | ❌ v0.6 待开发 |
| ChapterPlanView | `views/writing/ChapterPlanView.vue` | ⚠️ v0.6 |
| ChapterWrite | `views/writing/ChapterWrite.vue` | ✅ |
| ChapterRead | `views/writing/ChapterRead.vue` | ✅ |
| GlobalAuditView | `views/writing/GlobalAuditView.vue` | ✅ |
| PipelineStatus | `views/writing/PipelineStatus.vue` | ✅ |
| WorldBuilderView | `views/world-builder/WorldBuilderView.vue` | ⚠️ v0.6 |

## 管线流程

```
Orchestrator (v0.4 统一入口):
  instruction → auto/chapter/task 路由
    ├─ chapter: chapter_writing_graph（10 Agent + 审查循环）
    └─ task: task_planner → task_executor（DAG 任务编排）

PlotDesignGraph (7 Agent SSE):
  START → 大纲规划师 → 故事线设计师 → 伏笔设计师
  → 并行[角色关系分析师 + 世界观校验师] → merge
  → 节拍分配器 → 人工审阅(interrupt) → END

ChapterWritingGraph (10 Agent + 审查循环):
  START → DOC SYNC GATE → 上下文构建器(T0-T3)
  → 并行[文风分析师 + 节拍规划师 + 伏笔推进器] → merge
  → 正文生成器(SSE) → 六维审查 → {pass→END | fail→修正→回审查}
```

### 动态 Prompt 系统 (v0.4)

- `task_chat._load_agent_rules()` → 从 `rules`/`agent_rules` 表加载规则注入 system prompt
- `task_chat._build_system_prompt()` → 按 scope 组装 system prompt
- `chapter_writing_nodes._load_skill_prompt()` → 从 `skills` 表加载 prompt_template 替代硬编码
- 4 个写作节点（文风分析师/节拍规划师/伏笔推进器/正文生成器）已在调用

## 工作台双模式数据层 (v0.7) <!-- new -->

> 关联: [docs/modules/workbench-layout.md](./workbench-layout.md) | Spec 04-23 L2-105 / L3-151

04-23 工作台双模式统一（便利模式 / 专家模式）共享同一套前端 store 与后端 API，差异纯在 UI 层。本节登记被两个模式共同消费的数据层契约。

### 模式状态（composable）

| 名称 | 路径 | 用途 |
|------|------|------|
| `useWorkbenchMode` | `frontend/src/composables/useWorkbenchMode.ts` | 工作台模式状态入口 |

`useWorkbenchMode` composable 暴露：

| 成员 | 类型 | 行为 |
|------|------|------|
| `currentMode` | `Ref<'convenience' \| 'expert'>` | 当前模式，初始化读取 `localStorage.shuxia-workbench-mode` |
| `toggleMode()` | `() => void` | 切换值 → 写 localStorage → 触发路由跳转 |
| `setMode(mode)` | `(mode) => void` | 直接设置值 → 写 localStorage → 触发路由跳转 |
| `migrateLegacy()` | `() => void`（内部调用） | 旧 key `shuxia-workbench-layout` → 新 key `shuxia-workbench-mode` 映射迁移并删除旧值 |

**默认值与迁移**：
- key 不存在或值非法 → 默认 `'convenience'`
- 旧 key 映射：`trae`/`unified` → `expert`；`simple`/`default` → `convenience`

### 共享 Store 矩阵

| Store | 路径 | 责任 | 双模式接入状态 |
|-------|------|------|----------------|
| `tabStore` | `frontend/src/stores/tabStore.ts` | 编辑器 Tab / 活跃 Tab / Tab 增删改 | ✅ 便利模式 + 专家模式 |
| `taskPanelStore` | `frontend/src/stores/taskPanelStore.ts` | 任务列表 / 创建 / 删除 / 状态 | ✅ 便利模式 + 专家模式 |
| `useModelRouter` | `frontend/src/composables/useModelRouter.ts` | 模型切换路由（context → store → API） | ✅ 便利模式 + 专家模式 |

### 数据层接入契约

```
便利模式 / 专家模式（共享）
   │
   ├─ editor content    → tabStore.tabs[activeTabId] + GET /api/writing/{id}/chapters/{num}
   ├─ agent chat        → taskPanelStore.messages + POST /api/writing/{id}/execute (SSE)
   ├─ inline edit       → tabStore.patch + POST /api/writing/{id}/inline-edit (SSE)
   ├─ 伏笔警告          → /api/foreshadowing/{novel_id}/warnings
   ├─ 重复词警告        → GET /api/writing/{id}/audit/{type}
   ├─ 字数统计          → tabStore 派生 (current editor content length)
   ├─ 保存状态          → tabStore.lastSavedAt / isDirty
   └─ model selection   → useModelRouter() → shared context
```

**铁律**：
- 便利模式 SHALL NOT 硬编码编辑器初始内容、Chat 消息、伏笔警告
- 便利模式 SHALL NOT 自行调后端 API 而绕过 taskPanelStore（一致性）
- 模式切换 SHALL 保持 novelId、模型选择、Tab 状态不丢失
- 详见 Spec 04-23 L2-105 / L3-151

### 底栏数据源（便利模式）

便利模式底栏只读以下四类信息源，**不**包含专家模式的 DAG Builder、ModeTab、管线面板、终端面板入口：

| 信息 | 数据源 | 刷新策略 |
|------|--------|----------|
| 字数统计 | `tabStore` 派生（当前编辑器内容长度） | 编辑器 onChange 实时 |
| 伏笔警告 | `GET /api/foreshadowing/{novel_id}/warnings` | 章节保存后刷新 |
| 重复词警告 | `GET /api/writing/{id}/audit/{type}` | 章节保存后刷新 |
| 保存状态 | `tabStore.lastSavedAt` / `isDirty` | onChange + 自动保存回调 |

## 关联

- 依赖 `subculture` 域提供 WorldImporter
- 依赖 `infrastructure/ai/cpms` 管理提示词
- 依赖 `infrastructure/ai/providers` 管理 LLM
- 引擎工具生态检查此域的产出

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-26 | v0.7 | 04-23 工作台双模式：新增"工作台双模式数据层"章节（useWorkbenchMode composable / tabStore / taskPanelStore / useModelRouter / 数据层接入契约 / 底栏数据源） |
| 2026-06-25 | v0.5 | 04-22 工作台整合：新增 Orchestrator/TaskChat/TaskPlanner/TaskExecutor 子模块；动态 Prompt 系统（rules/skills 表注入）；新增 agents/skills/rules/agent_skills/agent_rules 等数据表 |
| 2026-06-23 | v0.3 | 初始创建 |
