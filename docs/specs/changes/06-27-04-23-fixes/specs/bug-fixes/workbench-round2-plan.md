# 计划 — 工作台 11 个 UI/UX 顽固问题修复（1-PR 全量）

> **创建**: 2026-06-26 | **范围**: 06-27-04-23-fixes round2 | **目标**: 用户反馈的 11 个顽固 UI/UX 问题一次性修复，1 个 PR
> **关联**: [tasks.md](../../docs/specs/changes/06-27-04-23-fixes/tasks.md)（续写 W01-W11）| [validation report](../../docs/validation-reports/04-23-ui-ux-validation-2026-06-26.md)

---

## Context

第一轮 04-23 修复（B01-B05, U01-U17）后用户实际操作工作台，反馈 11 个新顽固问题。审计定位根因集中在 `WorkbenchLayoutUnified.vue` 的 `switchMode` 矩阵（:310-336）、`panelVisibility` 折叠机制缺失、缺模型配置页、缺 Skill CRUD 入口、终端未连后端 WS。本 PR 一次性解决全部 11 项，按依赖关系 M1→M2→M3 顺序实施。

---

## §1 范围

| # | 问题 | 等级 | 修复类型 |
|---|------|------|---------|
| W01 | 代码tab多余 | P0 | 删除 mode |
| W02 | 智能体布局错误 | P0 | 重排 agent mode 面板 |
| W03 | 文档tab内容不对 | P0 | 新建 DocBrowserView |
| W04 | 终端功能有问题 | P0 | 前后端 WS 协同 |
| W05 | 缺模型配置页 | P0 | 新路由 + ModelSettings |
| W06 | 窗口按钮作用不明 | P1 | lucide 图标 + 强化 aria |
| W07 | 便利/专家切换无反应 | P1 | useWorkbenchMode 接入 |
| W08 | 面板折叠缺失 | P1 | 抽 PanelHeaderCollapse |
| W09 | 终端管线显示错误 | P0 | 统一 PipelineView |
| W10 | 编辑器4列布局混乱 | P0 | 改 editor mode 矩阵 |
| W11 | Skill CRUD 未操作 | P0 | 复用 SkillManager + 跳转入口 |

---

## §2 实施步骤

### 步骤 1：后端终端 WS 端点（M1 前置依赖）

**为什么先做**: W04 终端 WS 需前后端协同，后端 WS endpoint 必须先就位

**新增文件**:
- `backend/interfaces/api/v1/terminal.py` — `WebSocket` endpoint `/api/v1/terminal/ws`，用 `pty` 库（Linux/macOS）/ `winpty`（Windows）透传 shell IO；带 token 鉴权

**修改文件**:
- `backend/main.py` — 注册 WS 路由

**验收**:
```bash
# 启动后端
python -m backend.main
# wscat 测试
wscat -c ws://localhost:8000/api/v1/terminal/ws
> ls
< （应返回 shell 输出）
```

---

### 步骤 2：前端模型配置路由 + 页面（W05）

**修改文件**:
- `frontend/src/router/index.ts:12-14` — 在 `/settings` 旁加 `/settings/models` 路由
- `frontend/src/composables/useModelRouter.ts:50-100` — `availableModels` 改读 `/api/v1/settings/models`

**新增文件**:
- `frontend/src/views/settings/ModelSettings.vue` — 5 个模型卡片，每卡含：模型名、provider、API Key 输入框（password type）、测试连接按钮、"设为默认"按钮；底部"保存"全局按钮

**API 契约**:
```
GET  /api/v1/settings/models        → 列出全部模型 + 配置状态
POST /api/v1/settings/models/test   → 测试 API Key 有效性
PUT  /api/v1/settings/models/{id}   → 更新 API Key/默认状态
```

**后端核对**: 现有 `backend/interfaces/api/v1/writing_models.py` 已有基础端点，需补全上述 3 个

---

### 步骤 3：工作台 ModeTabs 修复（W01 + W03 + W09 + W10）

**修改文件**:
- `frontend/src/layouts/WorkbenchLayoutUnified.vue`
  - `:252-260` modes 数组删除 `code` 项（**W01**）
  - `:138-142` template 加 v-if 分支：`activeMode === 'doc'` 渲染 `<DocBrowserView />`（**W03**）
  - `:310-336` `switchMode` 矩阵改写：
    - `editor` 模式：rightPanel 仅显示 inspector tab，关闭 files tab（**W10**）
    - `agent` 模式：agentChat 100% + 右栏改用 AgentInspector（**W02**）
  - `:36-38` 三个窗口按钮改用 lucide 图标 `Minus/Square/X`，加 `aria-label`（**W06**）
  - `:245-260` import `useWorkbenchMode`，渲染 `<WorkbenchModeSwitch />` 在 titlebar-center 旁（**W07**）
  - 新增 `agentInspector` panelVisibility，bind 到 AgentInspector 组件

- `frontend/src/components/workbench/WorkbenchBottomPanel.vue:38-40` — `activeTab === 'pipeline'` 改渲染 `views/PipelineView.vue` 替代 `PipelinePanel.vue`（**W09**）

- `frontend/src/components/workbench/WorkbenchRightPanel.vue`
  - `:32-44` `activeTab === 'skills'` 模板底部加"管理全部 Skills →"按钮，跳 `/settings/skills`（**W11**）
  - 配合 W10：editor 模式隐藏 files tab 时，仅显示 inspector

- `frontend/src/components/layout/ModeTabs.vue` — **删除整个文件**（已被 `WorkbenchLayoutUnified.vue:252-260` inline 取代）

**新增文件**:
- `frontend/src/views/workbench/DocBrowserView.vue` — 三栏：左侧章节树（包名→卷→章节）+ 中间文档预览（只读 Markdown）+ 右侧文档元数据
- `frontend/src/components/workbench/AgentInspector.vue` — `<ContextInspector :read-only="true" />` 包装

---

### 步骤 4：面板折叠抽象（W08）

**新增文件**:
- `frontend/src/components/common/PanelHeaderCollapse.vue` — props: `{ collapsed: boolean; side?: 'left' | 'right'; title?: string }`，emits: `toggle`

**修改文件**:
- `frontend/src/layouts/WorkbenchLayoutUnified.vue` — 4 个 panel（Left/Agent/Editor/Right）的 panel-header 加 `<PanelHeaderCollapse>`；`panelVisibility` 从 5 字段扩展为 `{ task, chat, editor, right, bottom, agentInspector }`（仅隐藏用 v-show 不重渲染）
- `frontend/src/components/workbench/WorkbenchLeftPanel.vue` — header 加 collapse
- `frontend/src/components/workbench/WorkbenchRightPanel.vue` — header 加 collapse
- `frontend/src/components/workbench/WorkbenchBottomPanel.vue` — 替换现有底部 toggle 改用新组件

---

### 步骤 5：终端 WS 接入（W04）

**修改文件**:
- `frontend/src/components/workbench/TerminalPanel.vue`
  - `:11-14` `wsUrl` prop 默认值改为 `ws://localhost:8000/api/v1/terminal/ws`
  - `:23-56` `handleCommand` 加 WS 消息收发；本地命令作为 fallback
  - `:122-127` watch 中创建 `WebSocket` 实例，处理 onopen/onmessage/onerror
  - 启动 3s 探活：未连上则降级本地命令模式 + 顶部黄色提示"终端离线，仅本地命令"

---

### 步骤 6：便利/专家模式接入（W07）

**修改文件**:
- `frontend/src/layouts/WorkbenchLayoutUnified.vue:245-260`
  - import `useWorkbenchMode`
  - 模板中顶栏加 `<WorkbenchModeSwitch />` 徽章（v0.3 已存在组件）
  - `modes` 数组用 computed 包装：`convenience` 模式下隐藏 `code`(已删)、`agent`、`terminal` 三个 tab（实际只显示 follow/editor/doc/settings 4 个）

- `frontend/src/views/workbench/ExpertModeDirect.vue` — 适配：使用 useWorkbenchMode 而非自带 mode 状态

---

### 步骤 7：Skill CRUD 入口（W11）

**修改文件**:
- `frontend/src/components/workbench/WorkbenchRightPanel.vue:44` — `activeTab === 'skills'` 内容区底部加"管理全部 Skills →"按钮，绑 `@click="$router.push('/settings/skills')"`
- `frontend/src/views/settings/SkillManager.vue:1` — 删除 `<!-- deprecated -->` 注释（如存在），保留完整 CRUD 逻辑
- `frontend/src/components/shared/CommandPalette.vue` — 加 `cmd.skills.open` 命令（如果未注册）

---

## §3 关键文件清单

**修改**:
- `frontend/src/layouts/WorkbenchLayoutUnified.vue`（W01/W02/W03/W06/W07/W08/W10 7 处）
- `frontend/src/router/index.ts`（W05 新路由）
- `frontend/src/composables/useWorkbenchMode.ts`（W07 配合修改）
- `frontend/src/components/workbench/WorkbenchRightPanel.vue`（W08/W10/W11）
- `frontend/src/components/workbench/WorkbenchBottomPanel.vue`（W08/W09）
- `frontend/src/components/workbench/WorkbenchLeftPanel.vue`（W08）
- `frontend/src/components/workbench/TerminalPanel.vue`（W04）
- `frontend/src/composables/useModelRouter.ts`（W05 改读 settings/models）
- `frontend/src/views/workbench/ExpertModeDirect.vue`（W07 适配）
- `frontend/src/components/layout/ModeTabs.vue`（W01 死代码删除）
- `backend/main.py`（W04 注册 WS 路由）
- `backend/interfaces/api/v1/writing_models.py`（W05 补全 3 个端点）
- `docs/specs/changes/06-27-04-23-fixes/tasks.md`（W01-W11 续写）

**新增**:
- `backend/interfaces/api/v1/terminal.py`（W04 WS endpoint）
- `frontend/src/views/settings/ModelSettings.vue`（W05）
- `frontend/src/views/workbench/DocBrowserView.vue`（W03）
- `frontend/src/components/workbench/AgentInspector.vue`（W02）
- `frontend/src/components/common/PanelHeaderCollapse.vue`（W08）

**删除**:
- `frontend/src/components/layout/ModeTabs.vue`（W01 死代码）

---

## §4 文档同步

| 文档 | 操作 | 内容 |
|------|------|------|
| `docs/modules/workbench-layout.md` | 更新 §路由表、§模式矩阵、§折叠机制 | 7-mode→6-mode、新增路由、PanelHeaderCollapse API |
| `docs/modules/model-config.md` | 新建 | 5 模型、API Key 流程、降级策略 |
| `docs/modules/skill-agents.md` | 新建 | Skill 数据模型、CRUD 端点 |
| `docs/modules/terminal.md` | 新建 | WS 协议、xterm 集成、断线降级 |
| `docs/specs/changes/06-27-04-23-fixes/tasks.md` | 续写 | 追加 W01-W11 追踪表 |
| `docs/specs/changes/06-27-04-23-fixes/proposal.md` | 追加 §round2 | 11 项决策、新增模块文档 |

---

## §5 验证清单

```bash
# 编译
cd d:\workspace\ai-dev\shuxia\frontend
npx vue-tsc --noEmit                                    # 0 错误
npm run build                                           # exit 0

# 单元测试
npm run test:unit                                       # 全过

# 后端
cd d:\workspace\ai-dev\shuxia
uv run pytest backend/tests/test_terminal_ws.py -v      # 新增 WS 测试
uv run pytest backend/tests/test_writing_models_api.py  # 模型 API 测试

# Playwright 6 张关键截图（大脑-眼球流水线）
# 1. 便利模式 + follow  → 截图 p1.png → vision-audit
# 2. 专家模式 + agent   → 截图 p2.png → vision-audit
# 3. 专家模式 + editor  → 截图 p3.png → vision-audit
# 4. 专家模式 + doc     → 截图 p4.png → vision-audit（章节树可见）
# 5. /settings/models   → 截图 p5.png → vision-audit（5 模型卡）
# 6. /settings/skills   → 截图 p6.png → vision-audit（CRUD UI）

# 终端 WS E2E
# 1. 启动后端 → 前端 /workbench-unified
# 2. 切到 terminal mode → 等 WS 连上
# 3. 输入 `ls` → 应有输出
# 4. 截图 → vision-audit

# 折叠交互 E2E
# 1. 5 面板各点折叠按钮 → 截图前后
# 2. 重新打开 → 状态持久化（localStorage）
```

**完成门禁**:
- 11 项追踪表 W01-W11 全部 ✅
- TypeScript 0 错误
- Vite build exit 0
- 6 张 vision-audit 截图 risk=LOW
- 后台日志无 ERROR
- 续写 tasks.md 100% 完成

---

## §6 风险与缓解

| 风险 | 缓解 |
|------|------|
| switchMode 矩阵改坏已有 tab | 实施前 gitnexus_impact WorkbenchLayoutUnified，列出所有 switchMode 调用方 |
| 后端 WS 端点延迟阻塞 W04 | 后端先行 PR-0 单独合并，前端等待 |
| 折叠抽象 re-render 性能 | 严格用 v-show 不用 v-if；折叠状态 hoist 到顶层 |
| DocBrowserView 实现复杂 | 参考 PackageDetailView 章节树组件，先做最小版（树+预览） |
| AgentInspector 复用 ContextInspector | 用 read-only prop 即可，无需新组件 |
| SkillManager 状态机复杂 | 仅做路由跳转 + 现有功能，不重构 |

---

## §7 实施顺序（1 PR 内的提交分组）

1. **commit 1**: 后端 WS + 模型 API 端点（步骤 1 + 步骤 2 后端）
2. **commit 2**: 前端基础（W01/W05/W06：删 code、加路由、加 ModelSettings、改图标）
3. **commit 3**: 视图层（W02/W03/W09：DocBrowser、AgentInspector、PipelineView 统一）
4. **commit 4**: 折叠（W08：PanelHeaderCollapse 抽象 + 4 面板挂载）
5. **commit 5**: 终端 + 模式（W04/W07：WS 接入、useWorkbenchMode 接入）
6. **commit 6**: Skill 入口 + 文档同步（W11 + 步骤 8）
7. **commit 7**: tasks.md W01-W11 全部勾选 ✅

每个 commit 通过 TS 0 错误 + 单测全过 + 1 张关键截图
