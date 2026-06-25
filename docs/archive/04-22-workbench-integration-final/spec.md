# Spec — 工作台最终整合：ADV UI + Unified 后端驱动

> **版本**: 0.1.0
> **状态**: draft
> **创建**: 2026-06-25
> **关联**:
>   - [04-02-ide-workbench-ai-transparency-adv](../04-02-ide-workbench-ai-transparency-adv/spec.md) — UI/UX 参考（Trae 布局，已完成）
>   - [04-03-ide-workbench-trae-unified](../04-03-ide-workbench-trae-unified/spec.md) — 后端驱动 + 功能范式（spec 已完成，85% 代码已实现）
> **变更性质**: 差距分析 + 收尾计划，不是新功能

---

## 0. 整合动机

04-02 交付了完整的 Trae IDE 布局（已完成验收），04-03 定义了后端驱动的功能范式（BDD spec 已完成，大部分 API 和前端组件已实现）。`WorkbenchLayoutUnified.vue` 已经将两者桥接——以 04-02 的 Trae 布局为视觉外壳，以 04-03 的后端 API 为数据驱动。

现在需要的是：**确认已整合的部分，找出剩余差距，收敛到最终交付状态**。

---

UI/UX 参考：

```
┌──────────────────────────────────────────────────────────────────────┐
│ TitleBar (36px): ⊞ 书侠 · 项目名 │ [实时跟随][智能体][编辑器][文本编辑][文档][设置][终端] │ [⚡模型▾] [─][□][✕] │
├────────┬────────────────────────────────┬────────────────────────────┤
│TaskPanel│ 中心区域                        │ 右侧切换面板 (260px)        │
│(260px) │  ┌─AgentChat (320px)──────┐   │ ┌切换: [📁文件][🔍检查器][🛠Skills]│
│        │  │ [💬Chat][📋Builder]    │   │ │                            │
│+新任务  │  │                        │   │ │ 📁 文件树模式:              │
│        │  │ 思考过程(可折叠)         │   │ │  ├ 亚文化库入口                  │
│●进行中  │  │ 引用(可点击跳转)         │   │ │  ├ 世界观文件夹                   │
│✓完成    │  │ 对话流                  │   │ │  ├ 角色文件夹                │
│○等待    │  │                        │   │ │  ├  构思阶段             │
│✗失败    │  │ 输入 @agent /skill     │   │ │  └   大纲阶段            │
│        │                                │ │      分卷分章            │
│        │                                │ │      章节正文            │
│        │  └─────────────────────────┘   │ │                            │
│        │                                 │ │ 🔍 检查器模式(打开章节自动切):  │
│        │  ┌─Editor──────────────────┐   │ │  ▼ T0 硬约束 (3)[锁][删]     │
│        │  │ TabBar: 第3章×│关系图×   │   │ │  ▼ T1 触发角色 (2)           │
│        │  │ 工具栏: 预览/MD切换      │   │ │  ▼ T2 语义检索 (4)           │
│        │  │                         │   │ │  ▼ T3 本章伏笔 (1)           │
│        │  │ ┌─编辑器正文───────────┐ │   │ │  ▼ 角色权重 (滑条)            │
│        │  │ │                     │ │   │ │  ▼ 命中规则 (可编辑)          │
│        │  │ │ @agent召唤 → 内联Diff│ │   │ │  ▼ 维度标签                  │
│        │  │ │ +绿色/-红色/~黄色    │ │   │ │  📋 完整Prompt [复制]        │
│        │  │ │ [接受][拒绝]逐条操作  │ │   │ │  [💾快照][▶重新生成]         │
│        │  │ └─────────────────────┘ │   │ │                            │
│        │  └─────────────────────────┘   │ │ 🛠 Skills模式:               │
│        │                                 │ │  提示词模板列表+编辑+预览      │
├────────┴────────────────────────────────┴────────────────────────────┤
│ BottomPanel (可折叠): [输出][终端][管线][问题]                          │
├──────────────────────────────────────────────────────────────────────┤
│ StatusBar (24px): 📖 第3章 │ 💡3条建议 │ 🔍审查通过 │ ··· 5,200字 │ 编辑器  │
└──────────────────────────────────────────────────────────────────────┘

---

## 1. 已整合状态（无需改动）

布局结构、20 个后端 API 端点、11 个前端核心组件全部已实现并接真实数据。详细清单见 [04-03 checklist](../04-03-ide-workbench-trae-unified/checklist.md)。

---

## 1.4 后端主循环对齐 Trae（核心能力）

> pony​​tail-YAGNI: 本节是架构分析，实施完成后合并到 [engine.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/engine.md) 或独立 design.md。

> **问题**：后端程序主循环是否对齐了 Trae 的规则→Skill→Agent 引用→结果入库的范式？
> **答案**：80% 对齐。核心链路已跑通，3 个断点需要补。

### 1.4.1 Trae vs ShuXia 主循环对照

```
Trae IDE (代码助手):                          ShuXia (小说写作引擎):

User "帮我重构这个模块"                       User "以严峰视角推进第7章伏笔回收"
   ↓                                             ↓
Context 组装:                                  Context 组装:
 ├─ Rules (.trae/rules/ 目录)                  ├─ Rules (rules 表 + agent_rules 关联)
 ├─ Skills (skills 目录)                       ├─ Skills (skills 表 prompt_template)
 ├─ Agent (persona + tool access)               ├─ Agent (agents 表 persona + context_config)
 └─ 打开的文件内容                              └─ Novel context (taboos + style + characters + chapters)
   ↓                                             ↓
LLM Prompt = system + rules + skills           LLM Prompt = persona + skill template + novel_context
   ↓                                             ↓
Structured Result:                             Structured 入库:
 └─ code diff (inline)                          ├─ chapter_drafts (章节正文)
                                                 ├─ beat_sheets (节拍规划)
                                                 ├─ chapter_reviews (六维审查)
                                                 ├─ foreshadows (伏笔状态更新)
                                                 └─ task_history (任务历史 + token_usage)
```

### 1.4.2 环节对齐明细表

| 环节 | Trae | ShuXia 实现 | 文件 |
|------|------|------------|------|
| 指令入口 | 对话框/Builder | `task_planner.analyze_and_plan()` → `task_executor.execute_dag()` SSE | [task_planner.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/task_planner.py), [task_executor.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/task_executor.py) |
| Agent 路由 | 内置 agent 列表 | `agent_router.route_agent_call()` 从 agents 表加载 | [agent_router.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/agent_router.py) |
| Rule 加载 | `.trae/rules/` 目录 | `rules` 表 + `agent_rules` 关联已建表，**task_chat 未读取** | [writing.sql](file:///d:/workspace/ai-dev/shuxia/backend/infrastructure/persistence/schema/writing.sql#L233-L292) |
| Skill 加载 | skills 目录 | `skills` 表 + `agent_skills` 关联，task_chat 读取 OK | [task_chat.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/task_chat.py#L51-L57) |
| 上下文组装 | 文件内代码 | `context/builder.py` T0-T3 四层洋葱 | [builder.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/context/builder.py) |
| LLM 调用 | openai SDK | `llm_client.chat()` 统一入口 + SSE 流式 | [task_chat.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/task_chat.py#L245-L301) |
| LangGraph 管线 | 无 | `chapter_writing_graph` 11 节点 + `plot_design_graph` | [chapter_writing_nodes.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/graph/chapter_writing_nodes.py) |
| 六维审查 | 无 | 宪法/术语/角色/剧情/文风/结构 | ✅ (Trae 无此能力) |
| 结果入库 | 内存 | `chapter_drafts` + `beat_sheets` + `chapter_reviews` + `foreshadows` + `task_history` | [sync_node](file:///d:/workspace/ai-dev/shuxia/backend/engine/graph/chapter_writing_nodes.py#L526-L611) |

### 1.4.3 结构化入库能力现状

| 书侠特有维度 | 入库路径 | 状态 |
|-------------|---------|------|
| 亚文化多维度解析 | `validation_service.py` 五维评分（独立功能，未接入主循环） | ⚠️ 独立 |
| 角色设计 | `novels.characters` JSON 字段 + `documents` 表 | ✅ 多表分散 |
| 剧情编排 | `chapter_writing_graph` → `beat_sheets` + `plot_design_graph` | ✅ |
| 任务结果格式化入库 | `task_history.result` JSON + SSE 流 + token_usage | ✅ |
| 文风约定 | `novels.style_convention` JSON | ✅ |
| 宪法规约 (taboos) | `novels.taboos` JSON → 注入 T0 上下文 | ✅ |

### 1.4.4 三个关键断点

**断点 1: Rule 注入缺失** — [task_chat.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/task_chat.py#L226-L228)

`task_chat.run_task_chat()` 加载 agent + skill，但 `agent_rules` 关联表完全不查。`rules` 表四级 scope 未被任何执行路径引用。

```python
# 当前: 构建 system_prompt 时只含 persona + skill template
system_prompt = _build_system_prompt(agent, skill)

# 缺失: 应追加 agent 关联的 rules
# rules = await _load_agent_rules(agent_id, novel_id, db)
# system_prompt += "\n---\n## 适用规则\n" + "\n".join(rules)
```

**断点 2: LangGraph 节点硬编码 prompt** — [chapter_writing_nodes.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/graph/chapter_writing_nodes.py)

11 个节点的 system prompt（`_VOICE_SYSTEM`、`_BEAT_SYSTEM`、`_PROSE_SYSTEM` 等）全部硬编码在代码中，不从 skills 表动态加载。AgentBuilder 创建的自定义 prompt 模板对写作管线不生效。

**断点 3: 无统一 orchestrator API**

当前是两个独立路径：
- **路径 A**: `task_planner → task_executor → task_chat`（Chat/Builder 模式）
- **路径 B**: `chapter_writing_graph`（LangGraph 章级写作）

两个路径互不调用。用户无法发送一条 NL 指令后，系统自动判断走 A (task 执行)、走 B (章级写作) 或 A→B (先规划再写)。`/task/plan` 只拆解不执行，`/task/builder/run` 只执行不关联章级入库。

### 1.4.5 "一条指令驱动全流程" 目标架构

```
User: "以严峰视角推进第7章，回收伏笔#3，确保符合亚文化包规则"
   ↓
UnifiedOrchestrator (新增)
   ├─ 1. task_planner.analyze_and_plan() → 拆解为 DAG
   ├─ 2. task_executor.execute_dag() → 并行执行节点
   │    └─ 每个节点: 加载 agent + skills + rules → LLM → 结果
   ├─ 3. chapter_writing_graph (可选，章节生成为节点之一)
   ├─ 4. 六维审查
   ├─ 5. 结构化入库: 章节 + 节拍 + 审查 + 伏笔 + task_history
   └─ 6. SSE 流式推送到前端
```

### 1.4.6 双模式切换

| 模式 | 触发 | 行为 |
|------|------|------|
| 专业写作模式 | 用户在编辑器中手动撰写 | AI 辅助：@agent 召唤 → 内联 Diff → 接受/拒绝 |
| 全自动化模式 | 用户发送完整 NL 指令 | 后端全流程自动：规划 → 执行 → 审查 → 入库 |

双模式共享同一套 agent/skill/rule 基础设施，通过前端 UI 切换触发不同后端路径。

---

## 2. 剩余差距

### 2.0 从 04-02 剔除的 UI/UX（不再保留）

> **原则**：04-02 复刻的是 Trae IDE（代码 IDE），不是写作工具。以下元素已/应从书侠工作台移除。

| 04-02 元素 | 分类 | 处理 | 原因 |
|-----------|------|------|------|
| ModeTab: 浏览器 | 已移除 | Unified 已去 | 不需要内嵌浏览器 |
| ModeTab: MCP | 已移除 | Unified 已去 | 不做 MCP 顶级入口 |
| ModeTab: Claude Code | 已移除 | Unified 已去 | Trae 特有 |
| BottomPanel: 调试控制台 | 已移除 | Unified 已去 | 代码 IDE 专有 |
| BottomPanel: Claude Code | 已移除 | Unified 已去 | Trae 特有 |
| BottomPanel: 书签 | 已移除 | Unified 已去 | 小说创作不需要 |
| StatusBar: Git 分支 `⎇ main` | **需移除** | 替换为项目/章节信息 | 写作工具不管理 Git |
| StatusBar: 错误/警告计数 `✕0 ⚠0` | **需移除** | 替换为 AI 建议/审查计数 | 编译错误计数无意义 |
| StatusBar: 编码 `UTF-8` | **需移除** | 移除 | 不展示编码信息 |
| StatusBar: 语言 `Markdown` | **需移除** | 替换为当前视图名称 | "Markdown" 对写作者无意义 |
| ModeTab: 代码 `💻` | **待精简** | 保留但降级为"文本编辑" | 仅用于配置文件/脚本，非 IDE 代码编辑 |
| 面包屑导航 `.trae > rules > ...` | 已移除 | Unified 未采用 | 代码 IDE 目录导航模式 |

**StatusBar 替换方案**（写作工具语义）：
```
当前: ⎇ main | ✕0 | ⚠0 ······ 字数 | UTF-8 | Markdown
改为: 📖 第3章 | 💡3条建议 | 🔍审查通过 ······ 5,200字 | 编辑器
```

### 2.1 P0 — 编辑器行内 Diff（最核心缺口）

**现状**：`EditorView.vue` 有 `@agent` / `/skill` 召唤和 `useInlineAI` composable，但 Diff 结果是卡片模式（TaskPanelChat 的 DiffSuggestion 卡片），而非编辑器正文内联展示。

**04-03 要求**（§4.1-E）：
> DiffSuggestion 内联在编辑器正文（非仅卡片）— 绿色新增/红色删除/黄色修改 + 段落作者标记 + 流式输出实时插入

**需要的改动**：
- `EditorView.vue` 集成 Diff 内联渲染（修改 textarea → contenteditable 或 Monaco 差分视图）
- `DiffSuggestion.vue` 从卡片模式适配为内联模式
- `useInlineAI.ts` 去 ponytail mock → 接真实 inline-edit API（已存在）

### 2.2 P1 — 页面清理 (FE-DEEP-03)

**需要标记为 deprecated 的页面**（已在 Unified 中实现对应功能）：
- `/workbench-trae` → 标记，保留路由到 Unified 重定向
- 旧版工作台重定向路由
- 独立设置页面 `/settings/rules` / `/settings/skills` → 标记（已嵌入 Unified）

**需要确认保留**：
- `/subculture-library` — 已确认保留
- `/packages/:id/docs/:docId` — 已确认保留

### 2.3 P1 — AgentBuilder 测试运行验证

`AgentBuilder.vue` 测试运行按钮需确认已接 `POST /agents/{id}/test` API（非 mock alert）。

### 2.4 P2 — ModeTabs 完整功能验证

7 个 ModeTab 功能验证，详见 [tasks.md MODE-01](./tasks.md#L125-L132)。

### 2.5 ~~协作编辑完善~~（已移入 tasks.md EDIT-01 方案B，此处不再重复）

---

## 3. 非目标

- 不新增后端 CRUD API（全部已实现）
- 新增 1 个 orchestrator 统一入口（BE-FIX-03），不在此之外增加 API
- 不改变布局结构（Unified 布局已是最终形态）
- 不新增 ModeTabs
- 不做 Monaco Editor 集成（v0.4 限 contenteditable）
- 不做 Agent 间自动互调（v0.4 限 Builder DAG）
- 不引入新的外部依赖

---

## 4. 验收标准

### 4.1 铁律门禁

- [ ] **AC-IRON-01** `grep -ri "mock\|sleep\|TODO\|占位\|敬请期待" frontend/src/` 返回空（注释除外）
- [ ] **AC-IRON-02** 每个 ModeTab 点击有实际面板切换
- [ ] **AC-IRON-03** 每个按钮有真实功能（非 alert mock）
- [ ] **AC-IRON-04** `vue-tsc --noEmit` 0 error
- [ ] **AC-IRON-05** `npm run build` 0 error

### 4.2 P0 — 编辑器 Diff 内联

- [ ] **AC-EDIT-01** 选中文本 → @agent 召唤 → Diff 内联展示在编辑器正文（非卡片）
- [ ] **AC-EDIT-02** 新增行绿色背景 / 删除行红色背景+删除线 / 修改行黄色背景
- [ ] **AC-EDIT-03** 接受/拒绝单条 Diff，逐条应用
- [ ] **AC-EDIT-04** 流式输出实时插入编辑器（接 SSE）
- [ ] **AC-EDIT-05** 段落级作者标记（用户写的 vs AI 生成的）

### 4.3 P1 — 页面清理

- [ ] **AC-CLEAN-01** `/workbench-trae` 页面顶部含 `<!-- deprecated: v0.4 统一工作台完成后移除 -->`
- [ ] **AC-CLEAN-02** `/settings/rules` 和 `/settings/skills` 含 deprecated 注释
- [ ] **AC-CLEAN-03** `/subculture-library` 和 `/packages/:id/docs/:docId` 未标记（正常保留）

### 4.4 P2 — 功能完整

- [ ] **AC-FULL-01** 7 个 ModeTab 全部可切换，面板可见性正确
- [ ] **AC-FULL-02** AgentBuilder 测试运行接真实 LLM
- [ ] **AC-FULL-03** ContextInspector 锁定/权重/移除/注入/快照全部可用
- [ ] **AC-FULL-04** 文件树 CRUD + 拖拽移动 + 右键菜单可用
- [ ] **AC-FULL-05** 编排闭环端到端：指令 → task/plan → DAG → 执行 → 结果

---

## 5. 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| EditorView textarea → contenteditable 迁移 | MEDIUM | 先做 Diff 内联（P0），contenteditable 延后评估 |
| useInlineAI ponytail mock → 真实 API | LOW | inline-edit API 已存在，直接替换 |
| 页面清理遗漏 | LOW | `grep -r "deprecated"` 验证 |

---

## 6. 变更记录

| 日期 | 版本 | 变更 | 作者 |
|------|------|------|------|
| 2026-06-25 | 0.1.0 | 初始：差距分析与收尾计划，基于逐文件代码审查 | AI Analyst |
| 2026-06-25 | 0.2.0 | 新增 §1.4 后端主循环对齐分析 + Phase 3 断点修复任务 | AI Analyst |
| 2026-06-25 | 0.3.0 | ponytail 审查：压缩已完成清单(53→3行)、删除重复§2.5、移除删除线、YAGNI注释 | AI Analyst |
