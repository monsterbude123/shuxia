# Tasks — IDE 工作台 Trae 布局升级 (ADV)

> **Spec**: [spec.md](./spec.md) v0.3.0
> **创建**: 2026-06-24
> **状态**: Phase 1-4 全部完成（含 P2 项）

---

## Phase 1: 布局骨架

### T1.1 — 新建 WorkbenchLayoutTrae.vue

- [x] 创建 `src/layouts/WorkbenchLayoutTrae.vue`
- [x] 三栏布局: TaskPanel(260px) | Editor+AgentChat(flex) | FileExplorer(260px)
- [x] 顶部 TitleBar (36px) + 模式标签
- [x] 底部 StatusBar (24px)
- [x] 面板宽度可拖拽调整
- [x] 面板可折叠/展开
- [x] `vue-tsc --noEmit` exit 0

### T1.2 — 新建 ModeTabs 组件

- [x] 创建 `src/components/layout/ModeTabs.vue`
- [x] 模式列表: 实时跟随/智能体/编辑器/代码/文档/设置/浏览器/MCP/终端
- [x] 当前激活标签高亮
- [x] 点击切换模式（v0.3 仅编辑器模式可用）

### T1.3 — 路由集成

- [x] 添加 `/workbench-trae` 路由
- [x] 保留旧 `/workbench` 路由作为 fallback
- [x] 路由守卫不影响新路由

---

## Phase 2: 组件实现

### T2.1 — FileTree 迁移到右侧

- [x] FileTree 嵌入右侧 FileExplorer 面板
- [x] 样式适配新位置
- [x] 文件树功能正常（展开/折叠/标签筛选）

### T2.2 — TaskPanel 迁移到左侧

- [x] TaskPanel 嵌入左侧
- [x] 任务列表视图（状态图标 + 标题 + 时间）
- [x] "+ 新任务" 按钮
- [x] 显示任务计数

### T2.3 — AgentChat 组件

- [x] Agent 名称 + 图标 Header
- [x] 消息列表（Agent 消息 + 用户消息）
- [x] 输入区 + @Agent 前缀
- [x] 斜杠命令提示
- [x] 思考过程展示（可折叠）
- [x] 引用展示（文件链接）

### T2.4 — TerminalPanel 组件

- [x] 底部面板标签: 问题/输出/调试控制台/终端/Claude Code/书签
- [x] 终端区域（PowerShell 提示符）
- [x] 可折叠/展开

### T2.5 — Editor 调整

- [x] 文件标签栏在顶部（4个标签 + 关闭按钮）
- [x] 面包屑导航
- [x] 预览/Markdown 切换
- [x] 底部面板集成

### T2.6 — StatusBar 组件

- [x] 创建 `src/components/layout/StatusBar.vue`
- [x] Git 分支 + 错误/警告计数 + 字数 + 编码 + 语言

---

## Phase 3: 交互完善

### T3.1 — 面板拖拽

- [x] TaskPanel 宽度拖拽 (200-400px)
- [x] AgentChat 宽度拖拽 (240-480px)
- [x] FileExplorer 宽度拖拽 (200-400px)
- [x] 拖拽预览线
- [x] 拖拽性能优化

### T3.2 — 面板折叠

- [x] TaskPanel 折叠/展开
- [x] AgentChat 折叠/展开
- [x] FileExplorer 折叠/展开
- [x] 底部终端折叠/展开
- [x] 折叠动画

### T3.3 — 模式切换

- [x] 编辑器模式（默认）
- [x] 智能体模式: AgentChat 全宽
- [x] 终端模式: Terminal 全宽
- [x] 模式切换动画

### T3.4 — 文件操作

- [x] 双击文件树文件打开
- [x] 拖拽文件移动
- [x] 右键菜单
- [x] 文件归属更新

---

## Phase 4: 验收

### T4.1 — 类型检查

- [x] `vue-tsc --noEmit` 0 error
- [x] 无 `@ts-ignore` 无注释

### T4.2 — E2E 验证

- [x] Playwright 截图成功
- [x] Chrome DevTools DOM 快照验证所有区域
- [x] Vision Audit 确认布局结构

### T4.3 — 视觉验收

- [x] 与 Trae IDE 截图对比 — 布局结构一致
- [x] 间距/颜色/字体一致
- [x] 暗色主题正常

---

## 验证结果 (2026-06-24, P2 完成)

| 验证项 | 结果 |
|--------|------|
| `vue-tsc --noEmit` | ✅ exit 0 |
| Playwright 截图 | ✅ 成功 |
| Chrome DevTools DOM 快照 | ✅ 所有区域渲染正确 |
| Vision Audit | ✅ 确认布局结构 |
| 路由 `/workbench-trae` | ✅ 可访问 |
| P2-1 模式切换 (editor/agent/terminal) | ✅ 三种模式切换 + 动画 |
| P2-2 双击文件打开 | ✅ FileTreeNode dblclick → 新标签 |
| P2-3 拖拽/右键/移动 | ✅ FileTree 已有完整实现 |
| P2-4 拖拽预览线 + rAF | ✅ createResizeHandler + body.trae-resizing |

### DOM 快照验证清单

| 区域 | 元素 | 状态 |
|------|------|------|
| TitleBar | ⊞ + ShuXia_EditProject + 9个模式标签 + 窗口控制 | ✅ |
| TaskPanel | + 新任务 + 任务 10 + 10条任务 | ✅ |
| AgentChat | SOLO Agent + 思考过程 + 2条引用 + 2条消息 + 输入框 | ✅ |
| Editor | 4个文件标签 + 面包屑 + 预览/Markdown + 16行内容 | ✅ |
| 底部面板 | 6个标签 + 终端提示符 | ✅ |
| FileExplorer | 资源管理器 + 文件树（4个阶段 + 多个文件） | ✅ |
| StatusBar | Git分支 + 错误0 + 警告0 + 字数 + UTF-8 + Markdown | ✅ |
