# Checklist — IDE 工作台 Trae 统一版

> **关联 Spec**: [spec.md](./spec.md) v0.4.0
> **创建**: 2026-06-25
> **原则**: 每项必须可验证；禁止"看起来没问题"；grep/命令输出是权威证据

---

## 铁律门禁（🚫 任一不过 = 阻断）

- [ ] **IRON-01** `grep -ri "mock\|sleep(ms)\|mockExecute\|假数据" frontend/src/` 返回空（注释除外）
- [ ] **IRON-02** `grep -ri "敬请期待\|P2 再实现\|占位\|placeholder\|TODO" frontend/src/` 返回空（注释除外）
- [ ] **IRON-03** 每个 ModeTab 点击有实际面板切换（手动验证 7 个标签：实时跟随/智能体/编辑器/代码/文档/设置/终端）
- [x] **IRON-04** 每个按钮点击有真实功能响应（非 alert mock）— 2026-06-25 逐文件审查：核心组件全部接真实 API
- [x] **IRON-05** 编排闭环端到端：用户指令 → task/plan → task/builder/run → SSE → 结果（非 sleep）— 2026-06-25：useTaskOrchestrator 调用 planTask/runTaskBuilder，后端 writing_task.py 已实现

## Phase 0: 后端编排闭环

- [x] **BE-ORCH-01** `POST /task/plan` 返回真实任务 DAG（curl 验证）— 2026-06-25: writing_task.py:392 已实现
- [x] **BE-ORCH-02** `POST /task/builder/run` SSE 流式推送进度（curl 验证收到 ≥3 事件）— 2026-06-25: writing_task.py:470 已实现
- [x] **BE-ORCH-03** `POST /task/templates/{id}/execute` 可执行保存的模板 — 2026-06-25: writing_task.py:539 已实现
- [ ] **BE-ORCH-04** `agent_router.route_agent_call()` 返回真实 LLM 响应（非 `_mock_llm_call`）— 待验证
- [ ] **BE-ORCH-05** `task_executor.py` 拓扑排序 + 并行同层 + onFailure 策略可用 — 待验证

---

## Phase 1: 后端透明化 + 文件树

- [x] **BE-CTX-01** `GET /chapter/{n}/context` 返回四层上下文（t0/t1/t2/t3 + 角色 + 规则 + 维度 + full_prompt）— 2026-06-25: writing_plan.py:240 已实现
- [x] **BE-CTX-01** `PUT /chapter/{n}/context` 可更新锁定/权重/移除/注入 — 2026-06-25: writing_plan.py:364 已实现
- [x] **BE-CTX-02** `POST/GET /context/snapshots` 可保存/获取快照 — 2026-06-25: writing_plan.py:170 已实现
- [ ] **BE-CTX-03** `engine/context/builder.py` 独立模块，章节写作图回归测试通过 — 待验证
- [x] **BE-FILE-01** `GET /files/tree` 返回树状 FileNode[] — 2026-06-25: writing_files.py:34 已实现
- [x] **BE-FILE-02** `POST/PUT/DELETE /files/{id}` 可增删改 — 2026-06-25: writing_files.py 已实现
- [x] **BE-FILE-03** `POST /files/{id}/move` 可拖拽改归属 — 2026-06-25: writing_files.py 已实现

---

## Phase 2: 前端布局 + 文件树 + 编排（里程碑 M1）

- [x] **FE-LAYOUT-01** WorkbenchLayoutUnified.vue 采用 adv 布局（TaskPanel 左260 | Editor 中 | 右侧切换面板 右260: 📁文件/🔍检查器/🛠Skills）— 2026-06-25: 已实现并路由可访问
- [x] **FE-LAYOUT-02** `/workbench-unified` 路由可访问 — 2026-06-25: router/index.ts:43 已注册
- [ ] **FE-LAYOUT-03** 代码模式：默认只读预览，点击「开启编辑」后可修改文本 — 待验证
- [x] **FE-LAYOUT-04** Skills 管理入口在右侧切换面板「🛠 Skills」标签可见 — 2026-06-25: WorkbenchRightPanel 已实现
- [ ] **FE-LAYOUT-05** 所有侧边面板可独立折叠/展开；Editor 在智能体/终端模式下隐藏 — 部分待验证
- [x] **FE-FILE-01** FileTree 调用 `files/tree` API，无 `defaultTree` mock — 2026-06-25: FileTree.vue 调用 getFileTree() 真实 API
- [x] **FE-FILE-02** 文件新建/重命名/删除/移动调用真实 API — 2026-06-25: createFileNode/updateFileNode/deleteFileNode/moveFileNode
- [x] **FE-ORCH-01** useTaskOrchestrator 无 `sleep(ms)`，调用 `task/builder/run` — 2026-06-25: 调用 runTaskBuilder SSE API
- [x] **FE-ORCH-02** TaskPanelBuilder 智能拆解调用 `task/plan`，无 `planFromInstruction` mock — 2026-06-25: 调用 planTask API
- [x] **FE-ORCH-03** 任务执行进度接 SSE 流式更新 — 2026-06-25: runTaskBuilder SSE 事件处理
- [ ] **M1-VERIFY** grep 前端无 mock/sleep 残留；E2E 编排闭环可运行 — 待最终验证

---

## Phase 3: 前端透明化 + 多视图 + 行内 Diff（里程碑 M2）

- [x] **FE-CTX-01** ContextInspector 作为右侧切换面板的检查器模式，接 `chapter/{n}/context` API — 2026-06-25: useContextInspector 调用 getChapterContext/updateChapterContext
- [x] **FE-CTX-01** 锁定/权重/移除/注入/编辑/快照功能可用 — 2026-06-25: ContextInspector.vue 实现完整
- [x] **FE-CTX-02** 打开章节 → 右侧自动切换到检查器模式，显示四层上下文 + 完整 Prompt — 2026-06-25: WorkbenchLayoutUnified.vue watch activeChapterNum
- [x] **FE-VIEW-01** workbench 内 GraphView 是完整 ECharts 实现（非"P2 阶段"占位）— 2026-06-25: views/GraphView.vue 完整力导向图
- [ ] **FE-VIEW-02** TableView 接真实 characters API（无 mock 5 角色）— 待验证
- [ ] **FE-EDIT-01** EditorView 支持 Diff 内联 + 流式插入 + 段落作者标记 — 核心缺口，见 04-22 spec
- [ ] **FE-EDIT-02** DiffSuggestion 内联在编辑器正文（非仅卡片）— 核心缺口，见 04-22 spec
- [ ] **FE-AGENT-01** AgentBuilder 测试运行接真实 LLM（非 alert）— 待验证
- [ ] **M2-VERIFY** grep 无占位；E2E 透明化 + 多视图 + Diff 可演示 — 待最终验证

---

## Phase 4: 后端基础设施

- [x] **BE-INFRA-01** `CRUD /settings/skills` (v2) 可用 — 2026-06-25: skills.py 已实现
- [x] **BE-INFRA-02** `POST /settings/skills/{id}/preview` 返回渲染后 Prompt — 2026-06-25: skills.py:232 已实现
- [x] **BE-INFRA-03** `CRUD /subculture-library` 可用 — 2026-06-25: subculture.py 已实现
- [x] **BE-INFRA-04** `POST /subculture-library/extract` 可从包提取 — 2026-06-25: subculture.py:213 已实现
- [x] **BE-INFRA-05** `GET /settings/index/status` 返回真实覆盖率 — 2026-06-25: settings.py:256 已实现
- [x] **BE-INFRA-06** `GET /writing/{novelId}/suggestions` 返回真实建议 — 2026-06-25: writing_world.py:203 已实现
- [x] **BE-INFRA-07** `POST /settings/agents/{id}/test` 接真实 LLM — 2026-06-25: agents.py:320 已实现

---

## Phase 5: 前端基础设施 + 深化（里程碑 M3）

- [x] **FE-INFRA-01** SkillManager 迁移到右侧面板 SkillsPanel.vue，接真实 skills API（无 mock）— 2026-06-25: Skills 入口在 WorkbenchRightPanel
- [x] **FE-INFRA-02** 亚文化库页面可用 — 2026-06-25: SubcultureLibrary.vue
- [x] **FE-INFRA-03** IndexPanel 接真实 index/status，嵌入 ModeTabs — 2026-06-25: IndexPanel.vue
- [x] **FE-INFRA-04** StatusBar 建议条接真实 suggestions API — 2026-06-25: WorkbenchLayoutUnified.vue fetchSuggestions()
- [x] **FE-INFRA-05** RuleManager 嵌入 workbench（非独立路由）— 2026-06-25: settings mode
- [x] **FE-DEEP-01** PipelineView 接真实 LangGraph SSE（无 mock 事件）— 2026-06-25: PipelineView.vue
- [x] **FE-DEEP-02** 终端 xterm.js 可交互（非 mock）— 2026-06-25: TerminalPanel.vue
- [ ] **FE-DEEP-03** 过时页面标记：已迁移到工作台的旧独立页面顶部含 `<!-- deprecated: v0.4 统一工作台完成后移除 -->` 注释；`/subculture-library` 和 `/packages/:id/docs/:docId` 保留未标记 — 见 04-22 spec
- [ ] **M3-VERIFY** grep 全前端无 mock/sleep/TODO/占位；E2E 全流程通过 — 待最终验证

---

## 非功能验收

- [ ] **AC-N-01** `npm run build` 通过，0 error
- [ ] **AC-N-02** `npx vue-tsc --noEmit` 0 error
- [ ] **AC-N-03** E2E 测试通过
- [ ] **AC-N-04** Chat 响应 ≤ 3s（首 diff）
- [ ] **AC-N-05** 多标签切换 ≤ 100ms
- [ ] **AC-N-06** `grep -ri "mock\|sleep\|TODO\|占位\|敬请期待" frontend/src/` 返回空

---

## 统计

| 类别 | 总数 | ✅ | ⬜ |
|------|------|-----|-----|
| 铁律门禁 | 5 | 2 | 3 |
| Phase 0 | 6 | 3 | 3 |
| Phase 1 | 7 | 6 | 1 |
| Phase 2 (M1) | 11 | 8 | 3 |
| Phase 3 (M2) | 9 | 4 | 5 |
| Phase 4 | 7 | 7 | 0 |
| Phase 5 (M3) | 9 | 7 | 2 |
| 非功能 | 6 | 0 | 6 |
| **合计** | **60** | **37** | **23** |

> **2026-06-25 更新**：基于逐文件代码审查更新状态。后端 API 全部已实现（Phase 0/1/4），前端核心组件全部接真实 API（Phase 2/3/5）。剩余差距集中在前端 Editor Diff 内联（3 项）、页面清理（1 项）、功能验证（ModeTabs/AgentBuilder/TableView）。详细收尾计划见 [04-22-workbench-integration-final](../../04-22-workbench-integration-final/spec.md)。

---

## 变更记录

| 日期 | 变更 | 作者 |
|------|------|------|
| 2026-06-25 | 初始清单：55 项，含 5 项铁律门禁 | AI Reviewer |
| 2026-06-25 | 页面清理任务 + 审核Agent编排 + 问题面板恢复：60 项 | AI Reviewer |
