# Tasks: 剧情编排管线 — 索引入口

> 版本: v0.2 | 日期: 2026-06-23 | 来源: spec.md v0.2
> 父计划: plan-v0.6 Phase 2-3

---

## 子 Spec 任务入口

本文件不再独立拆分任务。所有任务在对应的子 spec tasks.md 中。

| 阶段 | 子 Spec | tasks.md 路径 | 任务数 |
|------|---------|---------------|--------|
| P1 | novel-management | `../novel-management/tasks.md` | 见子 spec |
| P1 | outline-design | `../outline-design/tasks.md` | 见子 spec |
| P1 | volume-skeleton | `../volume-skeleton/tasks.md` | 见子 spec |
| P2 | foreshadow-system | `../foreshadow-system/tasks.md` | 见子 spec |
| P2 | character-arc | `../character-arc/tasks.md` | 见子 spec |
| P2 | chapter-plan | `../chapter-plan/tasks.md` | 见子 spec |
| P3 | chapter-writing | `../chapter-writing/tasks.md` | 见子 spec |
| — | context-engine | `../context-engine/tasks.md` | 见子 spec |
| — | review-system | `../review-system/tasks.md` | 见子 spec |
| — | audit-system | `../audit-system/tasks.md` | 见子 spec |

## 全局依赖顺序

```
novel-management
  → outline-design
    → volume-skeleton
      → foreshadow-system
      → character-arc
        → chapter-plan
          → chapter-writing
            → [review-system + audit-system]
```

## 业务规则实施清单（关联子 spec）

| 编号 | 规则 | 负责 Spec |
|------|------|-----------|
| BR-007 | 螺旋门禁 PASS 才进入下一阶段 | writing-pipeline (本索引) |
| BR-009 | 5 轮修正超限 → 人工接管 | review-system |
| BR-011 | 人工审阅不可跳过 | outline-design |

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.2 | 拆分为子 spec 索引入口，任务聚合到各子 spec tasks.md |
| 2026-06-23 | v0.1 | 初始创建 |
