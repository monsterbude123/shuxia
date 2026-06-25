# Spec — IDE 工作台 Trae 布局升级 (ADV)

> **版本**: 0.3.0
> **状态**: approved
> **创建**: 2026-06-24
> **关联**: [ide-workbench-ai-transparency](../04-01-ide-workbench-ai-transparency/spec.md)（v0.2.1 功能层，本 spec 为布局层升级）
> **对标参考**: Trae IDE 实际截图（用户提供）
> **变更性质**: 纯布局重构，不改变 v0.2.1 已实现的功能逻辑

---

## 1. 背景

v0.2.1 实现了 Trae IDE 的**功能范式**（任务面板、Agent Builder、多标签、行内协作），但**布局结构**仍是 VS Code 风格（ActivityBar + 左文件树 + 右检查器 + 底部任务面板）。

用户提供的 Trae IDE 截图显示实际布局为：
- 顶部模式标签栏（实时跟随/智能体/编辑器/代码/文档/设置/浏览器/MCP/终端）
- 左侧任务面板（任务列表 + 状态）
- 中左 Agent 聊天面板（思考过程 + 引用 + 对话）
- 中间编辑器（多文件标签 + 面包屑 + Markdown 内容）
- 右侧文件树（资源管理器）
- 底部终端面板

本 spec 将布局从 VS Code 风格迁移到 Trae IDE 风格。

---

## 2. 布局对比

### 2.1 当前布局 (v0.2.1)

```
─────────────────────────────────────────────────────────────┐
│ TopBar (36px): 品牌 | 项目选择器 | 面包屑 | 模型 | 搜索 | 主题  │
├────┬────────────────────────────────────┬────────────────────┤
│Act │ Sidebar (220px)                    │  MainArea          │
│Bar │ ┌──────────────────────────────┐   │  ┌──────────────┐  │
│48px│ │ 📁 文件归档  [+]  [🔍]       │   │  │ TabBar       │  │
│    │ │ FileTree                     │   │  ├──────────────  │
│ 📁 │ │                              │   │  │ Editor/Graph │  │
│ 🔍 │ │                              │   │  │ Table/Pipe   │  │
│ 🤖 │ │                              │   │  └──────────────┘  │
│ ⚡ │ │                              │   │  ViewSwitcher      │
│ ⚙️ │ └──────────────────────────────┘   │                    │
│ 👤 │                    ResizeHandle     │  ResizeHandle      │
│    │                                     │  RightPanel 360px  │
│    │                                     │  Inspector/Picker  │
├────┴─────────────────────────────────────┴────────────────────
│ TaskPanel (Chat + Builder, 底部)                               │
├───────────────────────────────────────────────────────────────┤
│ BottomBar (28px)                                               │
└───────────────────────────────────────────────────────────────┘
```

### 2.2 目标布局 (Trae IDE 截图)

```
┌─────────────────────────────────────────────────────────────┐
│ TitleBar: ⊞ M | WanGuYuJin_EditProject | 模式标签... | 窗口控制 │
├──────────────┬──────────────────────┬───────────────────────┤
│ TaskPanel    │ AgentChat / Editor   │ FileExplorer          │
│ (左侧)       │                      │ (右侧)                │
│              │                      │                       │
│ + 新任务     │  ┌─ 文件标签栏 ──┐    │  资源管理器            │
│ 任务 24      │  │ EADME.md      │    │  ┌──────────────┐    │
│              │  │ project_rules │    │  │ 文件          │    │
│ ● 任务中断   │  ───────────────┘    │  │ ├ .trae      │    │
│ ● 优化AI...  │                       │  │ ├ 创作正文    │    │
│ ✓ Analyze..  │  ┌─ 面包屑 ──────┐    │  │ │ ├ 百艺系统  │    │
│ ✓ (2) 分析.. │  │ .trae>rules>.. │    │  │ │ └ 丹药...   │    │
│              │  ├ Preview/MD     │    │  │ ├ 工具        │    │
│              │  ├ Markdown 内容   │    │  │ ├ 剧情        │    │
│              │  │               │    │  │ ├ 人物        │    │
│              │  │               │    │  │ └ 世界观      │    │
│              │  └───────────────┘    │  └──────────────┘    │
│              │                       │                       │
│              │  ┌─ 底部面板标签 ─┐    │                       │
│              │  │问题|输出|终端  │    │                       │
│              │  │(base) PS >_    │    │                       │
│              │  └───────────────┘    │                       │
├──────────────┴──────────────────────┴───────────────────────┤
│ StatusBar (28px)                                             │
─────────────────────────────────────────────────────────────┘
```

### 2.3 差异清单

| 区域 | v0.2.1 (当前) | Trae 截图 (目标) | 改动类型 |
|------|-------------|-----------------|---------|
| 顶部栏 | TopBar (品牌+项目+面包屑+模型+搜索+主题) | TitleBar + 模式标签 | **重构** |
| 左侧 | ActivityBar(48px) + Sidebar/FileTree(220px) | TaskPanel (任务列表) | **重构** |
| 中左 | 无 | AgentChat 面板 | **新增** |
| 中间 | MainArea (TabBar + Editor + ViewSwitcher) | Editor (标签+面包屑+内容+底部终端) | **调整** |
| 右侧 | RightPanel/Inspector(360px) | FileExplorer (文件树) | **位置交换** |
| 底部 | TaskPanel (Chat+Builder) + BottomBar(28px) | 底部终端面板 + StatusBar | **重构** |

---

## 3. 组件映射

### 3.1 保留组件（仅调整位置）

| 组件 | 原位置 | 新位置 | 说明 |
|------|--------|--------|------|
| `FileTree.vue` | 左侧 Sidebar | 右侧 FileExplorer | 位置交换 |
| `TaskPanel.vue` | 底部 | 左侧 TaskPanel | 位置交换 |
| `TabBar.vue` | MainArea 顶部 | Editor 顶部 | 保留 |
| `EditorView.vue` | MainArea 中心 | Editor 中心 | 保留 |
| `ContextInspector.vue` | 右侧 | 暂移除（P2 恢复） | 功能合并到 AgentChat |
| `BottomBar.vue` | 最底部 | StatusBar | 简化 |

### 3.2 新增组件

| 组件 | 位置 | 说明 |
|------|------|------|
| `ModeTabs.vue` | TitleBar 中心 | 模式标签栏（实时跟随/智能体/编辑器/...） |
| `AgentChat.vue` | 中左 | Agent 聊天面板（思考过程+引用+对话） |
| `TerminalPanel.vue` | Editor 底部 | 终端面板 |

### 3.3 移除/废弃组件

| 组件 | 原因 |
|------|------|
| `ActivityBar.vue` | Trae 风格无 ActivityBar |
| `ViewSwitcher` (底部视图切换) | 合并到 ModeTabs |
| `RightPanel` (Inspector/Picker) | P2 恢复，v0.3 暂移除 |

---

## 4. 布局规格

### 4.1 TitleBar

```
高度: 36px (含窗口控制区)
结构: [Logo+项目名] [模式标签组] [窗口控制]
模式标签: 实时跟随 | 智能体 | 编辑器 | 代码 | 文档 | 设置 | 浏览器 | MCP | 终端
当前激活: 编辑器 (高亮)
```

### 4.2 TaskPanel (左侧)

```
宽度: 260px (可拖拽 200-400px)
结构:
  - Header: "+ 新任务 Ctrl+Alt+N" + 任务计数
  - 任务列表 (可滚动):
    - 每项: 状态图标 + 标题 + 时间戳
    - 状态: ✓ 完成 / ● 进行中 / ○ 等待 / ✗ 失败
  - 支持折叠/展开
```

### 4.3 AgentChat (中左)

```
宽度: 320px (可拖拽 240-480px)
结构:
  - Header: Agent 名称 + 图标
  - 消息列表 (可滚动):
    - Agent 消息: 头像 + 思考过程 + 引用 + 内容
    - 用户消息: 右对齐气泡
  - 输入区: "@Agent 名称" + 输入框 + 发送按钮
  - 支持 /plan /spec 等斜杠命令
```

### 4.4 Editor (中心)

```
flex: 1 (自适应剩余空间)
结构:
  - 文件标签栏 (顶部): 多文件标签 + 关闭按钮
  - 面包屑导航: .trae > rules > project_rules.md
  - 工具栏: Preview / Markdown 切换
  - 内容区: Markdown 编辑器 / 其他视图
  - 底部面板 (可折叠):
    - 标签: 问题 | 输出 | 调试控制台 | 终端 | Claude Code | 书签
    - 终端: PowerShell 终端
```

### 4.5 FileExplorer (右侧)

```
宽度: 260px (可拖拽 200-400px)
结构:
  - Header: "资源管理器" + 操作图标
  - 文件树 (可滚动):
    - 嵌套文件夹 (无限层级)
    - 文件图标 + 名称
    - 展开/折叠
    - 右键菜单
```

### 4.6 StatusBar (底部)

```
高度: 24px
结构: [分支] [错误/警告] [光标位置] [编码] [语言]
```

---

## 5. 交互规格

### 5.1 面板拖拽

- 所有面板宽度可拖拽调整
- TaskPanel: 200-400px
- AgentChat: 240-480px
- FileExplorer: 200-400px
- 拖拽时显示预览线

### 5.2 面板折叠

- TaskPanel: 可完全折叠（隐藏）
- AgentChat: 可完全折叠（隐藏）
- FileExplorer: 可完全折叠（隐藏）
- 底部终端: 可折叠/展开

### 5.3 模式切换

- 点击模式标签切换主视图
- 编辑器模式: 显示 Editor + AgentChat + FileExplorer
- 智能体模式: 显示 AgentChat (全宽) + TaskPanel
- 终端模式: 显示 Terminal (全宽)

### 5.4 文件操作

- 双击文件树中的文件 → 在 Editor 中打开新标签
- 拖拽文件到文件夹 → 移动文件
- 右键文件 → 上下文菜单 (新建/重命名/删除/复制/移动)

---

## 6. 实现策略

### 6.1 渐进迁移

不一次性重构整个布局，而是分阶段迁移：

**Phase 1: 布局骨架**
- 新建 `WorkbenchLayoutTrae.vue` (替代 `WorkbenchLayout.vue`)
- 实现 TitleBar + ModeTabs
- 实现三栏布局 (TaskPanel | AgentChat+Editor | FileExplorer)
- 实现 StatusBar

**Phase 2: 组件迁移**
- 迁移 FileTree 到右侧
- 迁移 TaskPanel 到左侧
- 新建 AgentChat 组件
- 新建 TerminalPanel 组件

**Phase 3: 交互完善**
- 实现面板拖拽
- 实现面板折叠
- 实现模式切换
- 实现文件操作

### 6.2 兼容性

- 保留 `WorkbenchLayout.vue` 作为 fallback
- 通过路由参数或设置切换布局风格
- 默认使用 Trae 布局

---

## 7. 验收标准

### 7.1 布局结构

- [ ] **AC-01** TitleBar 显示模式标签，当前激活标签高亮
- [ ] **AC-02** 左侧 TaskPanel 显示任务列表，支持折叠
- [ ] **AC-03** 中左 AgentChat 显示对话，支持输入
- [ ] **AC-04** 中心 Editor 显示文件标签 + 面包屑 + 内容
- [ ] **AC-05** 右侧 FileExplorer 显示文件树，支持展开/折叠
- [ ] **AC-06** 底部 Terminal 显示终端，可折叠
- [ ] **AC-07** StatusBar 显示状态信息

### 7.2 交互

- [ ] **AC-08** 所有面板宽度可拖拽调整
- [ ] **AC-09** 所有面板可折叠/展开
- [ ] **AC-10** 模式标签切换主视图
- [ ] **AC-11** 双击文件树文件在 Editor 中打开
- [ ] **AC-12** 文件树支持右键菜单

### 7.3 非功能

- [ ] **AC-N-01** `npm run typecheck` 0 error
- [ ] **AC-N-02** E2E 测试通过
- [ ] **AC-N-03** 布局响应式，最小宽度 1200px

---

## 8. 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| 布局重构影响现有功能 | HIGH | 保留旧布局作为 fallback，渐进迁移 |
| AgentChat 组件复杂度高 | MEDIUM | 先实现基础对话，再迭代思考过程/引用 |
| 终端集成技术难度 | MEDIUM | 使用 xterm.js 或 iframe 嵌入 |
| 面板拖拽性能 | LOW | 使用 CSS transform + requestAnimationFrame |

---

## 9. 变更记录

| 日期 | 版本 | 变更 | 作者 |
|------|------|------|------|
| 2026-06-24 | 0.3.0 | 初始草稿：基于 Trae IDE 截图的布局升级 spec | AI Spec-Writer |
