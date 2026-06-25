# CODEMAP: Frontend — 组件树 + 路由 + 数据流

> 文件: `docs/CODEMAPS/frontend-overview.md`
> 版本: v0.6 | 日期: 2026-06-23 | 覆盖: `frontend/src/` 全部模块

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
    ├── WritingWorkspaceView.vue               ← [v0.6] IDE 工作台壳（ADR-100 四区域）
    │   ├── TopBar.vue                         ← 项目选择器 + 面包屑 + 全局操作
    │   ├── SidebarTree.vue                    ← 左侧目录树（ADR-101）
    │   │   └── 7 层树：总纲→分卷→角色→伏笔→章节→世界观→动线
    │   ├── BottomBar.vue                      ← 底栏：管线状态 / 日志
    │   ├── <router-view />                    ← 主内容区 Tab
    │   │   ├── DesignOverview.vue             ← 总纲 + 维度映射
    │   │   ├── PlotDesign.vue                 ← 剧情设计分步生成
    │   │   ├── VolumeDesignView.vue           ← 分卷骨架编辑
    │   │   ├── CastAssignView.vue             ← 分卷角色分配矩阵
    │   │   ├── CastView.vue                   ← 角色关系图 + 弧光编辑
    │   │   │   └── CastPanel.vue              ← 角色面板子组件
    │   │   ├── ForeshadowView.vue             ← 伏笔追踪全览
    │   │   │   └── ForeshadowPanel.vue        ← 伏笔面板子组件
    │   │   ├── ChapterPlanView.vue            ← 章节 8 维模板编辑
    │   │   ├── ChapterWrite.vue               ← 章节写作（SSE 流式）
    │   │   ├── ChapterRead.vue                ← 章节阅读
    │   │   │   └── ChapterList.vue            ← 章节列表子组件
    │   │   ├── CharacterTrailView.vue         ← [待开发] 角色动线可视化
    │   │   ├── PipelineStatus.vue             ← 管线状态面板
    │   │   │   └── PipelinePanel.vue          ← 管线面板子组件
    │   │   ├── GlobalAuditView.vue            ← 全局审计面板
    │   │   ├── NovelManage.vue                ← 小说管理 + 创建弹窗
    │   │   ├── PackageStructure.vue           ← 包结构视图
    │   │   ├── ChatLog.vue                    ← AI 对话历史
    │   │   └── OutlineTree.vue                ← 大纲树视图
    │   └── [右侧面板]
    │       └── AI Chat / 审查面板 / 上下文查看器
    │
    └── WorldBuilderView.vue                   ← 世界观构建器视图
```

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
| `/writing/:novelId` | WritingWorkspaceView | IDE 写作工作台 |
| `/world-builder` | WorldBuilderView | 世界观构建器 |

**写作工作台子路由（v0.6）：**

| 子路由 | 视图 | 说明 |
|--------|------|------|
| `overview` | DesignOverview | 总纲概览 |
| `plot-design` | PlotDesign | 剧情设计 |
| `volume/:n` | VolumeDesignView | 分卷设计 |
| `volume/:n/cast` | CastAssignView | 角色分配 |
| `cast` | CastView | 角色管理 |
| `foreshadows` | ForeshadowView | 伏笔管理 |
| `chapter/:n/plan` | ChapterPlanView | 章节规划 |
| `chapter/:n/write` | ChapterWrite | 章节写作 |
| `chapter/:n/read` | ChapterRead | 章节阅读 |
| `trails` | CharacterTrailView | 动线可视化 |
| `pipeline` | PipelineStatus | 管线状态 |
| `audit` | GlobalAuditView | 全局审计 |
| `manage` | NovelManage | 小说管理 |

---

## Pinia 状态管理层

| Store | 文件 | 职责 |
|-------|------|------|
| `packages` | `stores/packages.ts` | 亚文化包列表、当前包、缓存 |
| `writing` | `stores/writing.ts` | **v0.6** 目录树状态 + 当前 novel/volume/chapter 上下文 |
| `ui` | `stores/ui.ts` | 全局 UI：侧栏展开、加载态、Toast 队列 |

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
| `useRealtimeRules` | `composables/useRealtimeRules.ts` | 实时规则校验 |
| `useToast` | `composables/useToast.ts` | Toast 通知封装 |

---

## 共享组件

| 组件 | 文件 | 用途 |
|------|------|------|
| `InlineEditor` | `components/shared/InlineEditor.vue` | 内联编辑通用组件 |
| `WinFormulaChecker` | `components/shared/WinFormulaChecker.vue` | 写作公式检查 |
| `BottomBar` | `components/layout/BottomBar.vue` | 底栏 |
| `SidebarTree` | `components/layout/SidebarTree.vue` | 左侧目录树 |
| `TopBar` | `components/layout/TopBar.vue` | 顶栏 |
| `BreadcrumbNav` | `components/BreadcrumbNav.vue` | 面包屑导航 |
| `StatsTopBar` | `components/stats/StatsTopBar.vue` | 统计顶栏 |

---

## 设计系统

| 文件 | 用途 |
|------|------|
| `design/layoutDensity.ts` | 布局密度配置（Data-Dense Dashboard） |
| `config/storageKeys.ts` | localStorage Key 常量 |
| `utils/storage.ts` | 本地存储工具 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.6 | 初始创建：覆盖 19 视图组件树 + 路由表 + Pinia Store + HTTP 数据流 |
