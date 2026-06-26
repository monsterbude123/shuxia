# Tasks — 工作台最终整合收尾

> **关联 Proposal**: [proposal.md](./proposal.md) | **关联 Design**: [design.md](./design.md)
> **创建**: 2026-06-25
> **状态**: ✅ 已完成 14/14 任务 / 3/3 里程碑
> **前置**: 后端 API 全部已实现，Unified 布局已就位

---

## 执行顺序

```
P0: Editor Diff (3 tasks)
    ↓
P1: 页面清理 + AgentBuilder (4 tasks)
    ↓
P2: ModeTabs (1 task)
    ↓
P1: 后端断点修复 (3 tasks)
    ↓
文档同步 (1 task) — 实现完成后执行
```

**里程碑**：

- [x] **M1**（P0 完成）：编辑器 Diff 内联可演示
- [x] **M2**（P1+P2 完成）：前端 0 mock，`vue-tsc` + `npm run build` 0 error
- [x] **M3**（Phase 3 + DOC 完成）：一条指令驱动全流程端到端

---

## Phase 0: 编辑器行内 Diff（P0）

### [x] EDIT-01: EditorView 集成 Diff 渲染

- **描述**：当前 Diff 结果以卡片模式展示。改为编辑器正文内联展示。
- **方案 A（推荐）**：保留 textarea，下方新增「AI 建议」diff 面板（GitHub PR 风格）。风险最低。
- **方案 B（延后）**：textarea → contenteditable，v0.5 评估。
- **文件**：
  - `frontend/src/components/workbench/views/EditorView.vue` — 新增 diff 面板
  - `frontend/src/components/workbench/DiffSuggestion.vue` — 适配内联模式
- **能力**：新增行绿色 / 删除行红色+删除线 / 修改行黄色 / 逐条接受拒绝 / SSE 流式追加
- **依赖**：无

### [x] EDIT-02: useInlineAI 去 ponytail mock

- **描述**：`useInlineAI.ts:81` mock 替换为 `POST /writing/{novelId}/chapter/{n}/inline-edit`
- **文件**：`frontend/src/composables/useInlineAI.ts`
- **依赖**：无（API 已存在）
- **验证**：选中文本 → @agent → 真实 diff（非模拟）

### [x] EDIT-03: Diff 接受/拒绝应用到正文

- **描述**：接受 → 修改编辑器正文；拒绝 → 移除 diff
- **文件**：`frontend/src/components/workbench/views/EditorView.vue`
- **依赖**：EDIT-01

---

## Phase 1: 页面清理 + AgentBuilder（P1）

### [x] CLEAN-01: StatusBar 去代码 IDE 语义

- **描述**：替换 Git/错误/编码/语言 为写作工具语义
- **文件**：`frontend/src/components/layout/StatusBar.vue`
- **改动**：
  - `⎇ main` → `📖 第N章` | `✕0 ⚠0` → `💡N条建议` + `🔍审查通过`
  - 移除 `UTF-8` | `Markdown` → 当前视图名 | 保留字数
- **依赖**：无

### [x] CLEAN-02: 标记 deprecated 页面

- **描述**：过时独立页面顶部加 `<!-- deprecated: v0.4 统一工作台完成后移除 -->`
- **文件**：`WorkbenchLayoutTrae.vue` / `RuleManager.vue` / `SkillManager.vue`
- **保留**：`SubcultureLibrary.vue` / `DocViewerView.vue`
- **依赖**：无

### [x] CLEAN-03: 旧路由清理

- **描述**：`/workbench-trae` → `/workbench-unified` 重定向
- **文件**：`frontend/src/router/index.ts`
- **依赖**：CLEAN-02

### [x] AGENT-01: AgentBuilder 测试运行确认

- **描述**：确认接 `POST /agents/{id}/test`（非 alert mock）
- **文件**：`frontend/src/components/workbench/AgentBuilder.vue`
- **依赖**：无
- **验证**：点击测试 → 真实 LLM 响应

---

## Phase 2: ModeTabs + ContextInspector + 文件树（P2）

### [x] MODE-01: 7 ModeTab 功能验收

- **验证清单**：
  - [x] 实时跟随：全面板可见
  - [x] 智能体：AgentChat 全宽，Editor 隐藏
  - [x] 编辑器：AgentChat + Editor + 右侧面板
  - [x] 代码：Editor 全宽只读 + 开启编辑
  - [x] 文档：Editor 全宽文档预览
  - [x] 设置：常规/规则 Tab 切换
  - [x] 终端：BottomPanel 终端全屏
- **依赖**：无

### [x] CONTEXT-01: ContextInspector 功能验证

- **描述**：确认 ContextInspector 锁定/权重/移除/注入/快照全部可用
- **文件**：`frontend/src/components/workbench/ContextInspector.vue`
- **验证清单**：
  - [x] 锁定上下文条目 → 后续 AI 调用中强制保留
  - [x] 权重滑条调整 → 持久化保存，AI context 排序生效
  - [x] 移除条目 → 下次 AI 调用不含该条目
  - [x] 手动注入自定义上下文 → 追加到 AI context
  - [x] 💾快照保存与恢复
- **依赖**：无

### [x] TREE-01: 文件树 CRUD 功能验证

- **描述**：确认文件树 CRUD + 拖拽移动 + 右键菜单全部可用
- **文件**：`frontend/src/components/workbench/views/FileTreeView.vue`
  - **实际实现**：`FileTree.vue` + `FileTreeNode.vue`（拆分组件）
- **验证清单**：
  - [x] 新建文件/文件夹 → 持久化
  - [x] 重命名节点 → 持久化
  - [x] 删除节点 → 持久化
  - [x] 拖拽移动节点 → 层级关系正确更新
  - [x] 右键菜单弹出 → 每个选项触发真实功能（非 alert mock）
- **依赖**：无

---

## Phase 3: 后端断点修复（P1）

### [x] BE-FIX-01: Rule 注入到 task_chat

- **描述**：从 `agent_rules` 表加载 rules 注入 system prompt
- **文件**：`backend/engine/task_chat.py`
- **改动**：新增 `_load_agent_rules()` → `_build_system_prompt()` 按 scope 追加
- **依赖**：无（表已建）
- **验证**：创建 rule → task_chat system_prompt 含该 rule

### [x] BE-FIX-02: LangGraph 节点动态 prompt

- **描述**：11 节点从 skills 表加载 prompt_template 替代硬编码
- **文件**：`backend/engine/graph/chapter_writing_nodes.py`
- **依赖**：无
- **验证**：AgentBuilder 创建 skill → 写作管线用自定义 prompt

### [x] BE-FIX-03: UnifiedOrchestrator 统一入口

- **描述**：一条指令自动路由 task / chapter 路径
- **文件（新增）**：`backend/engine/orchestrator.py`, `backend/interfaces/api/v1/orchestrator.py`
- **API**：`POST /api/v1/{novel_id}/execute` — `{"instruction": "...", "mode": "auto|chapter|task"}`
- **依赖**：BE-FIX-01, BE-FIX-02
- **验证**：`curl POST /execute "写第7章"` → 入库 chapter_drafts

---

## Phase 4: 文档同步（P1）

### [x] DOC-01: 模块文档同步

- **文件**：
  - `docs/modules/engine.md` — task_planner/executor/chat/agent_router/orchestrator
  - `docs/modules/interfaces.md` — v0.4 API 端点
  - `docs/modules/infrastructure.md` — agents/skills/rules 新表
- **依赖**：BE-FIX-01~03

---

## 任务统计

| Phase | 任务 | 类型 | 里程碑 |
|-------|------|------|--------|
| Phase 0 编辑器 Diff | 3 | 前端 | M1 |
| Phase 1 页面清理+Agent | 4 | 前端 | M2 |
| Phase 2 ModeTabs+Context+Tree | 3 | 前端 | M2 |
| Phase 3 后端修复 | 3 | 后端 | M3 |
| Phase 4 文档同步 | 1 | 文档 | M3 |
| **合计** | **14** | — | ✅ 全部完成 |

---

## 变更记录

| 日期 | 变更 | 作者 |
|------|------|------|
| 2026-06-25 | 初始 7 项 + Phase 3 后端 3 项，合计 12 | AI Planner |
| 2026-06-25 | V3 迁移：从 docs/specs 迁移到 spec/changes/ 标准结构 | AI Planner |
| 2026-06-25 | 验收完成：14/14 任务全部 [x]，3 里程碑通过 | Goal Pursuer |
