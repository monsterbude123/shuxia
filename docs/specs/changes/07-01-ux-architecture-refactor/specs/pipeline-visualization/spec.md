# pipeline-visualization

> L2-130
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C4
> 关联决策: D1 (P0-P4 入口仅工作台内，不破坏扁平侧栏)
> 状态: draft
> 类型: MODIFIED

`WritingWorkspaceView.vue`（或工作台主视图）SHALL 在主区顶部新增 `StageProgress` 组件，水平展示 5 阶段（P0 沙盒 / P1 骨架 / P2 大纲 / P3 章节 / P4 审计）的当前状态（pending / active / done / failed），并展示各阶段螺旋门禁（gates）状态、子任务进度（task_history）、5 大 Agent 协作链（plot_orchestrator / scene_composer 等）。**后端无需新增端点**（`api_pipeline_state` 已存在并被 7 个 API 依赖）。**业务价值**：用户在工作台内一目了然掌握当前作品 P0-P4 推进情况与门禁阻塞点，无需跳转多个页面。

## ADDED Requirements

### Requirement: `StageProgress` 组件入口

> 来源: frontend/src/views/writing/WritingWorkspaceView.vue（无阶段进度展示）
> 变更: 工作台主视图顶部新增 StageProgress 组件

#### Scenario: 组件位置

- **GIVEN** 用户位于 `/writing/novel-001`（工作台）
- **WHEN** WritingWorkspaceView 渲染
- **THEN** 主区顶部 SHALL 渲染 StageProgress 组件
- **AND** StageProgress 高度 SHALL ≤ 80px（不抢主编辑区）
- **AND** SHALL NOT 占据整屏

#### Scenario: 组件位置仅工作台内（D1 决策）

- **GIVEN** StageProgress 实现完成
- **WHEN** 检查侧栏 / 全局导航
- **THEN** SHALL NOT 在侧栏新增 P0-P4 入口（D1 决策：保守不破坏扁平精简）
- **AND** SHALL 仅在工作台主视图（`/writing/:novelId`、`/workbench-unified`）可见
- **AND** SHALL NOT 出现在首页 / 书目管理 / 设置页

### Requirement: 5 阶段状态展示

> 后端: `api_pipeline_state` 返回 `{ stages: [{ id: 'P0'|'P1'|...|'P4', status: 'pending'|'active'|'done'|'failed', started_at?, completed_at? }] }`

#### Scenario: 5 阶段水平排列

- **GIVEN** 5 阶段存在
- **WHEN** StageProgress 渲染
- **THEN** SHALL 水平排列 5 个阶段节点：P0 沙盒 → P1 骨架 → P2 大纲 → P3 章节 → P4 审计
- **AND** 节点间 SHALL 有连接线（实线/虚线区分完成/未完成）
- **AND** 阶段名称 + 状态图标 SHALL 清晰可读

#### Scenario: 阶段状态颜色

- **GIVEN** 阶段状态值
- **WHEN** 节点渲染
- **THEN** `pending` SHALL 显示灰色圆圈
- **AND** `active` SHALL 显示蓝色脉冲动画
- **AND** `done` SHALL 显示绿色对勾
- **AND** `failed` SHALL 显示红色叉号
- **AND** 颜色 SHALL NOT 仅依赖（同时含图标，符合 ui-ux-pro-max Color Only 法则）

#### Scenario: 当前激活阶段高亮

- **GIVEN** 当前 `P2` 阶段为 `active`
- **WHEN** StageProgress 渲染
- **THEN** P2 节点 SHALL 高亮（蓝色 + 脉冲）
- **AND** P0/P1 节点 SHALL 显示为 `done`（绿色对勾）
- **AND** P3/P4 节点 SHALL 显示为 `pending`（灰色）
- **AND** SHALL NOT 全部节点同一颜色

#### Scenario: 阶段失败提示

- **GIVEN** 某阶段 `status='failed'`
- **WHEN** StageProgress 渲染
- **THEN** 对应节点 SHALL 显示红色 + 错误图标
- **AND** 鼠标悬停 SHALL 显示 tooltip 含失败原因（来自 `stages[].error`）
- **AND** 点击节点 SHALL 跳转至失败详情页

### Requirement: 螺旋门禁（gates）状态

> 后端: api_pipeline_state 返回 `gates: [{ stage_id, gate_name, status, blocking_reason? }]`

#### Scenario: 门禁通过

- **GIVEN** P2 阶段的 `gates[0].status='passed'`
- **WHEN** StageProgress 渲染
- **THEN** 该门禁 SHALL 显示小绿色对勾
- **AND** SHALL NOT 阻塞 P3 启动

#### Scenario: 门禁阻塞

- **GIVEN** P2 阶段的 `gates[0].status='blocked'` + `blocking_reason="主线冲突未解决"`
- **WHEN** StageProgress 渲染
- **THEN** 该门禁 SHALL 显示橙色警告
- **AND** 鼠标悬停 SHALL 显示 tooltip "阻塞：主线冲突未解决"
- **AND** P3 阶段 SHALL 保持 `pending`（不激活）

#### Scenario: 多门禁展开

- **GIVEN** 某阶段含 3 个 gates
- **WHEN** 节点悬停
- **THEN** SHALL 展开 popover 列出全部 gates
- **AND** SHALL NOT 仅显示聚合状态

### Requirement: 子任务进度

> 后端: `task_history` 表（`{ stage_id, task_name, status, progress, started_at, completed_at }`）

#### Scenario: 子任务进度条

- **GIVEN** 当前 P3 阶段有 5 个子任务（已完成 3 / 总 5）
- **WHEN** StageProgress 渲染
- **THEN** P3 节点下方 SHALL 显示进度条（60% 填充）
- **AND** 进度条颜色 SHALL 与阶段状态一致（active = 蓝、failed = 红）
- **AND** SHALL NOT 隐藏进度信息

#### Scenario: 子任务列表展开

- **GIVEN** 鼠标点击 P3 节点
- **WHEN** 交互触发
- **THEN** SHALL 展开下拉面板，列出全部子任务（任务名 + 状态 + 耗时）
- **AND** SHALL NOT 仅显示数字

### Requirement: 5 大 Agent 协作链

> Agent: plot_orchestrator / scene_composer / character_writer / foreshadow_tracker / audit_reviewer

#### Scenario: Agent 协作链展示

- **GIVEN** 当前 P3 阶段涉及 3 个 Agent
- **WHEN** StageProgress 渲染（展开态）
- **THEN** SHALL 显示 Agent 协作链：plot_orchestrator → scene_composer → character_writer
- **AND** 当前活跃 Agent SHALL 高亮
- **AND** SHALL NOT 显示全部 5 Agent（仅相关阶段涉及的）

#### Scenario: Agent 角色说明

- **GIVEN** 用户悬停 Agent 节点
- **WHEN** tooltip 渲染
- **THEN** SHALL 显示 Agent 名称 + 职责简述（如"plot_orchestrator: 主线编排"）
- **AND** SHALL NOT 仅显示名称

### Requirement: 实时刷新

> 后端: api_pipeline_state 支持轮询或 SSE

#### Scenario: 轮询刷新

- **GIVEN** StageProgress 已渲染
- **WHEN** 每 5 秒 SHALL 触发 `GET /api/v1/writing/{novelId}/pipeline/state`
- **THEN** 阶段状态变化 SHALL 反映在 UI（无需手动刷新）
- **AND** 切换页面后 SHALL 停止轮询（避免泄漏）

#### Scenario: 手动刷新

- **GIVEN** StageProgress 已渲染
- **WHEN** 用户点击"刷新"按钮
- **THEN** SHALL 立即调用 API 并更新 UI
- **AND** SHALL NOT 需要等待下次轮询

### Requirement: 错误态与空态

#### Scenario: pipeline_state API 失败

- **GIVEN** API 返回 5xx
- **WHEN** StageProgress 处理响应
- **THEN** SHALL 显示灰色占位 + tooltip "暂不可用"
- **AND** SHALL 保留上次成功数据（避免完全空白）
- **AND** SHALL 提供"重试"按钮

#### Scenario: 作品无 pipeline 记录

- **GIVEN** 新建作品未启动 P0
- **WHEN** StageProgress 渲染
- **THEN** SHALL 显示"未启动"+ "开始 P0 沙盒"按钮
- **AND** SHALL NOT 显示全 pending 5 节点（误导用户已推进）

## Open Questions

- 5 阶段连接线动画：未完成阶段是否显示"流动"动画？初版无动画（性能优先），列为 P2。
- 阶段状态变化是否需要"toast 通知"（如"已进入 P3 章节"）？倾向**无 toast**（避免噪音），列为 P2。
- StageProgress 是否需要支持"跳转到某阶段"（点击 P2 节点直接打开大纲编辑）？初版仅显示状态，**不支持跳转**（避免误操作）。
- 5 大 Agent 名称是否需要中英对照？初版仅中文，标签参考 PlotOrchestrator/SceneComposer 等。
