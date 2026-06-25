# Tasks: 角色弧光

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：数据层 + CRUD

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| A1.1 | 🔴RED 测试: character_arcs CRUD 全流程 | 2h | 🔴 | 创建/获取/更新/删除，唯一约束(novel_id,character_name,volume) |
| A1.2 | 🟢GREEN 实现: 弧光 CRUD 路由 | 2h | 🟢 | GET list/GET by id/POST/PUT/DELETE |

### 阶段二：AI 建议 + 验证

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| A2.1 | 🔴RED 测试: AI 弧光建议生成 | 2h | 🔴 | mock LLM + 验证 ≥3 个事件 |
| A2.2 | 🟢GREEN 实现: suggest 端点 | 2h | 🟢 | AI 生成 + 章号范围约束 |
| A2.3 | 🔴RED 测试: 章号交叉引用验证 | 2h | 🔴 | 章号存在性/顺序/卷范围 |
| A2.4 | 🟢GREEN 实现: arc_validator | 2h | 🟢 | 三项验证 + validate 端点 |

### 阶段三：前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| A3.1 | 🟢GREEN 实现: CastView 弧光编辑 Tab | 3h | 🟢 | 角色选择 + 弧光类型 + 时间线编辑 |
| A3.2 | 🟢GREEN 实现: ArcEditor 可视化组件 | 3h | 🟢 | ECharts 曲线 + 节点交互 + AI 建议按钮 |
| A3.3 | 🟢GREEN 实现: 验证结果面板 | 1h | 🟢 | issue 列表 + 一键跳转到问题 |

---

## 依赖顺序

```
A1.1 → A1.2
          ↓
    A2.1 → A2.2
    A2.3 → A2.4
          ↓
    A3.1 → A3.2 → A3.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 从 writing-pipeline §三 拆分独立 |
