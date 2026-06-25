# Spec — IDE 工作台 Trae 统一版 (Unified)

> **版本**: 0.4.0
> **状态**: draft（待 approved）
> **创建**: 2026-06-25
> **合并自**: [ide-workbench-ai-transparency](../04-01-ide-workbench-ai-transparency/spec.md) v0.2.1（功能范式）+ [ide-workbench-ai-transparency-adv](../04-02-ide-workbench-ai-transparency-adv/spec.md) v0.3.0（Trae 布局）
> **对标参考**: Trae IDE 工作范式 + Trae IDE 实际截图
> **变更性质**: 合并功能与布局，补齐编排闭环，强化透明化，禁止占位 UI

***

## 0. 合并动机

v0.2.1 定义了完整功能范式但布局是 VS Code 风格；v0.3.0 迁移到 Trae 布局但删减了核心功能（ContextInspector、多视图、文件树主维度）。两者割裂导致"差很多意思"。

本 spec 合并两者：**以 v0.2.1 功能范式为内核，以 v0.3.0 Trae 布局为外壳，补齐编排闭环，恢复透明化，文件树升为主组织维度**。

***

## 1. 铁律（不可协商）

```
1. 禁止占位 UI — 每个面板/按钮/视图必须接真实后端，不允许 mock 数据、"P2 再实现"占位、sleep 假执行
2. 禁止孤儿功能 — 后台写好的能力必须接入 API 闭环（task_planner / agent_router / task_templates 执行）
3. 透明化优先 — AI 用的上下文/角色/规则/维度/提示词必须可见可改，不允许黑盒
4. 文件归档为主维度 — 阶段/分类/维度作为文件夹类型，文件树是主组织入口
5. 图用图显示，结构化用结构化显示 — 不混用展示形式
6. 对标 Trae 完整体系 — 智能体/模型/索引/技能/规则五维落地，不只是标签
```

违反任一铁律 → 🛑 停止，回退。

***

## 2. 背景与目标

### 2.1 核心问题

书侠工作台的根本问题不是视觉，而是**工作范式缺失 + 编排闭环未打通 + 透明化被删减**。

| 维度    | Trae IDE                        | 书侠当前                       | 差距       |
| ----- | ------------------------------- | -------------------------- | -------- |
| 用户角色  | 主导者——发指令、审结果、随时干预               | 旁观者——点按钮、看输出               | 无法指挥 AI  |
| AI 角色 | 执行者——被调用、可中断、可纠正                | 黑盒——管线跑完、不可逆               | 不可控      |
| 交互模式  | Chat（单步）+ Builder（批量编排）         | 只有"一键生成"                   | 缺少编排     |
| 编排闭环  | 前端 DAG → 后端执行 → SSE 流式          | 前端 DAG mock(sleep) → 无后端执行 | **闭环断裂** |
| 透明性   | 可看 Prompt、可编辑上下文、可锁定规则          | adv 删了 Inspector           | 透明化丢失    |
| 资源管理  | Skill/Agent/Model/Index/Rule 五维 | 只有标签                       | 基础设施缺失   |

### 2.2 核心原则

1. **用户主导、AI 执行、全程透明、可随时干预** — Trae 范式
2. **双模式并存** — Chat 模式（单步）+ Builder 模式（批量编排，接真实后端）
3. **Agent 可配置** — 多个 Agent 各司其职，可测试运行
4. **上下文可控** — 能看、能改、能锁、能加权
5. **协作编辑** — 用户和 AI 在同一编辑器交替工作
6. **文件归档习惯** — 树状组织，阶段/分类/维度为文件夹类型
7. **双层透明化** — 全局 Inspector 常驻 + 章节级内联展开

### 2.3 非目标

- 不修改 LangGraph 两图拓扑（PlotDesignGraph 7步 + ChapterWritingGraph 11步不变）
- 不新增 AI 模型能力（Skill/Agent 是 UI 层调度，不改 LLM 底层）
- 不做实时多人协作
- 不做移动端适配（桌面 1920×1080 起，1366×768 折叠侧栏）
- v0.4 不做 Agent 间自动互调（Builder DAG 间接实现跨 Agent 编排）

***

## 3. 布局规格（adv 风格 + 透明化恢复）

> **采用 adv v0.3.0 的 Trae 截图布局**：TaskPanel 左 | AgentChat+Editor 中 | FileExplorer 右。
> **修正 adv 的两处删减**：恢复 ContextInspector（作为右侧切换面板）+ 恢复多视图。
> **精简无关 ModeTabs**：去掉代码/浏览器/MCP/Claude Code（代码 IDE 特有，与小说创作无关）。

### 3.1 目标布局

```
┌──────────────────────────────────────────────────────────────────┐
│ TitleBar (36px): ⊞ 书侠 | 项目 | ModeTabs | [模型▾] | 窗口控制     │
├──────┬────────────────────────────┬───────────────────────────────┤
│TaskPanel│ 中心区域                 │ 右侧切换面板 (260px)           │
│(左侧)   │  ┌─AgentChat─────────┐  │ ┌─切换标签──────────────┐     │
│260px    │  │ 320px              │  │ │[📁文件][🔍检查器][🛠Skills]     │     │
│         │  │ 思考过程/引用       │  │ ├──────────────────────┤     │
│+新任务  │  │ 对话流             │  │ │ 文件模式:             │     │
│任务列表 │  │ [💬Chat][📋Builder]│  │ │  ├构思阶段            │     │
│●进行中  │  │ 输入框 /plan /spec │  │ │  ├大纲阶段            │     │
│✓完成    │  └────────────────────┘  │ │  └亚文化库            │     │
│○等待    │  ┌─Editor─────────────┐  │ │                      │     │
│         │  │ TabBar: 第3章×│关系图×│  │ │ 检查器模式(章节级):   │     │
│         │  │ 面包屑: 大纲>第3章   │  │ │  ▼AI上下文(四层)      │     │
│         │  │ 工具栏: 预览/MD      │  │ │  ├角色(3)[锁定][权重] │     │
│         │  │ ┌─编辑器内容─────┐  │  │ │  ├伏笔(2)[移除]      │     │
│         │  │ │ 正文+Diff内联  │  │  │ │  ├规则(5)[编辑]      │     │
│         │  │ │ @agent /skill │  │  │ │  └完整Prompt[复制]   │     │
│         │  │ └────────────────┘  │  │ └──────────────────────┘     │
│         │  └─────────────────────┘  │                               │
├──────┴────────────────────────────┴───────────────────────────────┤
│ BottomPanel (可折叠): 输出|终端|管线                                │
├──────────────────────────────────────────────────────────────────┤
│ StatusBar (24px): 分支|错误/警告|光标|编码|语言|字数|⚡建议         │
└──────────────────────────────────────────────────────────────────┘
```

### 3.2 区域职责

| 区域          | 位置 | 宽度              | 职责                            | 可折叠 |
| ----------- | -- | --------------- | ----------------------------- | --- |
| TitleBar    | 顶部 | 100%            | 36px，Logo+项目+ModeTabs+模型+窗口控制 | 否   |
| TaskPanel   | 左侧 | 260px (200-400) | 任务列表 + 状态（✓●○✗）+ 新任务入口        | 是   |
| AgentChat   | 中左 | 320px (240-480) | Chat 对话 + Builder 任务编排，Tab 切换 | 是   |
| Editor      | 中心 | flex-1          | 多标签编辑器 + Diff 内联 + @agent 召唤  | 是（智能体/终端模式下隐藏）   |
| 右侧切换面板      | 右侧 | 260px (200-400) | 文件树 / 上下文检查器 / Skills 切换               | 是   |
| BottomPanel | 底部 | 100%            | 输出/终端/管线，可折叠                  | 是   |
| StatusBar   | 最底 | 100%            | 24px，状态信息 + AI 主动建议           | 否   |

**折叠规则**：所有侧边面板（TaskPanel / AgentChat / 右侧 / BottomPanel）可独立折叠/展开；Editor 在特定 ModeTabs（智能体/终端）下隐藏；折叠状态持久化到 localStorage。

### 3.3 右侧切换面板（文件树 / 检查器 / Skills）

**解决 adv 删减 ContextInspector 的问题 + Skills 管理入口可见性**：右侧面板支持三种模式切换，而非删减检查器。

| 模式     | 触发                    | 显示内容                             |
| ------ | --------------------- | -------------------------------- |
| 📁 文件  | 点击「文件」标签 / 默认         | 文件树（归档主维度）                       |
| 🔍 检查器 | 点击「检查器」标签 / 打开章节时自动切换 | 上下文检查器（四层上下文 + 角色 + 规则 + Prompt） |
| 🛠 Skills | 点击「Skills」标签 | Skill 管理（提示词模板列表 + 编辑 + 预览，接真实 skills API） |

**章节级透明化**：当 Editor 打开某章节时，右侧自动切换到检查器模式，展示该章节的 AI 上下文。用户可手动切回文件或 Skills 模式。

**Skills 管理入口**：Skills 始终可通过右侧切换面板的「🛠 Skills」标签访问，不需要进入设置。支持新建/编辑/预览/删除提示词模板，接 `CRUD /api/v1/settings/skills` 真实后端。

### 3.4 ModeTabs（精简，去掉与小说创作无关标签）

| 模式       | 显示面板                     | 隐藏面板           | 说明                                        |
| -------- | ------------------------ | -------------- | ----------------------------------------- |
| 实时跟随（默认） | 全面板                      | —              | TaskPanel+AgentChat+Editor+右侧+BottomPanel |
| 智能体      | AgentChat（全宽）+ TaskPanel | Editor + 右侧    | 专注 AI 对话与任务编排                             |
| 编辑器      | Editor + AgentChat + 右侧  | TaskPanel      | 专注写作（所见即所得编辑）                          |
| 代码       | Editor（文本编辑，默认只读，可开启编辑模式） | AgentChat + 右侧 | 文本/代码编辑，支持小说文本、配置文件、脚本；默认只读预览，点击「开启编辑」后可修改 |
| 文档       | Editor（文档预览全宽）           | AgentChat + 右侧 | 文档阅读模式                                    |
| 设置       | 设置面板（全宽）                 | 其他             | Agent/规则/模型配置（Skills 在右侧面板管理）            |
| 终端       | BottomPanel（全高）          | 其他             | 终端/管线全屏                                   |

**去掉的标签**（与小说创作无关）：

- ❌ 浏览器 — 不需要内嵌浏览器
- ❌ MCP — 不作为顶级标签（降级到设置）
- ❌ Claude Code — Trae 特有，书侠无此功能

**铁律**：每个 ModeTab 点击必须有实际面板切换，禁止空标签。

### 3.5 文件树（归档主维度，P0，位于右侧）

**升级自 v0.2.1 P0.5-F → 本 spec P0**

- **嵌套文件夹**：无限层级，用户自由组织
- **文件夹类型**：
  - 普通文件夹
  - 阶段文件夹（构思/大纲/修订，含状态流转）
  - 分类文件夹（角色/世界观/剧情/亚文化）
  - 维度文件夹（按维度自动聚合）
  - 智能文件夹（按标签自动归集）
- **多标签归属**：一份文档可同时标记"角色"+"第一卷"+"主线"
- **拖拽改归属**：拖拽文件到文件夹 → 调用 API 持久化
- **版本快照**：右键 → 历史版本 → 恢复
- **右键菜单**：新建/重命名/删除/复制/移动/查看历史

**后端依赖**：文件树数据必须来自真实 API（`GET /api/v1/writing/{novelId}/files/tree`），不允许前端 mock 默认数据。

### 3.6 BottomPanel（精简，去掉代码 IDE 特有标签）

| 标签          | 保留   | 说明                     |
| ----------- | ---- | ---------------------- |
| 输出          | ✅    | AI 执行日志、任务输出           |
| 终端          | ✅    | xterm.js 交互终端（可选，P0.5） |
| 管线          | ✅    | LangGraph 节点图 + SSE 流式 |
| 问题          | ✅    | 审核 Agent 审查结果列表（章节/大纲/设定审核问题 + 建议修改） |
| 调试控制台       | ❌ 去掉 | 代码 IDE 特有              |
| Claude Code | ❌ 去掉 | Trae 特有                |
| 书签          | ❌ 去掉 | 小说创作不需要                |

***

## 4. 范围定义

### 4.1 P0 — 工作范式 + 编排闭环 + 透明化（必须）

#### A. 编排闭环（新增重点，后端先行）

**问题**：`task_planner.analyze_and_plan()` 审批模型审查某个类型材料提出来的问题；`task_templates` 只有 CRUD 无执行端点；`agent_router` 只返回 Mock；前端 `useTaskOrchestrator` 执行是 `sleep(ms)` mock。

**目标**：打通"用户指令 → AI 拆解任务 → DAG 调度 → 逐任务执行 → SSE 流式反馈"完整闭环。

**后端改造**：

| 序号         | 任务                                                              | 文件                             | 说明                                               |
| ---------- | --------------------------------------------------------------- | ------------------------------ | ------------------------------------------------ |
| BE-ORCH-01 | 新增 `POST /api/v1/writing/{novelId}/task/plan`                   | `interfaces/api/v1/writing.py` | 调用 `task_planner.analyze_and_plan()` 拆解用户指令为任务列表 |
| BE-ORCH-02 | 新增 `POST /api/v1/writing/{novelId}/task/templates/{id}/execute` | 同上                             | 执行保存的任务模板，按 DAG 调度                               |
| BE-ORCH-03 | 新增 `POST /api/v1/writing/{novelId}/task/builder/run`            | 同上                             | Builder 模式：接收任务 DAG，后端调度执行（复用 task\_chat）        |
| BE-ORCH-04 | `agent_router.route_agent_call()` 接入真实 LLM                      | `engine/agent_router.py`       | 去掉 `_mock_llm_call`，调用真实 LLM Client              |
| BE-ORCH-05 | Builder 执行器：按 `depends_on` 拓扑排序 + 并行同层 + onFailure 策略           | 新建 `engine/task_executor.py`   | 后端 DAG 执行器，SSE 推送进度                              |

**前端改造**：

| 序号         | 任务                                           | 文件                                          | 说明                                |
| ---------- | -------------------------------------------- | ------------------------------------------- | --------------------------------- |
| FE-ORCH-01 | `useTaskOrchestrator.ts` 去掉 `sleep(ms)` mock | `composables/useTaskOrchestrator.ts`        | 调用 `task/builder/run` 真实 API      |
| FE-ORCH-02 | TaskPanelBuilder 智能拆解接 `task/plan` API       | `components/workbench/TaskPanelBuilder.vue` | 去掉 `planFromInstruction` 关键词 mock |
| FE-ORCH-03 | 任务执行进度接 SSE 流式                               | `composables/useTaskOrchestrator.ts`        | 实时更新任务状态                          |

#### B. 任务面板（Chat + Builder，接真实后端）

**对标**：Trae IDE Chat 面板 + Builder/Task 模式

**Chat 模式**：逐条对话，调用 `task/chat`（已实现），返回 diff 建议，可接受/拒绝/追问。

**Builder 模式**：前端维护任务 DAG → 提交 `task/builder/run` → 后端执行 → SSE 流式反馈。

**任务依赖模型**（复用 v0.2.1 §2.1-A 的 BuilderTask 接口）：

- `dependsOn` / `dataFlow` / `status` / `onFailure` / `maxRetries`
- 不支持条件分支、回滚（v0.4 限定）
- 任务列表可保存为模板（调用 `task/templates` CRUD，已实现）

#### C. Agent Builder（接真实后端）

**对标**：Trae IDE Agent 定义

复用 v0.2.1 §2.1-B 的 Agent 定义模型（Persona + Skills + Tools + Rules + Context Scope + Model）。

**后端依赖**：

- `CRUD /api/v1/settings/agents` — 已实现
- `POST /api/v1/settings/agents/{id}/test` — **需实现**，调用真实 LLM 测试 Agent

**5 个系统预设 Agent**：chapter-reviewer / dialogue-polisher / plot-designer / world-builder / style-cop（复用 v0.2.1 定义）。

#### D. 主区域多视图 + 多标签

**对标**：Trae IDE 编辑器区域

复用 v0.2.1 §2.1-C 的多标签 + 4 视图：

- **编辑视图**：Markdown 编辑器 + @agent / /skill 召唤 + Diff 内联
- **关系图视图**：ECharts 力导向图（复用 `views/GraphView.vue` 完整实现，迁移到 workbench 内）
- **数据表视图**：n-data-table + 筛选/排序/内联编辑
- **管线视图**：LangGraph 节点图 + 实时运行状态（复用 PipelineView\.vue）

**铁律**：workbench 内的 GraphView 必须是完整实现，不允许占位符。当前 `components/workbench/views/GraphView.vue` 是占位，必须迁移 `views/GraphView.vue` 的完整实现。

#### E. 行内 AI 协作编辑

复用 v0.2.1 §2.1-D 的行内 diff 协作（选中文本 → 召唤 Agent → diff → 接受/拒绝）。

**后端依赖**：`POST /api/v1/writing/{novelId}/chapter/{n}/inline-edit` — 已实现。

**前端改造**：EditorView 集成 DiffSuggestion 内联展示（当前仅 TaskPanelChat 卡片展示，需内联到编辑器正文）。

#### F. 双层透明化（右侧切换面板的检查器模式）

**这是用户核心诉求，恢复 adv 删减的 ContextInspector 并增强。**

**实现方式**：ContextInspector 不再独占右侧 360px 常驻面板，而是作为右侧切换面板（260px）的「🔍 检查器」模式，与「📁 文件」模式切换。详见 §3.3。

**全局检查能力（检查器模式始终可用）**：

- 复用 v0.2.1 §2.1-E 的上下文可控面板
- 锁定/解锁、权重调节、移除、临时注入、编辑、快照
- 后端依赖：`PUT /api/v1/writing/{novelId}/chapter/{n}/context` — **需实现**

**章节级透明化（编辑器打开章节时，右侧自动切换到检查器模式）**：

- 当 Editor 打开某章节时，右侧面板自动切换到「🔍 检查器」模式（见 §3.3），加载该章节的：
  - AI 上下文参考（四层：T0硬约束/T1触发角色/T2语义检索/T3伏笔）
  - 角色信息（本章出场角色列表 + 档案链接）
  - 规则（命中的 Global/Project/File 规则）
  - 维度（境界/势力/地理等标签）
  - **完整 Prompt 预览**（实时拼接的四层上下文 + 指令）
- 所有项可干预（锁定/权重/移除/编辑）
- `[▶ 以当前上下文重新生成]` — 重新调用 AI
- `[💾 保存为上下文快照]` — 持久化当前配置
- 用户可手动点击「📁 文件」切回文件树模式

**后端依赖**：

- `GET /api/v1/writing/{novelId}/chapter/{n}/context` — **需实现**，返回四层上下文
- `PUT /api/v1/writing/{novelId}/chapter/{n}/context` — **需实现**，更新配置
- `POST /api/v1/writing/{novelId}/chapter/{n}/context/snapshot` — **需实现**
- `GET /api/v1/writing/{novelId}/context/snapshots` — **需实现**

**数据来源**：复用后台已实现的四层上下文组装（`chapter_writing_nodes.context_node`），抽取为独立模块 `engine/context/builder.py`。

### 4.2 P0.5 — 展示层基础

#### G. 归档式文件树（已在 §3.4 定义为 P0）

文件树已提升为 P0，此处不重复。

#### H. 主区域视图系统

复用 v0.2.1 §2.2-G 的视图规格表（编辑/关系图/数据表/管线/检查器各自最小尺寸）。

### 4.3 P1 — 基础设施

#### I. Skill 重定义（接真实后端）

复用 v0.2.1 §2.3-H 的 Skill 升级定义（promptTemplate + variables + toolChain + contextSelector + postProcess + triggerConditions）。

**后端依赖**：

- `CRUD /api/v1/settings/skills` — **需实现**（当前前端 SkillManager 是 mock）
- `POST /api/v1/settings/skills/{id}/preview` — **需实现**，预览渲染后 Prompt

**铁律**：提示词模板必须做成 Skill，Skill 必须接真实后端存储和预览。

**前端入口**：Skills 管理通过右侧切换面板的「🛠 Skills」标签访问（见 §3.3），不放在设置页。SkillManager.vue 从 `views/settings/` 迁移到 `components/workbench/` 作为右侧面板的 Skills 模式组件。

#### J. 亚文化库（独立资源域）

复用 v0.2.1 §2.3-I 的亚文化库定义（术语/梗/风格/参考作品/圈层偏好）。

**后端依赖**：

- `CRUD /api/v1/subculture-library` — **需实现**（当前 subculture 域是包管理，不是库管理）
- `POST /api/v1/subculture-library/extract` — **需实现**，从包提取

**注**：后台已有完整的亚文化包管理（导入/验证/向量化），亚文化库是从包中提取高频片段的独立资源域，不是替代包。

#### K. 模型路由

复用 v0.2.1 §2.3-J 的模型路由表。每个 Agent 可绑定默认模型，Builder 中可覆盖。

#### L. 索引健康面板（接真实后端）

复用 v0.2.1 §2.3-K 的索引面板。

**后端依赖**：`GET /api/v1/settings/index/status` — **需实现**，返回真实覆盖率（基于 ChromaDB）。

**前端改造**：IndexPanel 已实现但未嵌入 ActivityBar/ModeTabs，需接入并去 mock。

#### M. AI 主动建议（接真实后端）

复用 v0.2.1 §2.3-N 的主动建议（伏笔未回收/角色长期未出场/世界观违反/上下文空洞/词频异常）。

**后端依赖**：`GET /api/v1/writing/{novelId}/suggestions` — **需实现**。

### 4.4 P2 — 深化

#### N. 规则分层

复用 v0.2.1 §2.4-L 的四层规则（Global/Project/File/Inline）。

**前端改造**：RuleManager 已实现，需嵌入 workbench 而非独立路由。

#### O. 管线深度可视

复用 v0.2.1 §2.4-M 的管线增强（节点详情/checkpoint 回滚/SSE 流式/错误重试）。

**前端改造**：PipelineView 已实现，需接真实 SSE（当前是 mock 流式事件）。

#### P. 多 Agent 协作（远期）

v0.4 不做 Agent 间自动互调，通过 Builder DAG 间接实现跨 Agent 编排。

### 4.5 P0 — 页面清理（去冗余）

#### Q. 过时页面标记与清理

**问题**：当前项目存在大量独立路由页面（router/index.ts 共 29 条路由），部分页面在统一工作台完成后将变为冗余。需要标记、归档，避免用户混淆和维护负担。

**已确认保留的页面**（用户认可）：
| 页面 | 路由 | 说明 |
|------|------|------|
| 亚文化库 | `/subculture-library` | 亚文化库管理，用户认可 |
| 文档查看器 | `/packages/:id/docs/:docId` | 亚文化包文档阅读，用户认可 |

**标记规则**（在页面组件顶部添加 `<!-- deprecated: v0.4 统一工作台完成后移除 -->` 注释）：
- 独立的全屏页面（GraphView / CastView / ChapterWrite 等）→ 迁移到工作台内嵌视图后标记
- 旧版工作台路由（`/workbench-trae` / `/workbench*` redirect）→ 完成统一版后移除
- 独立设置页面（`/settings/rules` / `/settings/skills`）→ 迁移到工作台面板后移除

**执行时机**：Phase 5 完成（M3 里程碑）后，逐页面迁移 → 标记 → 验证 → 移除旧路由。

***

## 5. Trae IDE 对标矩阵（v0.4 完整版）

| Trae IDE 功能       | 书侠对标              | 优先级  | 后台状态          | 前端状态          | v0.4 目标   |
| ----------------- | ----------------- | ---- | ------------- | ------------- | --------- |
| Chat 面板           | 任务面板·Chat (B)     | P0   | ✅ task\_chat  | ⚠️ mock       | 接真实       |
| Builder/Task      | 任务面板·Builder (B)  | P0   | ❌ 无执行         | ⚠️ sleep mock | 闭环        |
| Agent Builder     | Agent Builder (C) | P0   | ✅ CRUD        | ✅             | 测试运行接 LLM |
| 多标签编辑             | 主区域多标签 (D)        | P0   | —             | ✅             | 保持        |
| Inline Edit+Diff  | 行内协作 (E)          | P0   | ✅ inline-edit | ⚠️ 卡片         | 内联到编辑器    |
| Context Inspector | 双层透明化 (F)         | P0   | ❌ 无 API       | ❌ adv删了       | 全恢复       |
| Explorer/FileTree | 归档文件树 (G)         | P0   | ❌ 无 API       | ⚠️ mock       | 接真实       |
| Split View        | 分屏 (D)            | P0.5 | —             | ✅             | 保持        |
| @-mention         | @agent /skill (E) | P0   | —             | ✅             | 保持        |
| Skill 面板          | Skill 管理 (I)      | P1   | ❌ 无 API       | ⚠️ mock       | 接真实       |
| Model 选择器         | 模型路由 (K)          | P1   | —             | ✅             | 保持        |
| Index 状态          | 索引面板 (L)          | P1   | ❌ 无 API       | ⚠️ mock       | 接真实       |
| Rule 配置           | 规则分层 (N)          | P2   | ❌ 无 API       | ✅             | 接真实       |
| 管线可视              | 管线深度 (O)          | P2   | ✅ SSE         | ⚠️ mock       | 接真实 SSE   |
| AI 主动建议           | StatusBar 建议 (M)  | P1   | ❌ 无 API       | ❌             | 接真实       |
| Terminal          | BottomPanel 终端    | P0.5 | —             | ⚠️ mock       | xterm.js  |

***

## 6. 数据模型

复用 v0.2.1 §4 的 7 张表定义：

- `task_history` — 任务历史
- `agents` + `agent_skills` + `agent_tools` + `agent_rules` — Agent 定义
- `skills` (v2) — Skill 升级版
- `context_snapshots` — 上下文快照
- `subculture_library` — 亚文化库
- `rules` — 规则分层
- `task_templates` — Builder 任务模板

**新增表**：

```sql
-- 文件归档树（P0，文件树接真实后端必需）
CREATE TABLE IF NOT EXISTS file_tree (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    parent_id TEXT,                      -- NULL = 根节点
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('file','folder')),
    folder_type TEXT DEFAULT 'normal',   -- normal|stage|category|dimension|smart
    file_ref TEXT,                       -- file 类型时关联的文档/章节 ID
    tags JSON DEFAULT '[]',              -- 多标签归属
    status TEXT DEFAULT 'drafting',      -- drafting|completed|reviewing
    sort_order INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id),
    FOREIGN KEY (parent_id) REFERENCES file_tree(id) ON DELETE CASCADE
);

-- 章节上下文配置（P0，透明化必需）
CREATE TABLE IF NOT EXISTS chapter_context_config (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    chapter_num INTEGER NOT NULL,
    locked_items JSON DEFAULT '[]',      -- 锁定的上下文项 ID
    weight_overrides JSON DEFAULT '{}',  -- {itemId: weight}
    removed_items JSON DEFAULT '[]',     -- 临时移除的项
    injected_rules JSON DEFAULT '[]',    -- 临时注入的规则
    edited_items JSON DEFAULT '{}',      -- 临时编辑的项 {itemId: newContent}
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id),
    UNIQUE(novel_id, chapter_num)
);
```

***

## 7. 后端改造优先级

### 7.1 Phase 0 — 编排闭环（P0，必须先做）

| 序号             | 任务                 | 状态      |
| -------------- | ------------------ | ------- |
| BE-ORCH-01\~05 | 编排闭环 5 项（见 §4.1-A） | ❌ 全部待实现 |

### 7.2 Phase 1 — 透明化 + 文件树（P0）

| 序号         | 任务                                                      | 状态 |
| ---------- | ------------------------------------------------------- | -- |
| BE-CTX-01  | `GET/PUT /api/v1/writing/{novelId}/chapter/{n}/context` | ❌  |
| BE-CTX-02  | `POST/GET /api/v1/writing/{novelId}/context/snapshots`  | ❌  |
| BE-CTX-03  | 抽取 `engine/context/builder.py` 独立上下文模块                  | ❌  |
| BE-FILE-01 | `GET /api/v1/writing/{novelId}/files/tree`              | ❌  |
| BE-FILE-02 | `POST/PUT/DELETE /api/v1/writing/{novelId}/files/{id}`  | ❌  |
| BE-FILE-03 | `POST /api/v1/writing/{novelId}/files/{id}/move`        | ❌  |

### 7.3 Phase 2 — 基础设施（P1）

| 序号          | 任务                                               | 状态 |
| ----------- | ------------------------------------------------ | -- |
| BE-INFRA-01 | `CRUD /api/v1/settings/skills` (v2)              | ❌  |
| BE-INFRA-02 | `POST /api/v1/settings/skills/{id}/preview`      | ❌  |
| BE-INFRA-03 | `CRUD /api/v1/subculture-library`                | ❌  |
| BE-INFRA-04 | `POST /api/v1/subculture-library/extract`        | ❌  |
| BE-INFRA-05 | `GET /api/v1/settings/index/status`              | ❌  |
| BE-INFRA-06 | `GET /api/v1/writing/{novelId}/suggestions`      | ❌  |
| BE-INFRA-07 | `POST /api/v1/settings/agents/{id}/test` 接真实 LLM | ❌  |

***

## 8. 验收标准

### 8.1 铁律门禁（每个面板必须通过）

- [ ] **AC-IRON-01** 每个 UI 面板接真实后端 API，无 mock 数据（grep 确认无 `mock`/`sleep`/`假数据`）
- [ ] **AC-IRON-02** 每个按钮点击有真实功能响应，无"敬请期待"/"P2 再实现"占位
- [ ] **AC-IRON-03** 每个 ModeTab 切换有实际面板变化，无空标签
- [ ] **AC-IRON-04** 编排闭环端到端可运行：用户指令 → AI 拆解 → DAG 执行 → SSE 反馈 → 结果展示

### 8.2 P0 — 工作范式 + 编排 + 透明化

- [ ] **AC-P0-01** Chat 模式：输入指令 → 调用 Agent → 返回 diff → 接受/拒绝（接 task/chat 真实 API）
- [ ] **AC-P0-02** Builder 模式：创建任务列表 → 提交执行 → SSE 流式进度 → 结果展示（接 task/builder/run 真实 API，非 sleep mock）
- [ ] **AC-P0-03** 智能拆解：输入自然语言指令 → 调用 task/plan → 返回任务 DAG（接真实 task\_planner，非关键词 mock）
- [ ] **AC-P0-04** Agent Builder：创建/编辑 Agent → 保存 → 测试运行（接真实 LLM，非 alert mock）
- [ ] **AC-P0-05** 主区域多标签：同时打开 ≥2 个文档/视图
- [ ] **AC-P0-06** 主区域视图切换：编辑/关系图/数据表/管线，每个视图都是完整实现（关系图非占位）
- [ ] **AC-P0-07** 编辑器 @agent /skill 召唤 → 返回行内 diff
- [ ] **AC-P0-08** Diff 内联展示在编辑器正文（非仅卡片）
- [ ] **AC-P0-09** 全局 Inspector：锁定/权重/移除/注入/编辑/快照（接 context API）
- [ ] **AC-P0-10** 章节级透明化：打开章节 → Inspector 展示四层上下文 + 角色 + 规则 + 维度 + 完整 Prompt
- [ ] **AC-P0-11** 文件树：接真实 files/tree API，支持嵌套文件夹、阶段/分类/维度文件夹类型
- [ ] **AC-P0-12** 文件树：拖拽改归属、多标签、右键菜单（接真实 files API）

### 8.3 P0.5 — 展示层

- [ ] **AC-P0.5-01** 关系图视图在主区域全尺寸渲染（≥600px），节点可点击（复用 views/GraphView\.vue）
- [ ] **AC-P0.5-02** BottomPanel 终端可交互（xterm.js，非 mock）
- [ ] **AC-P0.5-03** 面板拖拽调整宽度 + 折叠/展开

### 8.4 P1 — 基础设施

- [ ] **AC-P1-01** Skill 管理接真实 skills API，支持预览渲染后 Prompt
- [ ] **AC-P1-02** 亚文化库独立页面，术语/梗/风格/参考作品 CRUD
- [ ] **AC-P1-03** 索引面板显示真实覆盖率（基于 ChromaDB）
- [ ] **AC-P1-04** AI 主动建议在 StatusBar 显示（伏笔/角色/世界观/词频）

### 8.5 非功能

- [ ] **AC-N-01** `npm run build` 通过，0 error
- [ ] **AC-N-02** `npx vue-tsc --noEmit` 0 error
- [ ] **AC-N-03** E2E 测试通过
- [ ] **AC-N-04** Chat 响应 ≤ 3s（首 diff）
- [ ] **AC-N-05** 多标签切换 ≤ 100ms
- [ ] **AC-N-06** grep 确认前端无 `mock`/`sleep`/`TODO`/`占位` 残留（注释除外）

***

## 9. 依赖关系

```
Phase 0: 后端编排闭环 (BE-ORCH-01~05)
    ↓
Phase 1: 前端编排接真实 (FE-ORCH-01~03) + 后端透明化/文件树 (BE-CTX/BE-FILE)
    ↓
Phase 2: 前端透明化 (全局+章节级) + 文件树 + 布局骨架
    ↓
Phase 3: 主区域多视图 (关系图迁移) + 行内 Diff + Agent Builder 测试
    ↓
Phase 4: 后端基础设施 (BE-INFRA) + 前端 Skill/亚文化库/索引/建议接真实
    ↓
Phase 5: 规则分层 + 管线深度 + 终端
```

***

## 10. 风险

| 风险                    | 等级           | 缓解                                                                        |
| --------------------- | ------------ | ------------------------------------------------------------------------- |
| 后端编排闭环工作量大（5 项 + 执行器） | **CRITICAL** | 先做最小闭环：task/plan + task/builder/run + 执行器，agent\_router 接 LLM 可延后         |
| 透明化需抽取 context 独立模块   | HIGH         | 复用 chapter\_writing\_nodes.context\_node 逻辑，抽取为 engine/context/builder.py |
| 文件树新表 + API           | MEDIUM       | 复用现有 novels/chapters/documents 表，file\_tree 作为组织层                         |
| 关系图迁移到 workbench      | MEDIUM       | views/GraphView\.vue 已完整实现，直接迁移                                           |
| 终端 xterm.js 集成        | LOW          | 可用 iframe 嵌入或 xterm.js，P0.5                                               |
| 前端去 mock 工作量大         | HIGH         | 分 Phase 逐步去 mock，每个 Phase 完成后 grep 验证                                     |

***

## 11. 变更记录

| 日期         | 版本    | 变更                                                                                | 作者             |
| ---------- | ----- | --------------------------------------------------------------------------------- | -------------- |
| 2026-06-25 | 0.4.0 | 合并 v0.2.1 功能 + v0.3.0 布局；文件树升 P0 左侧；恢复 ContextInspector 双层透明化；新增编排闭环 P0；铁律禁止占位 UI | AI Spec-Writer |

