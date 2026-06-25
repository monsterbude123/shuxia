# Tasks: IDE 工作台

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：布局框架

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| I1.1 | 🟢GREEN 实现: IDELayout 四区域布局 | 4h | 🟢 | TopBar + 左侧栏 + 主区 + 右侧面板 + BottomBar |
| I1.2 | 🟢GREEN 实现: 左侧栏/右侧面板折叠动画 | 2h | 🟢 | CSS transition + toggle 状态 |
| I1.3 | 🟢GREEN 实现: RouterView 路由集成 | 2h | 🟢 | 基于目录树节点的路由映射 |

### 阶段二：目录树 + 命令面板

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| I2.1 | 🟢GREEN 实现: NovelTree 7 层目录树 | 4h | 🟢 | 树形组件 + 状态图标 + 虚拟滚动 |
| I2.2 | 🟢GREEN 实现: 章节拖拽排序 | 2h | 🟢 | vue-draggable + volume-skeleton 集成 |
| I2.3 | 🟢GREEN 实现: CommandPalette Ctrl+K | 3h | 🟢 | fuse.js 模糊搜索 + 键盘导航 |
| I2.4 | 🟢GREEN 实现: GlobalSearch 全局搜索 | 3h | 🟢 | 跨模块并行搜索 + 防抖 |

### 阶段三：BottomBar + 状态管理

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| I3.1 | 🟢GREEN 实现: BottomBar 状态栏 | 2h | 🟢 | LLM 状态/通知/字数/保存状态 |
| I3.2 | 🟢GREEN 实现: workspace Pinia store | 2h | 🟢 | 区域折叠/当前小说/通知队列 |

---

## 依赖顺序

```
I1.1 → I1.2 → I1.3
              ↓
  I2.1 → I2.2 → I2.3 → I2.4
              ↓
        I3.1 → I3.2
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
