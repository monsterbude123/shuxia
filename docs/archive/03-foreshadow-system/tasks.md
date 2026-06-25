# Tasks: 伏笔系统

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：数据层 + 比例算法

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| F1.1 | 🔴RED 测试: foreshadows CRUD + 状态机流转 | 2h | 🔴 | planted→triggered→resolved 单向 |
| F1.2 | 🔴RED 测试: 比例算法 N=100 时卷分布 | 1h | 🔴 | 40/20/20/15/5 精确验证 |
| F1.3 | 🔴RED 测试: 分类分布 ±5% 容差 | 1h | 🔴 | character/event/worldbuilding/emotional 比例 |
| F1.4 | 🟢GREEN 实现: foreshadows CRUD 路由 + 状态机 | 3h | 🟢 | 含 stats 端点 |
| F1.5 | 🟢GREEN 实现: 比例算法 + 分类约束 | 2h | 🟢 | foreshadow_service.py |

### 阶段二：播种计划 + 关联

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| F2.1 | 🔴RED 测试: AI 播种计划生成 | 2h | 🔴 | mock LLM + 验证比例约束 |
| F2.2 | 🟢GREEN 实现: generate-plan 端点 | 2h | 🟢 | AI 生成 + 比例校验 |
| F2.3 | 🟢GREEN 实现: 与 volume-skeleton 关联校验 | 2h | 🟢 | planted_chapter 范围校验 |

### 阶段三：前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| F3.1 | 🟢GREEN 实现: ForeshadowList 过滤列表 | 2h | 🟢 | 状态/分类/卷 三条件 |
| F3.2 | 🟢GREEN 实现: ForeshadowPlan 比例图表 | 3h | 🟢 | ECharts 柱状图 + 饼图 |
| F3.3 | 🟢GREEN 实现: 章节伏笔标记组件 (★/→/✓) | 2h | 🟢 | 与 chapter-plan 视图集成 |

---

## 依赖顺序

```
F1.1 → F1.2 → F1.3 → F1.4 → F1.5
                            ↓
                      F2.1 → F2.2 → F2.3
                                      ↓
                      F3.1 → F3.2 → F3.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
