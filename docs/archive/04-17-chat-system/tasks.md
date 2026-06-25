# Tasks: 对话系统

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：数据层

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| H1.1 | 🔴RED 测试: chat_logs 表 + session 分组查询 | 2h | 🔴 | 按 novel_id+session_id 分组 + 分页 |
| H1.2 | 🟢GREEN 实现: chat 路由 | 2h | 🟢 | sessions list / by id / delete |

### 阶段二：前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| H2.1 | 🟢GREEN 实现: ChatHistory 面板 | 3h | 🟢 | 时间倒序 + 摘要 + 展开 |
| H2.2 | 🟢GREEN 实现: ChatDetail 视图 | 2h | 🟢 | 聊天气泡 + Markdown 渲染 |
| H2.3 | 🟢GREEN 实现: 分页增量加载 + 虚拟滚动 | 2h | 🟢 | vue-virtual-scroller + 上拉加载更多 |

---

## 依赖顺序

```
H1.1 → H1.2
        ↓
  H2.1 → H2.2 → H2.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
