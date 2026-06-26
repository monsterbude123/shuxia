# Proposal — 工作台最终整合：ADV UI + Unified 后端驱动

> **创建**: 2026-06-25 | **状态**: draft
> **关联**:
>   - [04-02-ide-workbench-ai-transparency-adv](../../../docs/specs/04-02-ide-workbench-ai-transparency-adv/spec.md) — UI/UX 参考（Trae 布局，已完成）
>   - [04-03-ide-workbench-trae-unified](../../../docs/specs/04-03-ide-workbench-trae-unified/spec.md) — 后端驱动 + 功能范式（spec 已完成，85% 代码已实现）
> **变更性质**: 差距分析 + 收尾计划，不是新功能

---

## Why — 为什么做

04-02 交付了完整的 Trae IDE 布局（已完成验收），04-03 定义了后端驱动的功能范式（BDD spec 已完成，大部分 API 和前端组件已实现）。`WorkbenchLayoutUnified.vue` 已经将两者桥接——以 04-02 的 Trae 布局为视觉外壳，以 04-03 的后端 API 为数据驱动。

现在需要的是：**确认已整合的部分，找出剩余差距，收敛到最终交付状态**。

## What — 现状与差距

### 已整合（无需改动）

布局结构、20 个后端 API 端点、11 个前端核心组件全部已实现并接真实数据。详细清单见 [04-03 checklist](../../../docs/specs/04-03-ide-workbench-trae-unified/checklist.md)。

### 从 04-02 剔除的 UI/UX（不再保留）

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

### 剩余差距

**P0 — 编辑器行内 Diff（最核心缺口）**

`EditorView.vue` 有 `@agent` / `/skill` 召唤和 `useInlineAI` composable，但 Diff 结果是卡片模式（TaskPanelChat 的 DiffSuggestion 卡片），而非编辑器正文内联展示。

04-03 要求 DiffSuggestion 内联在编辑器正文（非仅卡片）— 绿色新增/红色删除/黄色修改 + 段落作者标记 + 流式输出实时插入。

**P1 — 页面清理**

- `/workbench-trae` → 标记 deprecated，路由重定向到 Unified
- 旧版工作台重定向路由清理
- 独立设置页面标记（已嵌入 Unified）：`/settings/rules`、`/settings/skills`

**P1 — AgentBuilder 测试运行验证**

确认 `AgentBuilder.vue` 测试运行按钮已接 `POST /agents/{id}/test` API（非 mock alert）。

**P2 — ModeTabs 完整功能验证**

7 个 ModeTab 面板切换功能验收，详见 tasks.md MODE-01。

**后端 — 三个关键断点**（详见 design.md §D1-D3）

1. Rule 注入缺失 — `task_chat.py` 未从 `agent_rules` 表加载规则
2. LangGraph 节点硬编码 prompt — 11 个节点不从 skills 表动态加载
3. 无统一 orchestrator API — task 和 writing 两条路径互不调用

## Capabilities

| 能力 | 规格 | 优先级 |
|------|------|--------|
| 编辑器行内 Diff | [specs/workbench-integration/spec.md](specs/workbench-integration/spec.md) | P0 |
| 页面清理与路由收敛 | 同上 | P1 |
| StatusBar 写作工具语义化 | 同上 | P1 |
| 后端 Rule 注入 | 同上 | P1 |
| LangGraph 节点动态 prompt | 同上 | P1 |
| UnifiedOrchestrator 统一入口 | 同上 | P1 |
| 编排闭环端到端 | 同上 | P1 |
| ModeTabs 全验收 | 同上 | P2 |
| ContextInspector 功能完整 | 同上 | P2 |
| 文件树 CRUD 完整 | 同上 | P2 |
| AgentBuilder 测试运行 | 同上 | P1 |
| 文档同步 | 同上 | P1 |

## Non-Goals

- 不新增后端 CRUD API（全部已实现）
- 新增 1 个 orchestrator 统一入口（BE-FIX-03），不在此之外增加 API
- 不改变布局结构（Unified 布局已是最终形态）
- 不新增 ModeTabs
- 不做 Monaco Editor 集成（v0.4 限 contenteditable）
- 不做 Agent 间自动互调（v0.4 限 Builder DAG）
- 不引入新的外部依赖

## 里程碑

| 里程碑 | 内容 | 验收 |
|--------|------|------|
| M1 | P0: 编辑器内联 Diff | 选中文本 → @agent → 内联 Diff → 接受/拒绝 |
| M2 | P1+P2: 前端收尾 0 mock | `vue-tsc --noEmit` + `npm run build` 0 error |
| M3 | Phase 3: 一条指令驱动全流程 | `POST /execute "写第7章"` → 入库 |
