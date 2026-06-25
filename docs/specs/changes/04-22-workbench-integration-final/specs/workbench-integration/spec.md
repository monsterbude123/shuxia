# Spec — 工作台整合（BDD 场景）

> **关联 Proposal**: [../proposal.md](../proposal.md) | **关联 Design**: [../design.md](../design.md)
> **创建**: 2026-06-25
> **编号体系**: L0-L4（基础设施 → 业务核心 → 业务应用 → 集成网关 → 前端页面）

---

## ADDED Requirements

### [L0-001] Requirement: 全局铁律门禁

#### Scenario: 前端 0 mock

- **WHEN** 执行 `grep -ri "mock\|sleep\|TODO\|占位\|敬请期待" frontend/src/`
- **THEN** 结果 SHALL 返回空（注释除外）

#### Scenario: 前端类型检查

- **WHEN** 执行 `vue-tsc --noEmit`
- **THEN** 返回码 SHALL 为 0

#### Scenario: 前端构建验证

- **WHEN** 执行 `npm run build`
- **THEN** 返回码 SHALL 为 0

#### Scenario: 按钮功能完整性

- **WHEN** 检查每个可见按钮
- **THEN** 每个按钮 SHALL 有真实功能（非 alert mock）

---

### [L0-002] Requirement: 文档同步（实施完成后执行）

#### Scenario: 模块文档与代码一致

- **WHEN** 所有代码变更完成
- **THEN** engine.md SHALL 包含 task_planner/executor/chat/agent_router/orchestrator 子模块描述
- **AND** interfaces.md SHALL 包含 v0.4 新增路由和 API 端点
- **AND** infrastructure.md SHALL 包含 agents/skills/rules 等新表

---

### [L2-100] Requirement: 后端 Rule 注入

#### Scenario: task_chat 加载 agent 关联规则

- **WHEN** task_chat.run_task_chat() 构建 system prompt
- **THEN** 系统 SHALL 从 agent_rules 关联表加载该 agent 的 rules
- **AND** rules SHALL 按 scope 排序注入 system prompt（global → project → file → inline）

---

### [L2-101] Requirement: LangGraph 节点动态 prompt

#### Scenario: 写作管线节点从 skills 表加载 prompt

- **WHEN** chapter_writing_graph 执行任意节点（voice/beat/prose/review 等）
- **THEN** 节点 SHALL 优先从绑定的 skill.prompt_template 加载 system prompt
- **AND** 不存在时 fallback 到硬编码默认 prompt

---

### [L2-102] Requirement: 编排闭环端到端

#### Scenario: 指令 → 规划 → DAG 执行 → 结果入库完整链路

- **WHEN** 用户发送一条完整 NL 指令（如"以严峰视角推进第7章，回收伏笔#3"）
- **THEN** 系统 SHALL 自动完成：task_planner.analyze_and_plan() → task_executor.execute_dag() → 结果入库
- **AND** SSE 流式推送 DAG 各节点执行状态到前端
- **AND** 执行结果 SHALL 入库 chapter_drafts / beat_sheets / chapter_reviews / foreshadows / task_history

#### Scenario: DAG 节点失败时的错误处理

- **WHEN** DAG 中某个节点执行失败
- **THEN** 系统 SHALL 通过 SSE 推送失败节点信息
- **AND** 已成功的节点结果 SHALL 保留不丢失
- **AND** 失败原因 SHALL 记录到 task_history.error_log

---

### [L3-150] Requirement: UnifiedOrchestrator 统一入口

#### Scenario: 一条指令自动路由到 chapter 路径

- **WHEN** 用户 POST `/api/v1/{novel_id}/execute` with `{"instruction": "写第7章", "mode": "auto"}`
- **THEN** 系统 SHALL 自动识别为 chapter writing 任务
- **AND** 调用 chapter_writing_graph 执行写作管线
- **AND** SSE 流式推送执行进度
- **AND** 结果入库 chapter_drafts + beat_sheets + chapter_reviews

#### Scenario: 一条指令自动路由到 task 路径

- **WHEN** 用户 POST `/api/v1/{novel_id}/execute` with `{"instruction": "检查所有角色的OOC情况"}`
- **THEN** 系统 SHALL 自动识别为 agent task
- **AND** 调用 task_planner → task_executor 拆解并执行
- **AND** SSE 流式推送 DAG 节点执行状态
- **AND** 结果入库 task_history

#### Scenario: 指定 mode override

- **WHEN** 用户 POST `/api/v1/{novel_id}/execute` with `{"instruction": "写第7章", "mode": "chapter"}`
- **THEN** 系统 SHALL 跳过意图判断，直接走 chapter 路径

---

### [L4-200] Requirement: 编辑器行内 Diff

#### Scenario: 选中文本后 @agent 召唤 → Diff 内联展示

- **WHEN** 用户选中编辑器正文 → 输入 `@agent 优化这段描写`
- **THEN** 系统 SHALL 调用 inline-edit API 获取 AI 修改建议
- **AND** DIFF SHALL 内联展示在编辑器正文区域（非仅卡片）
- **AND** 新增行以绿色背景标识
- **AND** 删除行以红色背景+删除线标识
- **AND** 修改行以黄色背景标识
- **AND** 流式输出实时插入（接 SSE）

#### Scenario: 逐条接受/拒绝 Diff

- **WHEN** 内联 Diff 展示后
- **THEN** 每条 Diff SHALL 有独立的 [接受] [拒绝] 按钮
- **AND** 接受 → 修改应用到编辑器正文
- **AND** 拒绝 → 恢复原文本
- **AND** 逐条操作互不影响

#### Scenario: 段落级作者标记

- **WHEN** AI 生成内容内联到编辑器
- **THEN** 系统 SHALL 标记段落来源（用户写作 vs AI 生成）
- **AND** 悬停段落显示作者标记气泡

---

### [L4-201] Requirement: StatusBar 写作工具语义化

#### Scenario: StatusBar 展示写作相关信息

- **WHEN** 打开任意章节
- **THEN** StatusBar SHALL 显示当前章节位置（如 `📖 第3章`）
- **AND** StatusBar SHALL 显示 AI 建议条数（如 `💡3条建议`）
- **AND** StatusBar SHALL 显示审查状态（如 `🔍审查通过`）
- **AND** StatusBar SHALL 显示当前字数
- **AND** StatusBar SHALL 显示当前视图名称

#### Scenario: StatusBar 不含代码 IDE 语义

- **WHEN** 工作台在任何视图下
- **THEN** StatusBar SHALL NOT 显示 Git 分支（如 `⎇ main`）
- **THEN** StatusBar SHALL NOT 显示错误/警告计数（如 `✕0 ⚠0`）
- **THEN** StatusBar SHALL NOT 显示编码格式（如 `UTF-8`）
- **THEN** StatusBar SHALL NOT 显示语言模式（如 `Markdown`）

---

### [L4-202] Requirement: 页面清理

#### Scenario: 废弃页面标记

- **WHEN** 用户访问 `/workbench-trae`
- **THEN** 系统 SHALL 重定向到统一工作台路由
- **AND** 废弃页面顶部含 `<!-- deprecated: v0.4 统一工作台完成后移除 -->` 注释

#### Scenario: 独立设置页面收敛

- **WHEN** 用户访问 `/settings/rules` 或 `/settings/skills`
- **THEN** 系统 SHALL 重定向到 Unified 工作台的设置视图
- **AND** 废弃页面含 deprecated 注释

#### Scenario: 保留页面不受影响

- **WHEN** 用户访问 `/subculture-library` 或 `/packages/:id/docs/:docId`
- **THEN** 页面 SHALL 正常运作，不被标记为废弃

---

### [L4-203] Requirement: ModeTabs 功能完整

#### Scenario: 7 个 ModeTab 全部可切换

- **WHEN** 用户点击任意 ModeTab
- **THEN** 对应面板 SHALL 可见
- **AND** 非当前 Tab 的面板 SHALL 隐藏

---

### [L4-204] Requirement: ContextInspector 功能完整

#### Scenario: 锁定上下文条目

- **WHEN** 用户在 ContextInspector 中锁定某个上下文条目
- **THEN** 该条目 SHALL 在后续 AI 调用中强制保留（不被动态裁剪）
- **AND** 锁定状态 SHALL 在 UI 中可见标识

#### Scenario: 调整上下文条目权重

- **WHEN** 用户调整某个上下文条目的权重滑条
- **THEN** 该条目在 AI context 中的优先级 SHALL 按权重排序
- **AND** 权重值 SHALL 持久化保存

#### Scenario: 移除与注入上下文

- **WHEN** 用户移除某个上下文条目
- **THEN** 该条目 SHALL 从当前 context 中排除
- **AND** 下次 AI 调用时不再包含该条目
- **WHEN** 用户手动注入一条自定义上下文
- **THEN** 该自定义条目 SHALL 追加到 AI context 末尾

#### Scenario: 快照保存与恢复

- **WHEN** 用户点击 [💾快照] 按钮
- **THEN** 当前完整上下文状态 SHALL 保存为快照
- **AND** 后续可通过快照列表恢复该状态

---

### [L4-205] Requirement: 文件树 CRUD 完整

#### Scenario: 创建/重命名/删除文件节点

- **WHEN** 用户在文件树中右键 → 新建文件/文件夹
- **THEN** 节点 SHALL 创建并持久化
- **WHEN** 用户重命名节点
- **THEN** 名称 SHALL 更新并持久化
- **WHEN** 用户删除节点
- **THEN** 节点 SHALL 移除并持久化

#### Scenario: 拖拽移动节点

- **WHEN** 用户拖拽文件树节点到另一个父节点下
- **THEN** 节点 SHALL 移动到目标位置
- **AND** 层级关系 SHALL 正确更新

#### Scenario: 右键菜单操作

- **WHEN** 用户在文件树节点上右键
- **THEN** SHALL 弹出上下文菜单（新建/重命名/删除/移动）
- **AND** 每个菜单项 SHALL 触发对应功能（非 alert mock）

---

### [L4-206] Requirement: AgentBuilder 测试运行

#### Scenario: 测试运行按钮接真实 LLM API

- **WHEN** 用户在 AgentBuilder 中点击测试运行按钮
- **THEN** 系统 SHALL 调用 `POST /agents/{id}/test` API
- **AND** 返回真实 LLM 响应（非 mock alert）
- **AND** 响应结果 SHALL 展示在 AgentBuilder 面板中

---

## 非目标 (Non-Goals)

以下明确不做，防止范围蔓延：

| 非目标 | 原因 |
|--------|------|
| 不新增后端 CRUD API | 全部已实现 |
| 新增 1 个 orchestrator 统一入口（BE-FIX-03），不在此之外增加 API | 最小变更 |
| 不改变布局结构 | Unified 布局已是最终形态 |
| 不新增 ModeTabs | 7 个 ModeTab 已定 |
| 不做 Monaco Editor 集成 | v0.4 限 contenteditable |
| 不做 Agent 间自动互调 | v0.4 限 Builder DAG |
| 不引入新的外部依赖 | 避免依赖膨胀 |

---

## 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| EditorView textarea → contenteditable 迁移 | MEDIUM | 先做 Diff 内联（P0），contenteditable 延后评估 |
| useInlineAI ponytail mock → 真实 API | LOW | inline-edit API 已存在，直接替换 |
| 页面清理遗漏 | LOW | `grep -r "deprecated"` 验证 |
