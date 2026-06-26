# Design — 工作台 11 个 UI/UX 顽固问题修复（Round 2）

> **关联 Proposal**: [proposal.md](proposal.md)
> **关联 Plan**: [specs/bug-fixes/workbench-round2-plan.md](specs/bug-fixes/workbench-round2-plan.md)
> **创建**: 2026-06-26 | **状态**: draft
> **范围**: W01-W11，1 PR 全量，按 M1→M2→M3 依赖顺序实施

---

## 设计概览

```
Round 2 修复 11 项问题，按依赖链分 3 层：

M1 前置依赖（后端）
  ├─ D1: 后端 WS 端点 → W04 终端功能
  └─ D2: 模型配置 API 补全 → W05 模型配置页

M2 前端视图层
  ├─ D3: 面板折叠抽象 → W08 面板折叠
  ├─ D5: DocBrowser 三栏 → W03 文档tab
  ├─ D6: switchMode 矩阵简化 → W01/W02/W10 tab/布局
  └─ D7: 提交分组策略 → 7 commits 原子拆分

M3 集成与收尾
  ├─ D4: 终端降级策略 → W04 WS接入
  ├─ D8: ModeTabs 死代码清理 → W01 代码tab删除
  └─ W06/W07/W09/W11 其余修复
```

---

## 决策点

### D1: 后端终端 WS 实现方案

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| A — pty 伪终端 | 使用 `pty` 库（Linux/macOS）或 `winpty`（Windows）创建真正的伪终端，透传 shell IO | 真 shell 体验，支持交互式命令（vim/top/ssh） | Windows 需额外 winpty 依赖，跨平台兼容性差；pty 生命周期管理复杂 | 中 — winpty 在 Windows CI 环境可能不可用 |
| B — subprocess 管线 | 每次命令通过 `subprocess.Popen` 执行，stdout/stderr 管线传到 WS | 跨平台一致（Python 内置），无额外依赖 | 非交互式，每次命令启动新进程（无状态 shell 会话），不支持 `cd` 持久化 | 低 |
| **[选C] — WebSocket 透传** | FastAPI WebSocket endpoint + `asyncio.create_subprocess_shell` 持久会话。连接时创建一个 shell 进程，WS 消息双向透传 stdin/stdout | 跨平台（asyncio 内置），简洁可靠；持久 shell 会话支持 `cd`/环境变量保持；与 FastAPI 天然集成 | 非真 tty（不支持全屏 TUI 如 vim/top），但终端面板以命令执行为主，够用 | 低 — 与现有 FastAPI 架构一致，无额外依赖 |

**选择理由**：

1. **够用原则**：工作台终端面板主要用于 `ls`、`cat`、`git status`、`pytest` 等命令执行，不需要全屏 TUI。方案 C 的持久 shell 已覆盖 95% 场景。
2. **零额外依赖**：`asyncio.create_subprocess_shell` 是 Python 标准库，无需 `pty`/`winpty` 跨平台兼容处理。
3. **与现有架构一致**：后端已是 FastAPI + WebSocket（如 Agent 对话流），新增 WS endpoint 模式一致，token 鉴权复用现有中间件。

**实现要点**：

```python
# backend/interfaces/api/v1/terminal.py
@router.websocket("/api/v1/terminal/ws")
async def terminal_ws(websocket: WebSocket, token: str = Query(...)):
    await verify_token(token)  # 复用现有鉴权
    proc = await asyncio.create_subprocess_shell(
        "cmd.exe" if os.name == "nt" else "/bin/bash",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    # 双向 relay: websocket → proc.stdin, proc.stdout → websocket
```

**风险缓解**：
- 进程超时 30min 无活动自动 kill
- 单连接单进程，WS 断开 → 进程终止
- 输出 buffer 限制 64KB，防止 OOM

---

### D2: 模型配置 UI 方案

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — 新建 ModelSettings.vue** | 新建独立路由 `/settings/models`，独立页面 `ModelSettings.vue`，5 模型卡片每卡含 provider/API Key/测试连接/设为默认 | 职责单一，与 Settings 其他页面解耦；新页面不影响现有 SettingsView；扩展性强（未来加模型只需加卡片） | 新增文件 + 路由；需补全后端 3 个 API 端点 | 低 — 独立路由零侵入现有代码 |
| B — 扩展现有 SettingsView | 在现有 Settings 路由下增加 "模型配置" tab/section，共用 SettingsView 布局 | 减少文件数，复用 SettingsView 现有布局框架 | SettingsView 现有结构未知，可能需大改；耦合现有 Settings 布局约束 | 中 — 侵入现有 SettingsView，可能引发回归 |
| C — 弹窗/抽屉式 | 不做独立页面，用 Modal/Drawer 在 TopBar 设置图标点击时弹出模型配置 | 最轻量，零路由 | 模型配置内容多（5 模型卡片 + API Key + 测试 + 默认），弹窗空间不足；无法直接 URL 访问/分享 | 高 — UX 差，5 模型卡片在弹窗中体验糟糕 |

**选择理由**：

1. **内容密度决定页面级**：5 个模型卡片 + API Key 输入 + 测试连接 + 设为默认，信息密度适合独立页面。
2. **URL 可达**：`/settings/models` 独立路由支持直接导航、书签、CommandPalette 命令。
3. **零侵入**：不修改现有 SettingsView，不引入回归风险。

**实现要点**：

- 路由：`/settings/models` → `ModelSettings.vue`
- API 契约（后端补全 3 个端点，基于现有 `writing_models.py`）：
  - `GET /api/v1/settings/models` → `[{id, name, provider, has_api_key, is_default}]`
  - `POST /api/v1/settings/models/test` → `{model_id, success, latency_ms}`
  - `PUT /api/v1/settings/models/{id}` → 更新 API Key / 默认状态
- `useModelRouter.ts` 中 `availableModels` 改从 `/api/v1/settings/models` 读取，替代现有硬编码

---

### D3: 面板折叠实现方案

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — PanelHeaderCollapse 抽象组件** | 新建 `PanelHeaderCollapse.vue`，props `{ collapsed, side, title }`，emits `toggle`。4 个面板（Left/Right/Bottom/AgentInspector）的 header 统一挂载 | 一次实现 4 面板复用；折叠逻辑集中维护；未来新面板零成本接入 | 新增 1 个组件文件 | 低 — 最小抽象，props 扁平 |
| B — 各面板内联实现 | 每个 WorkbenchXxxPanel.vue 内部各自实现折叠按钮 + v-show | 零新增文件 | 4 面板重复 4 份折叠逻辑；样式/行为不一致风险；未来修改需改 4 处 | 中 — DRY 违规，维护负担 |
| C — CSS-only 折叠 | 用 CSS `:has()` / checkbox hack 纯样式折叠，无 JS | 零 JS，性能最优 | 无法持久化折叠状态到 localStorage；动画受限；可访问性差（无 aria-expanded） | 高 — 无法满足"折叠状态持久化"需求（§5 验证清单要求 localStorage） |

**选择理由**：

1. **DRY 原则**：4 个面板都需要折叠，抽象为组件是最小可行抽象（ponytail 原则）。
2. **状态持久化**：折叠状态写入 localStorage，页面刷新后保持，方案 C 无法满足。
3. **可访问性**：`aria-expanded` + `aria-label` 内置于组件，方案 C 不具备。

**实现要点**：

```vue
<!-- frontend/src/components/common/PanelHeaderCollapse.vue -->
<template>
  <button
    class="panel-collapse-btn"
    :aria-label="collapsed ? `展开${title}` : `折叠${title}`"
    :aria-expanded="!collapsed"
    @click="$emit('toggle')"
  >
    <ChevronLeft v-if="side === 'left' && !collapsed" />
    <ChevronRight v-else-if="side === 'left' && collapsed" />
    <!-- right/bottom 同理 -->
  </button>
</template>
```

- 4 面板的 `panelVisibility` 从 5 字段扩展为 `{ task, chat, editor, right, bottom, agentInspector }`（6 字段）
- 折叠用 `v-show`（不销毁 DOM），切换不重渲染
- 状态 hoist 到 `WorkbenchLayoutUnified.vue` 顶层，通过 props 下发

---

### D4: 终端降级策略

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — WS 优先 + 本地 fallback** | 启动时尝试连接后端 WS（`ws://localhost:8000/api/v1/terminal/ws`），3s 探活：连上 → WS 模式；未连上 → 降级本地 `child_process.exec` 模式 + 顶部黄色提示 | 正常情况享受后端 WS 的持久 shell 体验；离线仍可用（兜底）；用户可见当前模式 | 两套代码路径，需维护 fallback 分支 | 低 — 降级逻辑简单（if/else），3s 超时即可判断 |
| B — 纯本地 | 始终用前端 `child_process.exec`，不依赖后端 | 零后端依赖，始终可用 | 非持久 shell（每次命令新进程），无法 `cd` 保持；Tauri/Electron 外不支持 child_process | 中 — 纯浏览器环境不可用，且丢失持久 shell 优势 |
| C — 纯 WS | 仅用后端 WS，不提供本地 fallback | 单一代码路径，维护简单 | 后端不可用时终端完全无法使用；浏览器环境不依赖 child_process | 高 — 离线场景终端白屏，用户体验差 |

**选择理由**：

1. **渐进增强**：WS 模式提供最好的体验（持久 shell），本地 fallback 保证基础可用。
2. **可见状态**：顶部黄色提示明确告知用户当前模式，避免困惑。
3. **跨环境兼容**：纯浏览器环境走 WS，Tauri/Electron 环境 WS 不可用时走本地。

**实现要点**：

```ts
// TerminalPanel.vue — 降级逻辑
const wsConnected = ref(false)
const wsProbeTimer = ref<ReturnType<typeof setTimeout>>()

onMounted(() => {
  const ws = new WebSocket(wsUrl)
  wsProbeTimer.value = setTimeout(() => {
    if (!wsConnected.value) {
      fallbackToLocalMode()  // 降级
    }
  }, 3000)
  ws.onopen = () => {
    wsConnected.value = true
    clearTimeout(wsProbeTimer.value)
  }
})
```

- 降级模式下顶部显示黄色 banner："⚠️ 终端离线（后端未连接），仅支持本地命令"
- WS 重连策略：断开后每 5s 重试，最多 3 次，仍失败保持本地模式

---

### D5: DocBrowserView 数据架构

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — 前端三栏（章节树 + 预览 + 元数据）** | 新建 `DocBrowserView.vue`，三栏布局。左侧：包→卷→章节树（复用 `PackageDetailView` 章节树组件逻辑）；中间：只读 Markdown 渲染；右侧：文档元数据（字数/创建时间/标签） | 架构清晰，三栏各司其职；章节树组件可复用现有代码；Markdown 渲染用 `markdown-it` 或 `vue-markdown`（项目已有） | 新增 1 个 Vue 文件；需从后端 API 获取文档数据 | 低 — 最小版本（树 + 预览）即可满足 W03 |
| B — 复用 PackageDetailView | 直接复用现有 `PackageDetailView`，通过 query 参数控制展示模式 | 零新增文件 | PackageDetailView 为亚文化包浏览器设计，语义不匹配；硬改模式参数会污染现有代码 | 中 — 引入回归风险，PackageDetailView 不属于 workbench 模块 |
| C — iframe Markdown 渲染 | 后端直接渲染 Markdown 为 HTML，前端用 iframe 嵌入 | 前端简单（1 个 iframe） | iframe 无法与前端状态共享（如章节点击切换）；样式隔离，无法使用项目主题 CSS；跨域问题 | 中 — 交互受限，不符合 SPA 架构 |

**选择理由**：

1. **职责匹配**：W03 需要文档浏览（章节导航 + 预览），三栏是标准方案。
2. **复用不污染**：章节树逻辑从 PackageDetailView 提取共享 composable，不修改现有组件。
3. **渐进实现**：最小版 = 章节树 + Markdown 预览，元数据栏可后续补充。

**实现要点**：

```vue
<!-- frontend/src/views/workbench/DocBrowserView.vue -->
<template>
  <div class="doc-browser">
    <aside class="doc-tree"><!-- 包→卷→章节树 --></aside>
    <main class="doc-preview"><!-- <MarkdownRenderer :content="..." /> --></main>
    <aside class="doc-meta"><!-- 字数/时间/标签 --></aside>
  </div>
</template>
```

- 左侧章节树数据源：`GET /api/v1/packages/{id}/chapters`（如现有端点存在则复用）
- 中间预览：项目已有的 Markdown 渲染组件
- 与 `WorkbenchLayoutUnified.vue` 集成：`activeMode === 'doc'` 时渲染 `<DocBrowserView />`

---

### D6: switchMode 矩阵简化策略

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — 统一矩阵改表** | 在 `WorkbenchLayoutUnified.vue:310-336` 的 `switchMode` 函数中直接修改现有矩阵表：删除 `code` 项，`editor` 模式 rightPanel 仅 inspector（关 files），`agent` 模式 rightPanel 改 AgentInspector | 改表即可（最小改动）；所有布局逻辑集中一处，易于审计 | switchMode 矩阵较大，改错可能影响已有 tab | 中 — 需 gitnexus_impact 确认 blast radius |
| B — 模式独立路由 | 每个 mode 拆成独立路由/组件（`EditorMode.vue`、`AgentMode.vue` 等），不再用 switchMode 矩阵 | 各模式完全解耦，独立维护 | 6 个 mode 需 6 个组件 + 6 个路由；大量重复代码（TopBar/BottomPanel 等共享区域）；违背现有架构（WorkbenchLayoutUnified 就是统一入口） | 高 — 过度工程，ponytail 反对 |
| C — 动态 computed 矩阵 | 矩阵用 computed 动态生成，根据 mode 和 panelVisibility 计算出 visible panels | 声明式，自动响应 panelVisibility 变化 | 引入额外的响应式复杂度；不如直接改表直观调试 | 中 — 对当前 6 个 mode 来说 overkill |

**选择理由**：

1. **最小改动原则**：直接修改现有 switchMap 表（方案 A）比整体重构（方案 B）风险低得多。
2. **现状契合**：switchMode 矩阵是现有架构的核心，改表 = 改行为，不需要改架构。
3. **审计先行**：实施前用 `gitnexus_impact("switchMode")` 列出所有调用方，确保改动仅影响预期路径。

**实现要点**：

```ts
// WorkbenchLayoutUnified.vue — switchMap 修改示意
const switchMap: Record<string, PanelConfig> = {
  follow:   { left: 'task',    center: 'follow',    right: 'inspector', bottom: 'pipeline' },
  editor:   { left: 'chat',    center: 'editor',    right: 'inspector', bottom: 'pipeline' },  // W10: files → inspector
  doc:      { left: 'task',    center: 'doc',       right: 'files',     bottom: 'pipeline' },
  agent:    { left: 'task',    center: 'agentChat', right: 'agentInspector', bottom: 'pipeline' },  // W02
  terminal: { left: 'task',    center: 'terminal',  right: 'files',     bottom: 'pipeline' },
  settings: { left: 'task',    center: 'settings',  right: 'inspector', bottom: 'pipeline' },
  // code 已删除（W01）
}
```

- modes 数组从 7 项减为 6 项（删 `code`）
- `panelVisibility` 新增 `agentInspector` 字段

---

### D7: 提交分组策略

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — 7 commits 原子拆分** | 按依赖链分 7 个 commit：C1 后端 WS+API / C2 前端基础 / C3 视图层 / C4 折叠 / C5 终端+模式 / C6 Skill入口+文档 / C7 tasks.md 勾选 | 每个 commit 独立可审、可 revert；失败可精确定位；符合 M1→M2→M3 依赖顺序 | 7 个 commit 需 7 次 CI 验证 | 低 — vscode 暂存区分批提交，CI 并行 |
| B — 单 commit | 所有更改 1 个 commit 提交 | 最快 | 不可审（11 项修复混在一起）；revert 一块全退；违背原子提交原则 | 高 — 代码审查 nightmare，单 commit 数百行 diff |
| C — 按层拆分（backend / frontend / docs） | 按代码层拆 3 个 commit | 比单 commit 略好 | 每层仍混大量无关改动（frontend commit 包含 9 项修复混在一起）；不体现依赖关系 | 中 — 半吊子拆分，审查体验仍差 |

**选择理由**：

1. **依赖链驱动**：C1 后端先行（前端依赖 WS），C2-C4 视图层依次叠加，C5 集成，C6 收尾。顺序不可逆。
2. **原子审查**：每个 commit ≤ 5 个文件变更，reviewer 可逐个理解意图。
3. **失败隔离**：如果 C3（视图层）出问题，C1/C2 已确认可工作，只需回退 C3。

**实现要点**：

```
C1: backend/interfaces/api/v1/terminal.py + backend/main.py
    + backend/interfaces/api/v1/writing_models.py（3 端点补全）
C2: frontend/src/router/index.ts + frontend/src/views/settings/ModelSettings.vue
    + frontend/src/composables/useModelRouter.ts
    + WorkbenchLayoutUnified.vue（仅 W01 del code + W06 图标）
C3: frontend/src/views/workbench/DocBrowserView.vue
    + frontend/src/components/workbench/AgentInspector.vue
    + WorkbenchLayoutUnified.vue（W02/W03/W09/W10 矩阵+视图）
    + WorkbenchBottomPanel.vue（PipelineView 统一）
C4: frontend/src/components/common/PanelHeaderCollapse.vue
    + 4 panel 文件（Left/Right/Bottom 加 collapse + WorkbenchLayoutUnified W08）
C5: TerminalPanel.vue（WS 接入 + 降级）
    + WorkbenchLayoutUnified.vue + useWorkbenchMode.ts + ExpertModeDirect.vue（W07）
C6: WorkbenchRightPanel.vue（W11 skill 入口）+ SkillManager.vue + CommandPalette.vue
    + 文档同步（4 个 .md 文件）
C7: tasks.md（W01-W11 全部 ✅）
```

每个 commit 门禁：`vue-tsc --noEmit` 0 错误 + `npm run test:unit` 全过。

---

### D8: ModeTabs 死代码清理策略

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — 删除 ModeTabs.vue** | 直接删除 `frontend/src/components/layout/ModeTabs.vue` 文件 | 彻底清理死代码；减少 codebase 体积；消除未来误用可能 | 需确认无任何 import 引用 | 低 — 该文件功能已被 `WorkbenchLayoutUnified.vue:252-260` inline modes 数组取代（第一轮已迁移） |
| B — 改 inline 保留 | ModeTabs.vue 改为仅渲染 inline modes 数组（与 WorkbenchLayoutUnified 重复），保留文件 | "万一以后需要" | 两份重复代码（DRY 违规）；仍保留死文件；未来维护者困惑 | 低 — 但代码库干净度下降 |
| C — 保留废弃标记 | ModeTabs.vue 文件头加 `<!-- @deprecated — replaced by WorkbenchLayoutUnified -->` 注释，保留文件不删 | 迁移意图文档化 | 仍保留死文件；废弃代码堆积；"临时代码永久化"反模式 | 低 — 但违背"删除死代码"原则 |

**选择理由**：

1. **已无引用**：第一轮修复（U05/U06）将 `follow`/`browser`/`mcp` tab 从 ModeTabs 移除后，WorkbenchLayoutUnified 已用 inline modes 数组替代。ModeTabs.vue 不再被任何组件 import。
2. **YAGNI**：不需要"万一以后需要"的代码。git history 可恢复。
3. **W01 本意**：W01 "代码tab多余" 不仅是删一个 mode，也包括清理承载这些多余 tab 的 ModeTabs 组件本身。

**实现要点**：

```bash
# 删除前确认零引用
grep -r "ModeTabs" frontend/src/ --include="*.vue" --include="*.ts"
# 预期：仅 ModeTabs.vue 自身匹配 → 安全删除
```

---

## 变更影响范围

| 层级 | 修改文件 | 新增文件 | 删除文件 |
|------|---------|---------|---------|
| 后端 | `backend/main.py`, `backend/interfaces/api/v1/writing_models.py` | `backend/interfaces/api/v1/terminal.py` | — |
| 前端核心 | `WorkbenchLayoutUnified.vue`, `router/index.ts`, `useWorkbenchMode.ts`, `useModelRouter.ts` | `ModelSettings.vue`, `DocBrowserView.vue`, `AgentInspector.vue`, `PanelHeaderCollapse.vue` | `ModeTabs.vue` |
| 前端面板 | `WorkbenchRightPanel.vue`, `WorkbenchBottomPanel.vue`, `WorkbenchLeftPanel.vue`, `TerminalPanel.vue` | — | — |
| 前端其他 | `ExpertModeDirect.vue`, `SkillManager.vue`, `CommandPalette.vue` | — | — |
| 文档 | 4 个 .md 文件（新建 3 + 更新 1） | — | — |

---

## 完成门禁

- [ ] 11 项 W01-W11 在 tasks.md 全部 ✅
- [ ] TypeScript 0 错误（`vue-tsc --noEmit`）
- [ ] Vite build exit 0
- [ ] 6 张 Playwright 截图 vision-audit risk=LOW
- [ ] 终端 WS E2E（`ls` 有输出）
- [ ] 折叠交互 E2E（5 面板折叠 + 状态持久化）
- [ ] 后台日志无 ERROR
- [ ] 文档同步完成（4 个模块文档）

---

**创建人**: Planner Agent
**下阶段**: [tasks.md](tasks.md) 续写 W01-W11 追踪表
