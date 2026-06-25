# Tasks: 章节写作

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：数据层 + SSE 基础

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| W1.1 | 🔴RED 测试: chapters/drafts/reviews 表 CRUD | 2h | 🔴 | 三表联动 + 外键级联 |
| W1.2 | 🔴RED 测试: SSE 流式章节生成 | 2h | 🔴 | chunk 事件 + 自动落库 chapter_drafts |
| W1.3 | 🟢GREEN 实现: chapter write SSE 端点 | 3h | 🟢 | 10 步管线事件流 |

### 阶段二：LangGraph 管线

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| W2.1 | 🔴RED 测试: ChapterWritingGraph 节点单元 | 3h | 🔴 | mock LLM + 每节点 State 验证 |
| W2.2 | 🟢GREEN 实现: 10 步节点定义 | 4h | 🟢 | 门禁→上下文→节拍→伏笔→文风→生成→审查→修正→再审查→定稿 |
| W2.3 | 🟢GREEN 实现: 5 轮修正循环 | 3h | 🟢 | revision_loop.py + 轮次递增策略 |

### 阶段三：断点续写

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| W3.1 | 🔴RED 测试: LangGraph checkpoint 保存/恢复 | 2h | 🔴 | 中断→恢复→State 一致 |
| W3.2 | 🟢GREEN 实现: resume 端点 | 2h | 🟢 | checkpoint 加载 + 继续执行 |

### 阶段四：前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| W4.1 | 🟢GREEN 实现: ChapterWritingView SSE 流式渲染 | 4h | 🟢 | EventSource + 10 步进度条 |
| W4.2 | 🟢GREEN 实现: 审查结果展示 | 2h | 🟢 | 6 维得分面板 + 修正按钮 |
| W4.3 | 🟢GREEN 实现: 人工接管面板 | 2h | 🟢 | 手动编辑 + 再审查触发 |
| W4.4 | 🟢GREEN 实现: DOC SYNC GATE 指示灯 | 1h | 🟢 | 三项检查状态 |

---

## 依赖顺序

```
W1.1 → W1.2 → W1.3
                ↓
          W2.1 → W2.2 → W2.3
                          ↓
                    W3.1 → W3.2
                          ↓
          W4.1 → W4.2 → W4.3 → W4.4
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
