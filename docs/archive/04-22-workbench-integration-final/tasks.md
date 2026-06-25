# Tasks — 工作台最终整合收尾

> **关联 Spec**: [spec.md](./spec.md) v0.1.0
> **创建**: 2026-06-25
> **状态**: 差距收尾，7 任务 / 2 个里程碑
> **前置**: 后端 API 全部已实现，Unified 布局已就位

---

## 执行顺序

```
P0: Editor Diff 内联 (3 tasks)
    ↓
P1: 页面清理 + AgentBuilder 验证 (4 tasks)
    ↓
P2: ModeTabs 验证 (1 task)
    ↓
P1: 后端主循环断点修复 (3 tasks)
    ↓
文档同步 (1 task) — 实现完成后执行
```

**里程碑定义**：
- M1（P0 完成）：编辑器正文内联 Diff 可演示
- M2（P1+P2 完成）：全部前端收尾完成，0 mock 残留
- M3（Phase 3 完成）：一条指令驱动全流程端到端

---

## Phase 0: 编辑器行内 Diff（P0，里程碑 M1）

### EDIT-01: EditorView 集成 Diff 内联渲染

- **描述**：当前 EditorView 使用 textarea，Diff 结果以卡片形式展示。改为在编辑器正文中内联展示 Diff。
- **设计思路**（按优先级）：
  - **方案 A（推荐）**：保留 textarea，在下方面板用 diff 对比视图展示（类似 GitHub PR diff 视图）。改动最小，风险最低。
  - **方案 B**：textarea → contenteditable div，段落级渲染 Diff 颜色。工作量大，后续再用。
- **文件**：
  - `frontend/src/components/workbench/views/EditorView.vue` — 新增 Diff 展示区
  - `frontend/src/components/workbench/DiffSuggestion.vue` — 适配内联模式
- **能力**：
  - 编辑区域下方新增「AI 建议」diff 面板
  - 新增行绿色 / 删除行红色+删除线 / 修改行黄色
  - 逐条接受/拒绝按钮
  - 流式输出实时追加到 diff 面板
- **依赖**：无
- **状态**：⬜ 待开始

### EDIT-02: useInlineAI 去 ponytail mock

- **描述**：`useInlineAI.ts:81` 的 `// ponytail: mock LLM 延迟 + 模拟 diff 输出` 替换为真实 inline-edit API 调用
- **文件**：`frontend/src/composables/useInlineAI.ts`
- **后端**：`POST /api/v1/writing/{novelId}/chapter/{n}/inline-edit` — 已实现
- **依赖**：无（inline-edit API 已存在）
- **状态**：⬜ 待开始
- **验证**：选中文本 → @agent → 返回真实 diff（非模拟）

### EDIT-03: Diff 接受/拒绝应用到正文

- **描述**：接受 diff → 修改编辑器正文内容；拒绝 → 移除 diff 展示
- **文件**：`frontend/src/components/workbench/views/EditorView.vue`
- **依赖**：EDIT-01
- **状态**：⬜ 待开始

---

## Phase 1: 页面清理 + AgentBuilder 验证（P1，里程碑 M2）

### CLEAN-01: StatusBar 去代码 IDE 语义

- **描述**：StatusBar 当前显示 Git 分支/错误警告计数/UTF-8/Markdown，全部是代码 IDE 残留。替换为写作工具语义。
- **文件**：`frontend/src/components/layout/StatusBar.vue`
- **改动**：
  - `⎇ main` → `📖 第N章`（取当前打开的章节号）
  - `✕0 ⚠0` → `💡N条建议`（取 suggestions 计数）+ `🔍审查通过/N个问题`（取审核状态）
  - `UTF-8` → 移除
  - `Markdown` → 当前视图名称（编辑器/关系图/数据表/管线）
  - 保留：`字数`（已有，不变）
- **依赖**：无
- **状态**：⬜ 待开始
- **验证**：StatusBar 不再显示 Git/编码/语言，显示章节+建议+审查+字数+视图

### CLEAN-02: 标记 deprecated 页面

- **描述**：在过时独立页面顶部添加 deprecated 注释
- **文件**：
  - `frontend/src/layouts/WorkbenchLayoutTrae.vue` — `<!-- deprecated: v0.4 统一工作台完成后移除 -->`
  - `frontend/src/views/settings/RuleManager.vue` — 同上（已嵌入 Unified）
  - `frontend/src/views/settings/SkillManager.vue` — 同上（已嵌入 Unified 右侧面板）
- **保留不上标记**：
  - `frontend/src/views/settings/SubcultureLibrary.vue` — 保留
  - `frontend/src/views/DocViewerView.vue` — 保留
- **依赖**：无
- **状态**：⬜ 待开始
- **验证**：`grep -r "deprecated: v0.4" frontend/src/` 返回预期文件列表

### CLEAN-03: 旧路由清理

- **描述**：`/workbench-trae` 路由重定向到 `/workbench-unified`；删除无用的 redirect 路由
- **文件**：`frontend/src/router/index.ts`
- **依赖**：CLEAN-02
- **状态**：⬜ 待开始

### AGENT-01: AgentBuilder 测试运行确认

- **描述**：确认 AgentBuilder.vue 测试运行按钮接 `POST /agents/{id}/test` API（非 alert mock）
- **文件**：`frontend/src/components/workbench/AgentBuilder.vue`
- **后端**：`POST /settings/agents/{id}/test` — 已实现
- **依赖**：无
- **状态**：⬜ 待开始
- **验证**：点击测试运行 → 显示真实 LLM 响应（非 alert）

---

## Phase 2: ModeTabs 全功能验证（P2，里程碑 M2）

### MODE-01: 7 ModeTab 功能验收

- **描述**：逐个验证 7 个 ModeTab 的面板切换功能
- **验证清单**：
  - [ ] 实时跟随：TaskPanel + AgentChat + Editor + 右侧面板 + BottomPanel 全显示
  - [ ] 智能体：AgentChat 全宽 + TaskPanel，Editor 隐藏
  - [ ] 编辑器：AgentChat + Editor + 右侧面板，TaskPanel 隐藏
  - [ ] 代码：Editor 全宽只读模式，可点击「开启编辑」
  - [ ] 文档：Editor 全宽文档预览
  - [ ] 设置：常规/规则 Tab 切换正常
  - [ ] 终端：BottomPanel 终端全屏
- **依赖**：无
- **状态**：⬜ 待开始

---

## Phase 3: 后端主循环断点修复（P1，里程碑 M3）

> 详见 spec §1.4.4 — 三个关键断点。

### BE-FIX-01: Rule 注入到 task_chat 上下文

- **描述**：`task_chat.run_task_chat()` 当前只加载 agent + skill，未读取 `agent_rules` 关联表。需补充 rule 加载和注入。
- **文件**：`backend/engine/task_chat.py`
- **改动**：
  - 新增 `_load_agent_rules(agent_id, novel_id, db)` — 查询 `agent_rules` JOIN `rules`
  - 在 `_build_system_prompt()` 中追加 rules
  - 规则按 scope 排序注入：global → project → file → inline
- **依赖**：无（rules 表 + agent_rules 表已建）
- **状态**：⬜ 待开始
- **验证**：创建一条 agent 关联的 rule → task_chat 输出 system_prompt 包含该 rule 内容

### BE-FIX-02: LangGraph 节点从 skills 表加载 prompt

- **描述**：`chapter_writing_nodes.py` 11 个节点全部使用硬编码 system prompt，不关联 skills 表。AgentBuilder 创建的 skill 对写作管线无效。
- **文件**：`backend/engine/graph/chapter_writing_nodes.py`
- **改动**：
  - 每个节点新增 `skill_id` 参数（从 agent_skills 关联表获取默认 skill）
  - 存在 skill 时用 `skill.prompt_template` 替换硬编码 prompt
  - 不存在时 fallback 到当前硬编码 prompt（向后兼容）
- **依赖**：无
- **状态**：⬜ 待开始
- **验证**：AgentBuilder 创建 skill → 绑定到 plot-designer agent → 写作管线中该 agent 使用自定义 prompt

### BE-FIX-03: UnifiedOrchestrator 统一入口

- **描述**：新增 orchestrator 将 task 模式和 writing 模式统一为一条指令驱动的全流程入口。
- **文件**（新增）：
  - `backend/engine/orchestrator.py` — 统一调度器
  - `backend/interfaces/api/v1/orchestrator.py` — API 端点
- **能力**：
  - 接受 NL 指令 → 判断意图（task 执行 / chapter 写作 / 混合）
  - task 路径：`task_planner → task_executor → structured入库`
  - chapter 路径：`chapter_writing_graph → 六维审查 → sync_node入库`
  - SSE 流式推送全过程
- **API**: `POST /api/v1/{novel_id}/execute` — `{ "instruction": "...", "mode": "auto" | "chapter" | "task" }`
- **依赖**：BE-FIX-01, BE-FIX-02
- **状态**：⬜ 待开始
- **验证**：`curl POST /execute "写第7章"` → 自动走 chapter 路径，入库 chapter_drafts + beat_sheets + chapter_reviews

---

## Phase 4: 文档同步（P1，里程碑 M3）

> 按 fullstack 规则：SPEC MERGED AFTER IMPL — 实施完成后将 spec 关键内容合并到模块文档。

### DOC-01: 模块文档同步更新

- **描述**：[engine.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/engine.md)、[interfaces.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/interfaces.md)、[infrastructure.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/infrastructure.md) 三个模块文档落后于代码（v0.4 新增模块未列入）。
- **文件**：
  - `docs/modules/engine.md` — 补充 `task_planner`/`task_executor`/`task_chat`/`agent_router`/`orchestrator` 子模块；更新管线流程节点数；移除旧 writing 视图列表
  - `docs/modules/interfaces.md` — 补充 v0.4 新增路由文件 + API 端点
  - `docs/modules/infrastructure.md` — 补充 agents/skills/rules 等新表
- **依赖**：BE-FIX-01, BE-FIX-02, BE-FIX-03
- **状态**：⬜ 待开始

---

## 任务统计

| Phase | 任务数 | 类型 | 里程碑 |
|-------|--------|------|--------|
| Phase 0 编辑器 Diff | 3 | 前端 | M1 |
| Phase 1 页面清理+Agent | 4 | 前端 | M2 |
| Phase 2 ModeTabs | 1 | 前端 | M2 |
| Phase 3 后端断点修复 | 3 | 后端 | M3 |
| Phase 4 文档同步 | 1 | 文档 | M3 |
| **合计** | **12** | — | —

---

## 变更记录

| 日期 | 变更 | 作者 |
|------|------|------|
| 2026-06-25 | 初始：收尾任务 7 项，基于逐文件验证 | AI Planner |
| 2026-06-25 | 新增 Phase 3 后端断点修复（3 任务）+ StatusBar 去 IDE（CLEAN-01），合计 12 项 | AI Planner |
| 2026-06-25 | ponytail审查：删除 3 个 VERIFY 仪式任务、删除"已不需要"清单、新增 DOC-01 文档同步 | AI Planner |
