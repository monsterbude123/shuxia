# Tasks: 总纲设计

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：数据层 + SSE 基础

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| O1.1 | 🔴RED 测试: outlines 表 CRUD 流程 | 2h | 🔴 | 创建/获取/更新，唯一约束 novel_id |
| O1.2 | 🔴RED 测试: SSE 流式生成 + 自动落库 | 2h | 🔴 | SSE 完成后 outlines 有完整数据 |
| O1.3 | 🟢GREEN 实现: outlines CRUD 路由 | 2h | 🟢 | POST generate/GET/PUT |
| O1.4 | 🟢GREEN 实现: SSE 流式端点 | 3h | 🟢 | 7 事件类型 + step_outputs 聚合 |

### 阶段二：LangGraph 管线

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| O2.1 | 🔴RED 测试: PlotDesignGraph 节点单元测试 | 3h | 🔴 | 每节点 mock LLM + 验证 State 传递 |
| O2.2 | 🟢GREEN 实现: 7 步节点定义 | 4h | 🟢 | 核心创意→大纲→主题→拆分→节拍→高潮→确认 |
| O2.3 | 🟢GREEN 实现: interrupt_before 每步门禁 | 2h | 🟢 | LangGraph interrupt + 审阅路由 |

### 阶段三：前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| O3.1 | 🟢GREEN 实现: DesignOverview 总纲概要视图 | 2h | 🟢 | 卷数/部数/主线 + 生成按钮 |
| O3.2 | 🟢GREEN 实现: PlotDesign SSE 流式渲染 | 4h | 🟢 | EventSource 消费 + 7 事件类型处理 |
| O3.3 | 🟢GREEN 实现: 人工审阅面板 | 3h | 🟢 | 通过/驳回(附反馈)/编辑后通过 |
| O3.4 | 🟢GREEN 实现: OutlineEditor Markdown 编辑 | 2h | 🟢 | Markdown 渲染 + 保存 |

---

## 依赖顺序

```
O1.1 → O1.2 → O1.3 → O1.4
                      ↓
                O2.1 → O2.2 → O2.3
                                ↓
                O3.1 → O3.2 → O3.3 → O3.4
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 从 writing-pipeline §一 拆分独立 |
