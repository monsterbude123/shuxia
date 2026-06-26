# Design — 工作台双模式切换：便利模式 / 专家模式

> **关联 Proposal**: [proposal.md](proposal.md)
> **创建**: 2026-06-25 | **状态**: draft
> **规格引用**:
>   - [specs/layout-switching/spec.md](specs/layout-switching/spec.md) — L4-207
>   - [specs/convenience-mode/spec.md](specs/convenience-mode/spec.md) — L4-215~L4-218
>   - [specs/data-layer-unification/spec.md](specs/data-layer-unification/spec.md) — L2-105, L3-151
>   - [specs/route-refactoring/spec.md](specs/route-refactoring/spec.md) — L4-209~L4-214
>   - [specs/mock-removal/spec.md](specs/mock-removal/spec.md) — L0-003~L0-007

---

## 设计概览

```
用户首次访问
  │
  ├─ 首页「进入工作台」→ /writing/novels（便利模式入口）
  │
  └─ /writing/:novelId
       │
       ├─ localStorage.shuxia-workbench-mode
       │   ├─ "convenience" / 无值 → 便利模式（WritingWorkspaceView 增强版）
       │   └─ "expert"              → 专家模式（WorkbenchLayoutUnified）
       │
       └─ Switch 控件（TopBar 右侧）一键切换
            ├─ 便利模式：编辑器主体 + AgentChat 右侧 + 伏笔警告底栏 + 预置模板
            └─ 专家模式：7 ModeTab + DAG Builder + ContextInspector + 文件树 + 底栏多面板

共享层：
  taskPanelStore + tabStore + useModelRouter + 后端 orchestrator（04-22 已交付，不动）
```

---

## 决策点

### D1: 便利模式路由策略

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **A — 独立路由** | 便利模式独占 `/writing/novels`，专家模式独占 `/workbench-unified`。两个路由各自加载固定模式，Switch 切换 = 路由跳转 | 实现简单，不依赖 localStorage 做动态渲染决策；每个路由意图明确 | 切换模式 = 路由跳转，丢失当前 novelId 上下文；用户在不同路由间需来回导航 | 便利模式无 novelId 时（`/writing/novels` 是列表页），编辑器和 Chat 无法工作 |
| **[选B] — 复用动态路由** | `/writing/:novelId` 根据 `localStorage.shuxia-workbench-mode` 动态决定渲染便利模式或专家模式。Switch 切换 = 同一路由下组件替换，novelId 不变 | novelId 在模式切换时不丢失；home CTA 跳 `/writing/novels` 后用户选小说即可进入工作台；路由结构收敛 | router-view 需要条件渲染两个不同组件；首次无 novelId 时需引导用户选择小说 | E2E 测试中需适配动态渲染（快照名称/选择器可能依赖当前模式） |

**选择理由**：

1. **便利模式需要 novelId 才能工作**：编辑器加载内容、Agent 对话、伏笔警告都依赖 novelId。`/writing/novels` 仅是小说列表页（无编辑器），方案 A 意味着便利模式实际不可用。
2. **规格已明确选 B**：[L4-209](specs/route-refactoring/spec.md#l4-209-requirement-writingnovelid-根据用户偏好加载双模式之一) 规定 `/writing/:novelId` 动态加载双模式，[L4-207](specs/layout-switching/spec.md#l4-207-requirement-工作台支持便利专家双模式切换) 要求切换不丢失 novelId。
3. **home CTA 路径兼容**：[L4-213](specs/route-refactoring/spec.md#l4-213-requirement-首页进入工作台按钮跳转到便利模式) 规定首页按钮指向 `/writing/novels`，用户选小说后进入 `/writing/:novelId` 自动加载便利模式（默认偏好）。

**实现要点**：

```ts
// router/index.ts — /writing/:novelId 的动态组件解析
{
  path: '/writing/:novelId',
  component: () => import('@/views/writing/DynamicWorkbenchRouter.vue'),
  // DynamicWorkbenchRouter 内部：
  //   if (localStorage.shuxia-workbench-mode === 'expert') → WorkbenchLayoutUnified
  //   else → ConvenienceWritingView
  beforeEnter: (to) => { /* novelId 存在性检查，缺失跳 /writing/novels */ }
}
```

`/workbench-unified` 保留为专家模式直达路由（[L4-212](specs/route-refactoring/spec.md#l4-212-requirement-路由别名和重定向保留)），跳过 localStorage 检测，直接渲染专家模式。

---

### D2: Switch 控件位置

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — TopBar 右侧** | Switch 放在全局 TopBar 的最右侧区域，两个模式均可见 | 视觉层级高，用户易发现；两模式位置一致（L4-218 要求）；不依赖特定布局组件的存在性 | 需确保 TopBar 在两个模式的布局中都存在 | TopBar 在两个模式中组件名可能不同，需统一一个挂载点 |
| B — StatusBar 内 | Switch 放在底栏状态信息区域（字数统计、伏笔警告旁边） | 节省顶栏空间；与写作状态信息放在一起，语境契合 | 便利模式和专家模式的 StatusBar 内容差异大（便利模式无 DAG/终端面板），位置在两种模式间不统一 | [L4-218](specs/convenience-mode/spec.md#l4-218-requirement-模式切换控件位置) 要求位置可预期，StatusBar 在两模式差异大 → 违背规格 |
| C — 侧栏底部 | Switch 放在左侧导航栏底部（用户头像/设置图标旁边） | 不干扰主要工作区 | 便利模式下没有侧栏组件，需要额外创建或挂在某处 | 便利模式无侧栏，强制加入侧栏违背便利模式"简洁"定位 |

**选择理由**：

1. [L4-218](specs/convenience-mode/spec.md#l4-218-requirement-模式切换控件位置) 明确要求：Switch 在 TopBar 右侧，两模式位置一致。
2. [L4-214](specs/route-refactoring/spec.md#l4-214-requirement-模式-switch-控件在所有路由下可见) 要求 Switch 在 `/writing/:novelId`、`/workbench-unified`、`/writing/:novelId/home` 均可见，TopBar 是唯一两模式共享的全局区域。
3. 方案 B/C 在便利模式下无对应区域（便利模式无 DAG/终端面板的 StatusBar，无侧栏），强行加入破坏便利模式的简洁性。

**实现要点**：

- 提取 `<ModeSwitch />` 为独立组件，在两个模式布局的 TopBar 中均引入。
- 便利模式 TopBar：`写作标题 | novelId | [模式 Switch]`
- 专家模式 TopBar：通过 `WorkbenchLayoutUnified.vue` 现有 TopBar 插槽挂载。
- Switch 组件使用 `localStorage.getItem/setItem("shuxia-workbench-mode")` 管理状态，通过 Pinia store 或 provide/inject 实现跨模式响应式同步。

---

### D3: 预设模板配置方式

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — 前端常量 JSON** | 模板定义集中在一个 `.ts` 或 `.json` 文件中，组件 import 后渲染 | 零后端依赖，修改即生效（HMR）；符合 Non-Goals（不新增后端 API）；部署简单 | 新增模板需改前端代码重新构建；无法运行时动态增删 | 模板变更频率低（预设 5 个固定操作），风险可接受 |
| B — 后端 API 端点 | 新增 `GET /api/writing/presets` 返回模板列表，前端动态获取 | 模板可运行时配置；不同用户可定制不同模板 | 违反 Non-Goals（不新增后端 API）；增加网络延迟；便利模式依赖后端可用性 | 后端改动范围超出 proposal 定义，触发额外 spec/review |
| C — 数据库 skills 表复用 | 模板存储到现有 `skills` 表，读取时过滤 | 复用现有数据表 | skills 表语义不匹配（预设模板不是 skill）；耦合后端 + DB schema；违反 Non-Goals | 数据模型污染，skills 表设计为 Agent Skill 而非 UI 快捷操作 |

**选择理由**：

1. **符合 Non-Goals**：proposal 明确"不新增后端 API"，方案 B/C 都需要后端改动。
2. [L4-215](specs/convenience-mode/spec.md#l4-215-requirement-预置提示词模板) 规定"模板列表 SHALL 通过 JSON 配置文件或前端常量定义管理，SHALL NOT 依赖后端 API 获取模板数据"。
3. 模板数量固定（5 个：继续写下一段、检查伏笔、润色文笔、扩写场景、生成对话），变更频率极低，前端常量完全满足。

**实现要点**：

```ts
// frontend/src/config/writingPresets.ts
export interface WritingPreset {
  id: string;
  label: string;        // 展示文字
  prompt: string;       // 填入 Chat 输入框的提示词
  icon?: string;        // 可选图标
}

export const WRITING_PRESETS: WritingPreset[] = [
  { id: 'continue',  label: '继续写下一段', prompt: '请继续写下一段，保持与前文一致的风格和语气。' },
  { id: 'check-fs',  label: '检查伏笔',     prompt: '请检查当前章节中是否有未回收或冲突的伏笔。' },
  { id: 'polish',    label: '润色文笔',     prompt: '请润色以下段落的文笔，使表达更流畅优美，但保留原意。' },
  { id: 'expand',    label: '扩写场景',     prompt: '请扩写当前场景，增加细节描写和氛围渲染。' },
  { id: 'dialogue',  label: '生成对话',     prompt: '请为以下场景生成自然的人物对话，体现角色性格。' },
];
```

组件引用：`import { WRITING_PRESETS } from '@/config/writingPresets'`，渲染为 Chat 面板顶部的卡片列表。

---

### D4: 文件删除策略

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — 一次性物理删除 + 引用清理** | 删除 3 个文件，清理所有 import/route 引用，App.vue 条件分支替换为路由驱动 | 彻底干净，不留死代码；typecheck/build 可验证 | App.vue 的 `isWritingRoute` 分支需仔细替换；E2E manifest 需重新生成 | App.vue 改动是唯一 HIGH 风险点（[L0-003 risk](specs/mock-removal/spec.md#风险)） |
| B — 渐进式删除（先注释后删除） | 第一步注释 import 和模板引用，验证通过后再删文件 | 可回滚 | 增加不必要的步骤；注释代码也是死代码 | 注释残留导致日后困惑，违背清理初衷 |

**选择理由**：

- 规格 L0-003~L0-007 已明确定义物理删除 + 引用清理的完整场景。
- 文件标记 deprecated 已久，无渐进必要。

**删除文件清单**：

| 文件 | 路径 | 依赖关系 |
|------|------|---------|
| `WorkbenchLayout.vue` | `frontend/src/layouts/WorkbenchLayout.vue` | 被 `App.vue` import + `<WorkbenchLayout v-if="isWritingRoute">` 渲染 |
| `WorkbenchLayoutTrae.vue` | `frontend/src/layouts/WorkbenchLayoutTrae.vue` | 被路由 `/workbench-trae` 引用（已重定向到 `/workbench-unified`） |
| `WorkbenchTraeLeftPanel.vue` | `frontend/src/components/workbench/WorkbenchTraeLeftPanel.vue` | 仅被 `WorkbenchLayoutTrae.vue` import |

**引用清理清单**：

| 位置 | 操作 |
|------|------|
| `App.vue` `<script setup>` | 删除 `import WorkbenchLayout from "./layouts/WorkbenchLayout.vue"` |
| `App.vue` `<template>` | 替换 `<WorkbenchLayout v-if="isWritingRoute">` 为 `<router-view v-if="isWritingRoute">`（或删除条件分支，让 `/writing/*` 路由统一走 `router-view`） |
| `router/index.ts` | 删除 `path: '/workbench-trae'` 路由记录（含 redirect） |
| `frontend/e2e/fixtures/manifest.json` | 文件清理后执行 `npm run test:e2e:manifest` 重新生成 |

**App.vue 改动策略**（核心风险点）：

当前 `App.vue` 结构推测：
```vue
<WorkbenchLayout v-if="isWritingRoute" />
<router-view v-else />
```

改动后：
```vue
<router-view />  <!-- /writing/* 和 /workbench-unified 均通过路由渲染 -->
```

需要确认：`isWritingRoute` 的判断逻辑是否与 `/writing/*` 路由守卫重叠。如果 `isWritingRoute` 仅用于条件渲染旧 layout，删除它即可。如果它还控制其他逻辑（如隐藏全局导航），需保留路由级判断但去掉旧 layout 绑定。

---

### D5: localStorage 迁移

| 方案 | 描述 | 优点 | 缺点 | 风险 |
|------|------|------|------|------|
| **[选A] — 读取旧值一次后删除** | 初始化时检测旧 key `shuxia-workbench-layout`，若存在则映射值到新 key，写入后删除旧 key | 尊重用户历史选择；迁移后不留残留数据 | 增加少量初始化逻辑 | 旧 key 值可能不符合新 key 的枚举值（需映射逻辑） |
| B — 不迁移，首次默认便利 | 忽略旧 key，所有用户首次默认便利模式 | 零代码 | 已设置专家偏好的用户首次被降级为便利模式，需手动切回 | 用户体验倒退：专家用户被迫多一次切换操作 |

**选择理由**：

1. [L4-214 risk](specs/route-refactoring/spec.md#风险) 明确标注"首次加载时检测旧 key，若存在则迁移到新 key 并删除旧值"。
2. 旧 key `shuxia-workbench-layout` 来自早期版本，可能仍有存量用户。方案 B 会导致他们首次加载时丢失偏好。

**映射逻辑**：

```ts
// composables/useWorkbenchMode.ts 或 store 初始化时
const LEGACY_KEY = 'shuxia-workbench-layout';
const NEW_KEY = 'shuxia-workbench-mode';

function migrateIfNeeded(): void {
  const legacyValue = localStorage.getItem(LEGACY_KEY);
  if (legacyValue === null) return; // nothing to migrate

  // 映射旧值到新值
  const mapping: Record<string, string> = {
    'trae': 'expert',       // 旧 Trae 布局 → 专家模式
    'unified': 'expert',    // 旧 Unified 布局 → 专家模式
    'simple': 'convenience', // 旧简单布局 → 便利模式
    'default': 'convenience',
  };
  const newValue = mapping[legacyValue] ?? 'convenience';

  localStorage.setItem(NEW_KEY, newValue);
  localStorage.removeItem(LEGACY_KEY);
}

// 应用初始化时调用一次
migrateIfNeeded();
```

---

## 组件树变更

```
变更前：
App.vue
├── <WorkbenchLayout v-if="isWritingRoute">     ← 删除
│   └── (旧 mock 驱动布局)
├── <router-view v-else>
│   ├── /workbench-trae → WorkbenchLayoutTrae    ← 删除
│   │   └── WorkbenchTraeLeftPanel               ← 删除
│   ├── /workbench-unified → WorkbenchLayoutUnified
│   └── /writing/:novelId → WritingWorkspaceView (卡片入口)

变更后：
App.vue
└── <router-view>
    ├── /writing/:novelId → DynamicWorkbenchRouter  ← 新增
    │   ├── [convenience] → ConvenienceWritingView  ← 新增（增强版 WritingWorkspaceView）
    │   │   ├── TopBar (+ ModeSwitch)
    │   │   ├── Editor (tabStore 驱动)
    │   │   ├── AgentChat (taskPanelStore 驱动)
    │   │   ├── PresetCards (WRITING_PRESETS 常量)
    │   │   └── StatusBar (字数统计 + 伏笔警告)
    │   └── [expert] → WorkbenchLayoutUnified (不变)
    ├── /writing/:novelId/home → WritingWorkspaceView (卡片入口，迁至 /home)
    ├── /workbench-unified → WorkbenchLayoutUnified (直达专家模式)
    ├── /workbench → redirect /writing/novels
    └── /workbench-trae → redirect /workbench-unified
```

---

## 数据流

```
                    ┌──────────────────────────────┐
                    │      localStorage             │
                    │  shuxia-workbench-mode        │
                    │  ("convenience" | "expert")    │
                    └─────────────┬────────────────┘
                                  │ 读取 + 写入
                    ┌─────────────▼────────────────┐
                    │     useWorkbenchMode()        │
                    │  composable / Pinia store     │
                    │  - currentMode (ref)           │
                    │  - toggleMode()                │
                    │  - migrateLegacy()             │
                    └─────────────┬────────────────┘
                                  │ provide / store
        ┌─────────────────────────┼─────────────────────────┐
        │                         │                         │
  ┌─────▼─────┐           ┌──────▼──────┐          ┌──────▼──────┐
  │ Convenience│           │  ModeSwitch  │          │   Expert    │
  │  View      │           │   Component  │          │   View      │
  │            │           │  (TopBar 内) │          │             │
  └─────┬─────┘           └──────────────┘          └──────┬──────┘
        │                                                  │
        └──────────────────┬───────────────────────────────┘
                           │ 共享
              ┌────────────┼────────────┐
              │            │            │
        ┌─────▼────┐ ┌────▼─────┐ ┌───▼──────────┐
        │tabStore  │ │taskPanel │ │useModelRouter│
        │          │ │ Store    │ │              │
        └─────┬────┘ └────┬─────┘ └──────┬───────┘
              │            │              │
              └────────────┼──────────────┘
                           │ HTTP
                    ┌──────▼──────┐
                    │   Backend   │
                    │ orchestrator│
                    │  (04-22)    │
                    └─────────────┘
```

---

## 路由表变更总结

| 路由 | 变更前 | 变更后 |
|------|--------|--------|
| `/writing/novels` | 小说列表页（`WritingNovelsView`） | **不变**（保持为便利模式入口 + 小说列表） |
| `/writing/:novelId` | `WritingWorkspaceView` 卡片入口 | `DynamicWorkbenchRouter` → 便利/专家双模式 |
| `/writing/:novelId/home` | — 不存在 | `WritingWorkspaceView` 卡片入口（从 `/writing/:novelId` 迁入） |
| `/writing/:novelId/chapter/:num` | 章节写作视图 | **不变** |
| `/writing/design/:novelId` | 设计视图 | **不变** |
| `/workbench-unified` | `WorkbenchLayoutUnified`（专家模式） | **不变**（直达专家，跳过 localStorage） |
| `/workbench` | 重定向 → `workbench-unified` | 重定向 → `/writing/novels` |
| `/workbench-trae` | 重定向 → `workbench-unified` | 重定向 → `workbench-unified`（不变） |

---

## 未决问题

1. **`DynamicWorkbenchRouter` 组件**：是一个纯逻辑组件（无模板，用 `<component :is>` 动态渲染）还是带布局的 wrapper？倾向于纯逻辑 `<component :is>`，由子组件自行管理 TopBar/StatusBar。
2. **`isWritingRoute` 在 App.vue 中的其他用途**：删除旧 layout 后，`isWritingRoute` 是否还控制导航栏显隐等逻辑？需在实现时确认。
3. **ConvenienceWritingView vs WritingWorkspaceView**：便利模式是新建组件还是在现有 `WritingWorkspaceView` 基础上增强？建议新建 `ConvenienceWritingView.vue`，将原 `WritingWorkspaceView.vue` 保留为卡片入口（迁至 `/home`）。
