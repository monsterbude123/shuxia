# 模块: 工作台布局 (workbench-layout)

> 域: workbench-layout | 层级: 前端视图层
> 创建: 2026-06-26 | 版本: v0.8
> 关联: [docs/modules/engine.md](./engine.md) | [docs/CODEMAPS/frontend-overview.md](../../CODEMAPS/frontend-overview.md) | Spec 04-23 L0-003 ~ L0-007 / L4-207 / L4-209 ~ L4-218 / L2-105 / L3-151 | Round 2 L4-251 ~ L4-271

---

## 职责

定义工作台（Workbench）的双模式 UI 架构：**便利模式（Convenience Mode）** 面向轻量写作场景，**专家模式（Expert Mode）** 面向深度写作工程场景。两种模式共享同一套前端 store 与后端 API，差异纯在 UI 表现层。本模块负责：

- 路由层动态决策（按 mode 加载对应组件）
- 模式切换控件（WorkbenchModeSwitch）
- 模式偏好持久化（localStorage + 旧 key 迁移）
- 便利模式预置提示词模板（5 个固定模板）
- 专家模式 6 ModeTab 编排（继承自 04-22 WorkbenchLayoutUnified）

## 双模式架构概览

```
用户访问 /writing/:novelId
  │
  ├─ localStorage.shuxia-workbench-mode
  │   ├─ "convenience" / 无值 / 非法  → 便利模式（ConvenienceWritingView）
  │   │                                  ├─ 顶部：PresetTemplates（5 模板卡片）
  │   │                                  ├─ 主体：编辑器（tabStore 驱动）
  │   │                                  ├─ 右侧：AgentChat（taskPanelStore 驱动）
  │   │                                  └─ 底栏：字数 / 伏笔 / 重复词 / 保存状态
  │   └─ "expert"                       → 专家模式（WorkbenchLayoutUnified）
  │                                      ├─ 7 ModeTab + DAG Builder
  │                                      └─ ContextInspector + 文件树 + 终端面板
  │
  └─ WorkbenchModeSwitch（TopBar 右侧）一键切换
       ├─ 切换不丢失 novelId
       └─ 切换即时写 localStorage
```

---

## 路由表（v0.7 当前状态）

| 路由 | 组件 | 行为 | 关联 Spec |
|------|------|------|-----------|
| `/writing/novels` | `WritingNovelsView.vue` | 小说列表页 = 便利模式入口 | L4-213 |
| `/writing/:novelId` | `DynamicWorkbenchRouter.vue` | 按 `localStorage.shuxia-workbench-mode` 动态加载便利/专家模式 | L4-209 / L4-211 |
| `/writing/:novelId/home` | `WritingWorkspaceView.vue` | 卡片入口页（剧情设计 / 分卷骨架 / 角色管理 / 开始写作等） | L4-210 |
| `/writing/:novelId/chapter/:num` | `ChapterWrite.vue` | 章节写作视图（不变） | — |
| `/writing/design/:novelId` | `DesignOverview.vue` | 设计视图（不变） | — |
| `/workbench-unified` | `WorkbenchLayoutUnified.vue` | 专家模式**直达**（跳过 localStorage 检测） | L4-212 |
| `/workbench` | redirect → `/writing/novels` | 旧别名，指向便利模式入口 | L4-212 |
| `/workbench-trae` | redirect → `/workbench-unified` | Trae 时代路由保留，指向专家模式 | L4-212 |
| `/` | `HomeView.vue` | 首页，CTA "进入工作台 →" 指向 `/writing/novels` | L4-213 |
| `/settings/models` | `ModelSettings.vue` | 模型配置页（5 模型卡片，API Key/测试连接/设为默认） | L4-265 |
| `/settings/skills` | `SkillManager.vue` | Skill 管理页（CRUD 完整操作） | L4-271 |

**旧路由**：
- ~~`/workbench-trae` 直接组件 `WorkbenchLayoutTrae.vue`~~ → 已删除（仅保留 redirect 兼容）
- `/workbench` 原本重定向到 `/workbench-unified`（专家） → 04-23 改为 `/writing/novels`（便利）

---

## 便利模式（Convenience Mode）

> 适用人群：日常写作者 / "一键操作"型用户 / 低认知负荷优先

### 预置提示词模板（5 个）

模板定义位于 `frontend/src/constants/presetTemplates.ts`（或等效常量文件），纯前端常量，不依赖后端 API。

| ID | Label | Prompt 摘要 |
|----|-------|------------|
| `continue` | 继续写下一段 | "请继续写下一段，保持与前文一致的风格和语气。" |
| `check-fs` | 检查伏笔 | "请检查当前章节中是否有未回收或冲突的伏笔。" |
| `polish` | 润色文笔 | "请润色以下段落的文笔，使表达更流畅优美，但保留原意。" |
| `expand` | 扩写场景 | "请扩写当前场景，增加细节描写和氛围渲染。" |
| `dialogue` | 生成对话 | "请为以下场景生成自然的人物对话，体现角色性格。" |

**卡片交互**：
- `PresetTemplates.vue`（位于 `frontend/src/components/chat/`）水平卡片列表
- 点击卡片 → emit `select` 事件携带 `prompt` → 填入 Chat 输入框（可编辑后再发送）

### 编辑器 + Chat 数据接入

便利模式**严禁硬编码**以下内容，必须从共享 store + 后端 API 加载：

| 数据 | 数据源 | 关联 Spec |
|------|--------|-----------|
| 编辑器内容 | `tabStore` + `GET /api/writing/{id}/chapters/{num}` | L2-105 |
| AgentChat 消息 | `taskPanelStore` + `POST /api/writing/{id}/execute`（SSE） | L2-105 / L3-151 |
| 内联编辑 | `tabStore.patch` + `POST /api/writing/{id}/inline-edit`（SSE） | L3-151 |
| 伏笔警告 | `GET /api/foreshadowing/{novel_id}/warnings` | L2-105 |
| 模型选择 | `useModelRouter()` | L2-105 / L3-151 |
| 任务列表 | `taskPanelStore.tasks` | L2-105 |

### 底栏

便利模式底栏**只包含**四类信息，**不**包含专家模式控件：

| 信息 | 数据源 | 详情见 [engine.md §工作台双模式数据层](./engine.md#工作台双模式数据层-v07--new) |
|------|--------|------|
| 字数统计 | `tabStore` 派生 | 实时更新 |
| 伏笔警告 | `/api/foreshadowing/{id}/warnings` | 章节保存后刷新 |
| 重复词警告 | `/api/writing/{id}/audit/{type}` | 章节保存后刷新 |
| 保存状态 | `tabStore.lastSavedAt` | onChange + 自动保存回调 |

**底栏铁律**：
- SHALL NOT 包含 DAG Builder / ModeTab 切换 / 管线面板 / 终端面板入口
- 详见 Spec 04-23 L4-217

---

## 专家模式（Expert Mode）

> 适用人群：AI 任务编排师 / 深度编辑 / 对 Agent DAG 有灵活编排需求

专家模式 = `WorkbenchLayoutUnified.vue`（继承自 04-22 Workbench 整合，不在本模块改动范围）。

### 6 ModeTab 编排

| ModeTab | 路径 | 责任 |
|---------|------|------|
| 实时跟随 | `views/workbench/RealtimeFollower.vue` | 写作过程实时 Agent 跟随 |
| 智能体 | `views/workbench/AgentView.vue` | Agent 对话 + 工具调用，右栏 AgentInspector |
| 编辑器 | `views/workbench/EditorView.vue` | 主编辑器 + tabStore 驱动，右栏仅 inspector |
| 文档 | `views/workbench/DocBrowserView.vue` | 三栏文档浏览（章节树 + Markdown 预览 + 元数据） |
| 设置 | `views/workbench/SettingsView.vue` | 模型 / 偏好 / Agent 配置 |
| 终端 | `views/workbench/TerminalView.vue` | WebSocket 透传 shell + 降级本地模式 |

> v0.8 (Round 2) 变更：7-mode → 6-mode（删除"代码"tab），doc mode 改用 DocBrowserView 三栏布局，agent mode 右栏改用 AgentInspector 替代空面板。

### 专家模式"直达"路由

`/workbench-unified` 路由**跳过** `localStorage.shuxia-workbench-mode` 检测，直接渲染专家模式。该路由是专家模式的"书签入口"，方便用户直接进入专家模式。详见 Spec L4-212。

---

## 面板折叠机制 (v0.8)

### PanelHeaderCollapse 组件

| 属性 | 值 |
|------|-----|
| 路径 | `frontend/src/components/common/PanelHeaderCollapse.vue` |
| Props | `{ collapsed: boolean; side?: 'left' \| 'right'; title?: string }` |
| Emits | `toggle` |
| 行为 | 点击按钮 emit `toggle` 事件，父组件控制 `v-show` 隐藏/显示内容 |

**使用示例**：
```vue
<PanelHeaderCollapse
  :collapsed="!visible"
  side="right"
  @toggle="$emit('toggle')"
/>
```

**涉及面板**：
- `WorkbenchLeftPanel.vue` — left 侧折叠
- `WorkbenchRightPanel.vue` — right 侧折叠
- `WorkbenchBottomPanel.vue` — 底部折叠
- AgentInspector 面板 — 嵌入 agent mode 右栏

**折叠状态持久化**：
- `localStorage` key: `shuxia-panel-visibility`
- 页面刷新后恢复各面板折叠状态
- 折叠用 `v-show`（不销毁 DOM），切换不重渲染，保留组件状态

---

## 终端 (Terminal)

### WebSocket 协议

| 属性 | 值 |
|------|-----|
| WS 端点 | `ws://localhost:8000/api/v1/terminal/ws` |
| 鉴权 | token 通过 query param 传递 |
| 后端实现 | `asyncio.create_subprocess_shell` 持久 shell 会话 |
| 前端实现 | `TerminalPanel.vue` — xterm.js + WebSocket 双向透传 stdin/stdout |

### 降级策略

```
TerminalPanel onMounted
  │
  ├─ 创建 WebSocket → ws://localhost:8000/api/v1/terminal/ws
  │
  ├─ 3s 探活计时器启动
  │   ├─ ws.onopen 触发 → 清除计时器 → WS 模式（持久 shell）
  │   └─ 3s 超时未连接 → 降级本地模式
  │
  └─ 降级本地模式：
      ├─ 顶部黄色提示："⚠️ 终端离线（后端未连接），仅支持本地命令"
      ├─ 命令通过 child_process.exec 执行（非持久 shell）
      └─ WS 重连：断开后每 5s 重试，最多 3 次
```

**安全**：
- token 鉴权（复用现有中间件）
- 进程 30min 无活动自动 kill
- WS 断开 → 进程终止
- 输出 buffer 限制 64KB，防止 OOM

---

## 模式切换

### WorkbenchModeSwitch 组件

| 属性 | 值 |
|------|-----|
| 路径 | `frontend/src/components/workbench/WorkbenchModeSwitch.vue` |
| 渲染位置 | TopBar 右侧区域 |
| 类型 | Toggle/Switch 控件 |
| 标签 | 左"便利模式" / 右"专家模式" |
| 当前模式 | 高亮 / 滑块位置对应 |

**可见性规则**：
- ✅ `/writing/:novelId` / `/workbench-unified` / `/writing/:novelId/home` → 可见
- ❌ `/writing/novels`（列表页）/ `/`（首页）→ 不可见
- 详见 Spec L4-214 / L4-218

### localStorage 持久化

| 键 | 类型 | 取值 |
|----|------|------|
| `shuxia-workbench-mode` | `string` | `"convenience"` \| `"expert"` |
| ~~`shuxia-workbench-layout`~~ | `string`（已废弃） | 旧版枚举：trae / unified / simple / default |

**读取逻辑**（`useWorkbenchMode.composable`）：
1. 读 `shuxia-workbench-mode`
2. 若不存在 → 检查旧 key `shuxia-workbench-layout`
3. 若旧 key 存在 → 映射到新值，写入新 key，**删除旧 key**
4. 若新值非法 → 默认 `'convenience'`

**旧 key 映射表**：

| 旧值 | 新值 |
|------|------|
| `trae` | `expert` |
| `unified` | `expert` |
| `simple` | `convenience` |
| `default` | `convenience` |
| 未知 | `convenience`（兜底） |

### 切换时序

```
用户拨动 Switch
  │
  ├─ 1. setMode(newMode) 写入 localStorage
  │
  ├─ 2. 路由跳转：
  │   - /writing/:novelId 路径下：DynamicWorkbenchRouter 重新解析 mode → 切换组件
  │   - /workbench-unified 路径下：跳到 /writing/:novelId 让 DynamicWorkbenchRouter 接管
  │
  └─ 3. novelId / tabStore / taskPanelStore / useModelRouter 状态保持不变
```

---

## 已删除文件（v0.7 清理记录）

> Spec 04-23 L0-003 ~ L0-007

| 文件 | 原状态 | 关联引用 |
|------|--------|----------|
| `frontend/src/layouts/WorkbenchLayout.vue` | 旧版，未使用，ActivityBar + mockPipelineNodes 驱动 | `App.vue` `import` + `<WorkbenchLayout v-if="isWritingRoute">` |
| `frontend/src/layouts/WorkbenchLayoutTrae.vue` | `<!-- deprecated: v0.4 统一工作台完成后移除 -->` | 路由 `/workbench-trae`（已重定向） |
| `frontend/src/components/workbench/WorkbenchTraeLeftPanel.vue` | 仅被 `WorkbenchLayoutTrae.vue` import | — |

**Mock 数据一并清除**（v0.7）：
- `mockPipelineNodes`
- `mockStreamEvents`
- `mockTasks`
- `mockMessages`
- `mockMarkdownLines`

**引用清理**：
- `frontend/src/App.vue` 移除旧 layout import + 条件渲染，改为 `<router-view />` 路由驱动
- `frontend/src/router/index.ts` 删除 `/workbench-trae` 路由注册（保留 redirect）
- `frontend/e2e/fixtures/manifest.json` 重新生成（`npm run test:e2e:manifest`）

---

## L4 验收场景索引

> 完整 Scenario 见 `docs/specs/archive/04-23-workbench-layout-unification/specs/`

| 场景编号 | 标题 | 关联 |
|----------|------|------|
| L0-003 | WorkbenchLayout.vue 文件删除 | mock-removal |
| L0-004 | WorkbenchLayoutTrae.vue 文件删除 | mock-removal |
| L0-005 | Trae 专属子组件删除 | mock-removal |
| L0-006 | 全局引用清理验证 | mock-removal |
| L0-007 | 便利模式 / 专家模式不受影响 | mock-removal |
| L4-207 | 工作台支持便利/专家双模式切换 | layout-switching |
| L4-209 | `/writing/:novelId` 根据用户偏好加载双模式之一 | route-refactoring |
| L4-210 | 卡片入口页迁移到新路由 | route-refactoring |
| L4-211 | 路由守卫适配新路由结构 | route-refactoring |
| L4-212 | 路由别名和重定向保留 | route-refactoring |
| L4-213 | 首页「进入工作台 →」按钮跳转到便利模式 | route-refactoring |
| L4-214 | 模式 Switch 控件在所有路由下可见 | route-refactoring |
| L4-215 | 预置提示词模板 | convenience-mode |
| L4-217 | 便利模式底栏 | convenience-mode |
| L4-218 | 模式切换控件位置 | convenience-mode |
| L2-105 | 便利模式接入统一 store | data-layer-unification |
| L3-151 | 便利模式和专家模式共享同一套后端 API | data-layer-unification |

---

## 决策与变更记录

> 完整决策论证见 `docs/specs/archive/04-23-workbench-layout-unification/design.md`

### D1: 删除 WorkbenchLayout / WorkbenchLayoutTrae 决策

| 方案 | 选择 |
|------|------|
| A — 一次性物理删除 + 引用清理 | **✅ 选中** |
| B — 渐进式删除（先注释后删除） | 拒绝（注释残留也是死代码） |

**理由**：规格 L0-003 ~ L0-007 明确定义物理删除 + 引用清理的完整场景；文件标记 deprecated 已久，无渐进必要。

### D2: Switch 位置决策

| 方案 | 选择 |
|------|------|
| A — TopBar 右侧 | **✅ 选中** |
| B — StatusBar 内 | 拒绝（两模式 StatusBar 差异大，违背 L4-218） |
| C — 侧栏底部 | 拒绝（便利模式无侧栏） |

**理由**：L4-218 要求 Switch 位置可预期；TopBar 是唯一两模式共享的全局区域；便利模式无 DAG/终端面板的 StatusBar、无侧栏，方案 B/C 在便利模式下无对应区域。

### D3: 5 个预置模板决策

| 方案 | 选择 |
|------|------|
| A — 前端常量 JSON | **✅ 选中** |
| B — 后端 API 端点 | 拒绝（违反 Non-Goals "不新增后端 API"） |
| C — 数据库 skills 表复用 | 拒绝（语义不匹配，污染 skills 表） |

**理由**：符合 Non-Goals；L4-215 规定 SHALL NOT 依赖后端 API；模板数量固定（5 个），变更频率极低，前端常量完全满足。

### D4: 路由表改造决策

| 方案 | 选择 |
|------|------|
| A — 独立路由 | 拒绝（便利模式无 novelId 时不可用） |
| B — 复用动态路由 | **✅ 选中** |

**理由**：便利模式需要 novelId 才能工作（编辑器加载内容、Agent 对话、伏笔警告都依赖 novelId），`/writing/novels` 仅是小说列表页（无编辑器），方案 A 意味着便利模式实际不可用；L4-209 规定 `/writing/:novelId` 动态加载双模式，L4-207 要求切换不丢失 novelId。

**实现要点**：
```ts
// router/index.ts — /writing/:novelId 动态组件解析
{
  path: '/writing/:novelId',
  component: () => import('@/views/writing/DynamicWorkbenchRouter.vue'),
  // DynamicWorkbenchRouter 内部：
  //   if (localStorage.shuxia-workbench-mode === 'expert') → WorkbenchLayoutUnified
  //   else → ConvenienceWritingView
  beforeEnter: (to) => { /* novelId 存在性检查，缺失跳 /writing/novels */ }
}
```

`/workbench-unified` 保留为专家模式**直达**路由（详见 L4-212），跳过 localStorage 检测，直接渲染专家模式。

### D5: 旧 key 迁移策略

| 方案 | 选择 |
|------|------|
| A — 读取旧值一次后删除 | **✅ 选中** |
| B — 不迁移，首次默认便利 | 拒绝（专家用户被迫多一次切换操作） |

**理由**：L4-214 风险栏明确标注"首次加载时检测旧 key，若存在则迁移到新 key 并删除旧值"；旧 key `shuxia-workbench-layout` 来自早期版本，可能仍有存量用户，方案 B 会导致他们首次加载时丢失偏好。

**映射逻辑**：详见上文"旧 key 映射表"。

---

## 关联

- 数据层契约：[docs/modules/engine.md § 工作台双模式数据层](./engine.md#工作台双模式数据层-v07--new)
- 路由总览：[docs/CODEMAPS/frontend-overview.md](../../CODEMAPS/frontend-overview.md)
- 完整 spec（已归档）：`docs/specs/archive/04-23-workbench-layout-unification/`
- 后端 orchestrator：04-22 workbench-integration（已交付，不动）

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-26 | v0.8 | Round 2 工作台修复：7-mode→6-mode（删 code），新增 /settings/models、/settings/skills 路由，doc mode 改用 DocBrowserView，agent mode 右栏 AgentInspector，面板折叠 PanelHeaderCollapse 抽象，终端 WS 协议 + 降级策略 |
