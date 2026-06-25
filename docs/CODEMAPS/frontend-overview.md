# CODEMAP: Frontend — 组件树 + 路由 + 数据流

> 文件: `docs/CODEMAPS/frontend-overview.md`
> 版本: v0.7 | 日期: 2026-06-25 | 覆盖: `frontend/src/` 全部模块

---

## 组件树

```
App.vue
└── <router-view />
    ├── HomeView.vue                           ← Novel 列表 + 统计
    ├── ImportView.vue                         ← ZIP/文件夹拖拽导入
    ├── PackageDetailView.vue                  ← 包详情 + 维度管理 + 验证报告
    ├── DocViewerView.vue                      ← Markdown 阅读器 + 编辑模式
    ├── GraphView.vue                          ← 引用关系图（ECharts）
    ├── SettingsView.vue                       ← 设置 + AI 配置 + 日志
    │
    ├── writing/
    │   ├── WritingWorkspaceView.vue           ← [v0.7] 卡片入口（/writing/:novelId/home）
    │   │                                       历史曾是 /writing/:novelId 的工作台壳，
    │   │                                       v0.7 拆为 home 子路由，根路由改为双模式路由器
    │   ├── DesignOverview.vue                 ← 总纲 + 维度映射
    │   ├── PlotDesign.vue                     ← 剧情设计分步生成
    │   ├── VolumeDesignView.vue               ← 分卷骨架编辑
    │   ├── CastAssignView.vue                 ← 分卷角色分配矩阵
    │   ├── CastView.vue                       ← 角色关系图 + 弧光编辑
    │   │   └── CastPanel.vue                  ← 角色面板子组件
    │   ├── ForeshadowView.vue                 ← 伏笔追踪全览
    │   │   └── ForeshadowPanel.vue            ← 伏笔面板子组件
    │   ├── ChapterPlanView.vue                ← 章节 8 维模板编辑
    │   ├── ChapterWrite.vue                   ← 章节写作（SSE 流式）
    │   ├── ChapterRead.vue                    ← 章节阅读
    │   │   └── ChapterList.vue                ← 章节列表子组件
    │   ├── CharacterTrailView.vue             ← [待开发] 角色动线可视化
    │   ├── PipelineStatus.vue                 ← 管线状态面板
    │   │   └── PipelinePanel.vue              ← 管线面板子组件
    │   ├── GlobalAuditView.vue                ← 全局审计面板
    │   ├── NovelManage.vue                    ← 小说管理 + 创建弹窗
    │   ├── PackageStructure.vue               ← 包结构视图
    │   ├── ConvenienceWritingView.vue         ← [v0.7] 便利模式视图（编辑器 + Chat + 预设）
    │   │   ├── EditorView
    │   │   ├── TaskPanelChat
    │   │   └── PresetTemplates                ← 5 张快捷操作卡（见 §模式切换机制）
    │   ├── DesignOverview.vue                 ← 注：仍被 /writing/:novelId/overview 使用
    │   ├── PlotDesign.vue                     ← 注：仍被 /writing/design/:novelId 使用
    │
    ├── workbench/
    │   ├── DynamicWorkbenchRouter.vue         ← [v0.7] /writing/:novelId 双模式路由器
    │   │   ├── <header> TopBar + WorkbenchModeSwitch
    │   │   └── 条件渲染:
    │   │       ├── currentMode === 'convenience' → ConvenienceWritingView
    │   │       └── currentMode === 'expert'      → WorkbenchLayoutUnified
    │   │
    │   └── ExpertModeDirect.vue               ← [v0.7] /workbench-unified 直达专家模式
    │       ├── onMounted: setMode('expert')
    │       ├── TopBar + WorkbenchModeSwitch
    │       └── WorkbenchLayoutUnified
    │
    ├── layouts/
    │   └── WorkbenchLayoutUnified.vue         ← [v0.7] 专家模式四区壳（IDE 风格）
    │       ├── TitleBar (36px): Logo + 项目 + ModeTabs + 模型选择
    │       ├── WorkbenchLeftPanel             ← 左侧文件树/任务面板
    │       ├── EditorArea (中央)
    │       │   └── TabBar
    │       ├── WorkbenchRightPanel            ← 右侧检查器/上下文
    │       └── WorkbenchBottomPanel           ← 底栏：管线/日志/终端
    │
    ├── components/workbench/                  ← IDE 风格子组件（被 WorkbenchLayoutUnified 引用）
    │   ├── WorkbenchLeftPanel.vue             ← 左侧主面板（文件树 + 任务构建）
    │   ├── WorkbenchRightPanel.vue            ← 右侧检查器
    │   ├── WorkbenchBottomPanel.vue           ← 底栏（管线/日志）
    │   ├── WorkbenchTraeEditorArea.vue        ← Trae 风格编辑区
    │   ├── WorkbenchTraeBottomPanel.vue       ← Trae 风格底栏
    │   ├── FileTree.vue / FileTreeNode.vue
    │   ├── TabBar.vue
    │   ├── TaskPanel.vue / TaskPanelBuilder.vue / TaskPanelChat.vue
    │   ├── PipelinePanel.vue
    │   ├── TerminalPanel.vue
    │   ├── ContextInspector.vue / ContextPicker.vue
    │   ├── AgentBuilder.vue
    │   ├── ChapterList.vue
    │   ├── DiffSuggestion.vue
    │   ├── IndexPanel.vue
    │   ├── SplitPane.vue
    │   └── ToolCard.vue
    │
    ├── components/chat/
    │   └── PresetTemplates.vue                ← [v0.7] 5 张快捷操作卡
    │                                          (continue / check-fs / polish / expand / dialogue)
    │
    ├── components/layout/
    │   ├── WorkbenchModeSwitch.vue            ← [v0.7] 便利/专家 Toggle 控件
    │   ├── ModeTabs.vue                       ← ModeTabs (WorkbenchLayoutUnified 内部)
    │   ├── TopBar.vue                         ← 顶栏
    │   ├── BottomBar.vue                      ← 底栏
    │   ├── StatusBar.vue                      ← 状态栏
    │   └── GlobalSearchModal.vue
    │
    └── WorldBuilderView.vue                   ← 世界观构建器视图
```

**v0.7 已删除的组件**（v0.6 → v0.7 清理）：

| 已删除文件 | 替代 |
|-----------|------|
| `layouts/WorkbenchLayout.vue` | `layouts/WorkbenchLayoutUnified.vue` |
| `layouts/WorkbenchLayoutTrae.vue` | `layouts/WorkbenchLayoutUnified.vue`（合并为统一壳）|
| `components/workbench/WorkbenchTraeLeftPanel.vue` | `components/workbench/WorkbenchLeftPanel.vue`（v0.4+ 已经是统一版本） |

---

## 路由表

| 路由 | 视图 | 说明 |
|------|------|------|
| `/` | HomeView | 首页 — Novel 列表 + 统计 |
| `/import` | ImportView | 导入 ZIP/文件夹 |
| `/packages/:id` | PackageDetailView | 包详情 |
| `/packages/:id/docs/:file` | DocViewerView | 文档阅读 |
| `/packages/:id/graph` | GraphView | 引用关系图 |
| `/settings` | SettingsView | 设置 + AI 配置 |
| `/writing/novels` | NovelManage | [v0.7] 小说列表（写作模块入口）|
| `/writing/packages` | PackageStructure | 写作侧包结构 |
| `/writing/pipeline` | PipelineStatus | 写作管线状态 |
| `/writing/design/:novelId` | PlotDesign | 剧情设计（脱离 novelId 上下文）|
| `/writing/chapter/:novelId` | ChapterWrite | 章节写作（脱离 novelId 上下文）|
| `/writing/:novelId/home` | WritingWorkspaceView | [v0.7] 卡片入口（从 `/writing/:novelId` 迁入）|
| `/writing/:novelId` | DynamicWorkbenchRouter | [v0.7] 双模式路由器（便利/专家）|
| `/writing/:novelId/volume/:n` | VolumeDesignView | 分卷设计 |
| `/writing/:novelId/volume/:n/cast` | CastAssignView | 角色分配 |
| `/writing/:novelId/cast` | CastView | 角色管理 |
| `/writing/:novelId/foreshadows` | ForeshadowView | 伏笔管理 |
| `/writing/:novelId/overview` | DesignOverview | 总纲概览 |
| `/writing/:novelId/chapter/:n/plan` | ChapterPlanView | 章节规划 |
| `/writing/:novelId/chapter/:chapterNum` | ChapterRead | 章节阅读 |
| `/writing/:novelId/trails` | CharacterTrailView | 动线可视化 |
| `/writing/:novelId/audit` | GlobalAuditView | 全局审计 |
| `/workbench-unified` | ExpertModeDirect | [v0.7] 专家模式直达（onMounted 强制 expert）|
| `/workbench` | redirect → `/writing/novels` | [v0.7] 旧工作台入口重定向到小说列表 |
| `/workbench/:novelId` | redirect → `/writing/:novelId` | [v0.7] 旧工作台带 novelId 重定向 |
| `/world-builder` | WorldBuilderView | 世界观构建器 |

> v0.6 旧 `/writing/:novelId` → WritingWorkspaceView 已拆为 `/writing/:novelId/home` 卡片入口 + `/writing/:novelId` 双模式路由器。

---

## 模式切换机制

> [v0.7] 工作台双模式（便利 / 专家）的核心协调器。

### 数据源

**`composables/useWorkbenchMode.ts`** — 全局单例 composable（模块级 `ref`）。

```ts
type WorkbenchMode = 'convenience' | 'expert'
```

| 字段 | 行为 |
|------|------|
| `currentMode` | `Ref<WorkbenchMode>` 模块级单例，组件间共享 |
| `toggleMode()` | 在 `convenience` ↔ `expert` 之间切换 |
| `setMode(mode)` | 强制设置为指定模式（`ExpertModeDirect.onMounted` 用此强制 expert）|

### 持久化

| Key | 类型 | 说明 |
|-----|------|------|
| `shuxia-workbench-mode` | `'convenience' \| 'expert'` | **当前**持久化 key |
| `shuxia-workbench-layout` | `legacy` | **旧** key（v0.7 之前用），首读时自动迁移并删除 |

**迁移表**（旧值 → 新值）：

| 旧值 | 新值 |
|------|------|
| `trae` | `expert` |
| `unified` | `expert` |
| `simple` | `convenience` |
| `default` | `convenience` |
| 未知 | `convenience`（默认）|

### UI 控件

**`components/layout/WorkbenchModeSwitch.vue`** — Naive UI `n-switch` + 两侧文字标签（便利模式 / 专家模式）。两侧文字均可点击直接 setMode，中间 Switch 触发 toggleMode。

### 渲染流程

```
/writing/:novelId
  └─ DynamicWorkbenchRouter
       ├─ 读取 useWorkbenchMode().currentMode
       ├─ convenience → ConvenienceWritingView
       │                  ├─ EditorView (主编辑区)
       │                  ├─ TaskPanelChat (智能助手)
       │                  └─ PresetTemplates (5 张快捷操作卡)
       └─ expert     → WorkbenchLayoutUnified
                       └─ WorkbenchLeftPanel / EditorArea / WorkbenchRightPanel / WorkbenchBottomPanel
```

### 预设操作

**`config/writingPresets.ts`** — 5 个 `{id, label, prompt}` 常量，被 `PresetTemplates.vue` 渲染为卡片：

| id | label | prompt |
|----|-------|--------|
| `continue` | 继续写下一段 | 保持与前文一致的风格和语气 |
| `check-fs` | 检查伏笔 | 检查当前章节未回收或冲突的伏笔 |
| `polish` | 润色文笔 | 润色段落表达更流畅 |
| `expand` | 扩写场景 | 增加细节描写和氛围渲染 |
| `dialogue` | 生成对话 | 为场景生成自然的人物对话 |

---

## Pinia 状态管理层

| Store | 文件 | 职责 |
|-------|------|------|
| `packages` | `stores/packages.ts` | 亚文化包列表、当前包、缓存 |
| `writing` | `stores/writing.ts` | 目录树状态 + 当前 novel/volume/chapter 上下文 + 写作引擎 API 状态 |
| `ui` | `stores/ui.ts` | 全局 UI：侧栏展开、加载态、Toast 队列 |
| `taskPanel` | `stores/taskPanel.ts` | [v0.7] 任务面板状态（planTask / testAgent）+ ChatMessage 历史 |
| `tabStore` | `stores/tabStore.ts` | [v0.7] 多文档编辑 tab 栏 + localStorage 会话恢复 |
| `contextStore` | `stores/contextStore.ts` | 上下文配置：角色锁定 + 权重 + 伏笔移除 + 规则注入 + 快照 |
| `agentStore` | `stores/agentStore.ts` | Agent Builder 状态（对接 /api/v1/settings/agents）|

---

## HTTP 数据流

```
Vue Component
  │ 调用 composables / store actions
  ▼
api/client.ts (axios 实例)
  ├── 请求拦截器：注入 headers、处理 loading
  ├── 响应拦截器：统一错误解析
  │     └── api/error.ts → 结构化错误对象
  │     └── support/feedback.ts → Toast 全局通知
  │
  ▼
Python FastAPI Backend (:8765)
```

**关键约束**：所有 HTTP 调用必须走 `api/client.ts`，禁止组件内直接 `fetch`/`axios`。

---

## Composables 可复用逻辑

| Composable | 文件 | 用途 |
|-----------|------|------|
| `useDebouncedTask` | `composables/useDebouncedTask.ts` | 防抖异步任务 |
| `useKeyboard` | `composables/useKeyboard.ts` | 全局键盘快捷键 |
| `useKeyboardShortcuts` | `composables/useKeyboardShortcuts.ts` | [v0.7] 快捷键注册表 |
| `useRealtimeRules` | `composables/useRealtimeRules.ts` | 实时规则校验 |
| `useToast` | `composables/useToast.ts` | Toast 通知封装 |
| `useInlineAI` | `composables/useInlineAI.ts` | 内联 AI 编辑（编辑器内联建议）|
| `useContextInspector` | `composables/useContextInspector.ts` | 上下文检查器状态 |
| `useLlmStatus` | `composables/useLlmStatus.ts` | LLM 连接状态监控 |
| `useModelRouter` | `composables/useModelRouter.ts` | [v0.7] LLM 模型路由器（Agent 配置 > Chat 选择 > TopBar 默认 > fallback）|
| `useTaskOrchestrator` | `composables/useTaskOrchestrator.ts` | 任务编排器 |
| `useWorkbenchMode` | `composables/useWorkbenchMode.ts` | [v0.7] 工作台模式（便利/专家）单例 + 持久化 |

---

## 共享组件

| 组件 | 文件 | 用途 |
|------|------|------|
| `InlineEditor` | `components/shared/InlineEditor.vue` | 内联编辑通用组件 |
| `WinFormulaChecker` | `components/shared/WinFormulaChecker.vue` | 写作公式检查 |
| `BottomBar` | `components/layout/BottomBar.vue` | 底栏 |
| `SidebarTree` | `components/layout/SidebarTree.vue` | 左侧目录树 |
| `TopBar` | `components/layout/TopBar.vue` | 顶栏 |
| `StatusBar` | `components/layout/StatusBar.vue` | 状态栏 |
| `ModeTabs` | `components/layout/ModeTabs.vue` | WorkbenchLayoutUnified 内的模式 Tab |
| `WorkbenchModeSwitch` | `components/layout/WorkbenchModeSwitch.vue` | [v0.7] 便利/专家切换控件 |
| `GlobalSearchModal` | `components/layout/GlobalSearchModal.vue` | 全局搜索弹窗 |
| `BreadcrumbNav` | `components/BreadcrumbNav.vue` | 面包屑导航 |
| `StatsTopBar` | `components/stats/StatsTopBar.vue` | 统计顶栏 |
| `PresetTemplates` | `components/chat/PresetTemplates.vue` | [v0.7] 5 张快捷操作卡（便利模式顶部）|

---

## 设计系统

| 文件 | 用途 |
|------|------|
| `design/layoutDensity.ts` | 布局密度配置（Data-Dense Dashboard） |
| `config/storageKeys.ts` | localStorage Key 常量 |
| `config/writingPresets.ts` | [v0.7] 快捷操作预设常量 |
| `utils/storage.ts` | 本地存储工具 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.6 | 初始创建：覆盖 19 视图组件树 + 路由表 + Pinia Store + HTTP 数据流 |
| 2026-06-25 | v0.7 | 工作台布局统一：删除 WorkbenchLayout / WorkbenchLayoutTrae / WorkbenchTraeLeftPanel；新增 DynamicWorkbenchRouter / ExpertModeDirect / ConvenienceWritingView / WorkbenchModeSwitch / PresetTemplates / useWorkbenchMode / writingPresets；`/writing/:novelId` 改为双模式路由器，原卡片入口迁至 `/writing/:novelId/home`；`/workbench` 重定向到 `/writing/novels`，新增 `/workbench/:novelId` → `/writing/:novelId`；路由表新增 4 条（writing/packages、writing/pipeline、writing/design/:novelId、writing/chapter/:novelId）；Pinia Store 补充 taskPanel / tabStore / contextStore / agentStore；Composables 补充 useKeyboardShortcuts / useInlineAI / useContextInspector / useLlmStatus / useModelRouter / useTaskOrchestrator / useWorkbenchMode |
