# Design — 工作台最终整合

> **关联 Proposal**: [proposal.md](./proposal.md)
> **创建**: 2026-06-25

---

## D1. 后端主循环对齐

### 问题

后端程序主循环是否对齐了 Trae 的规则→Skill→Agent 引用→结果入库的范式？

### 分析结果

80% 对齐。核心链路已跑通，3 个断点需要补。

### Trae vs ShuXia 主循环对照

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

### 环节对齐明细

| 环节 | Trae | ShuXia 实现 | 文件 |
|------|------|------------|------|
| 指令入口 | 对话框/Builder | `task_planner` → `task_executor` SSE | task_planner.py, task_executor.py |
| Agent 路由 | 内置 agent 列表 | `agent_router.route_agent_call()` 从 agents 表加载 | agent_router.py |
| Rule 加载 | `.trae/rules/` | rules 表 + agent_rules 关联已建表，**task_chat 未读取** | writing.sql |
| Skill 加载 | skills 目录 | skills 表 + agent_skills 关联，task_chat 读取 OK | task_chat.py |
| 上下文组装 | 文件内代码 | context/builder.py T0-T3 四层洋葱 | builder.py |
| LLM 调用 | openai SDK | llm_client.chat() 统一入口 + SSE 流式 | task_chat.py |
| LangGraph 管线 | 无 | chapter_writing_graph 11 节点 + plot_design_graph | chapter_writing_nodes.py |
| 六维审查 | 无 | 宪法/术语/角色/剧情/文风/结构 | (Trae 无此能力) |
| 结果入库 | 内存 | chapter_drafts + beat_sheets + chapter_reviews + foreshadows + task_history | sync_node |

### 三个断点

**断点 1: Rule 注入缺失** — task_chat.py

`task_chat.run_task_chat()` 加载 agent + skill，但 `agent_rules` 关联表完全不查。`rules` 表四级 scope 未被任何执行路径引用。

**断点 2: LangGraph 节点硬编码 prompt** — chapter_writing_nodes.py

11 个节点的 system prompt 全部硬编码在代码中，不从 skills 表动态加载。AgentBuilder 创建的自定义 prompt 模板对写作管线不生效。

**断点 3: 无统一 orchestrator API**

当前是两个独立路径：
- **路径 A**: `task_planner → task_executor → task_chat`（Chat/Builder 模式）
- **路径 B**: `chapter_writing_graph`（LangGraph 章级写作）

两个路径互不调用。`/task/plan` 只拆解不执行，`/task/builder/run` 只执行不关联章级入库。

---

## D2. 一条指令驱动全流程 — 目标架构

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

### 方案对比

| 方案 | 优点 | 缺点 | 选择 |
|------|------|------|------|
| A: condition dispatch | 简单，一个 POST /execute 入口 | 需要用户指定 mode | 混合 |
| B: LLM intent routing | 完全自动，无需 mode 参数 | 多一次 LLM 调用 | 备选 |
| C: 合并 B 到 A | 默认 auto 走 LLM 路由，可 override | — | **选中** |

---

## D3. 双模式切换

| 模式 | 触发 | 行为 |
|------|------|------|
| 专业写作模式 | 用户在编辑器中手动撰写 | AI 辅助：@agent 召唤 → 内联 Diff → 接受/拒绝 |
| 全自动化模式 | 用户发送完整 NL 指令 | 后端全流程自动：规划 → 执行 → 审查 → 入库 |

双模式共享同一套 agent/skill/rule 基础设施，通过前端 UI 切换触发不同后端路径。

---

## D4. EditorView Diff 渲染方案

| 方案 | 描述 | 改动量 | 风险 | 选择 |
|------|------|--------|------|------|
| A: 下方 diff 面板 | 保留 textarea，diff 结果在下方面板用对比视图展示 | 小 | 低 | **当前选中** |
| B: contenteditable 内联 | textarea → contenteditable div，段落级渲染 | 中 | 中 | 延后 v0.5 |

---

## 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| EditorView textarea → contenteditable 迁移 | MEDIUM | 先做 Diff 面板（方案A），contenteditable 延后 |
| useInlineAI ponytail mock → 真实 API | LOW | inline-edit API 已存在，直接替换 |
| 页面清理遗漏 | LOW | `grep -r "deprecated"` 验证 |
