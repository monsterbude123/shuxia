# Spec: 剧情编排管线 — 总索引

> 版本: v0.2 | 日期: 2026-06-23 | 状态: 拆分为子 spec
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md)
> 关联: skill-novel-engine SKILL.md §2

---

## 目标

本 spec 是剧情编排管线的**总入口索引**。v0.1 时覆盖了 5 个独立功能域（总纲/分卷/弧光/8维模板/门禁），v0.2 按 fullstack 粒度标准拆分为 7 个独立子 spec。

## 子 Spec 索引

| 阶段 | 子 Spec | 状态 | 覆盖 |
|------|---------|------|------|
| P1 骨架搭建 | [novel-management](../novel-management/spec.md) | 待实现 | novels CRUD、小说创建、映射预览 |
| P1 骨架搭建 | [outline-design](../outline-design/spec.md) | 待实现 | outlines 表、7步 AI 管线、人工审阅门禁 |
| P1 骨架搭建 | [volume-skeleton](../volume-skeleton/spec.md) | 待实现 | 分卷骨架、角色分配矩阵、拖拽排序 |
| P2 剧情编织 | [foreshadow-system](../foreshadow-system/spec.md) | 待实现 | 伏笔播种、比例约束、状态追踪 |
| P2 剧情编织 | [character-arc](../character-arc/spec.md) | 待实现 | 弧光 CRUD、AI 建议、可视化 |
| P2 剧情编织 | [chapter-plan](../chapter-plan/spec.md) | 待实现 | 8维模板、伏笔标记、可能性枚举 |
| P3 细节降噪 | [chapter-writing](../chapter-writing/spec.md) | 待实现 | 10步写作管线、6维审查、断点续写 |

## 引擎支撑 Spec

| 功能域 | Spec | 说明 |
|--------|------|------|
| 上下文构建 | [context-engine](../context-engine/spec.md) | T0-T3 四层洋葱模型 |
| 审查系统 | [review-system](../review-system/spec.md) | 6维审查 + 5轮修正 |
| 全局审计 | [audit-system](../audit-system/spec.md) | 5类审计 + 一致性校验 |

## 依赖顺序

```
novel-management → outline-design → volume-skeleton
                                         ↓
              foreshadow-system ← character-arc → chapter-plan
                   ↓                                    ↓
              context-engine ← ─ ─ ─ ─ chapter-writing
                   ↓                    ↓
              review-system        audit-system
```

## 门禁链

| Phase | 子 Spec | 门禁 |
|-------|---------|------|
| P0 | novel-management | 小说创建 + 映射预览完成 |
| P1 | outline-design | 总纲设计 + 人工审阅 PASS |
| P1 | volume-skeleton | 分卷骨架 + 角色分配矩阵完成 |
| P2 | foreshadow-system | 伏笔覆盖度 ≥ 70% |
| P2 | character-arc | 弧光章号一致性验证 PASS |
| P2 | chapter-plan | WinFormula 门禁 PASS |
| P3 | chapter-writing | DOC SYNC GATE + 审查 PASS |

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.2 | 按 fullstack 粒度标准拆分：5 功能域 → 7 子 spec + 3 引擎支撑 spec |
| 2026-06-23 | v0.1 | 初始创建：总纲→分卷→角色→章节单文件 spec |
