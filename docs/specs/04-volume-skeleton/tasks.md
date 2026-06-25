# Tasks: 分卷骨架

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：数据层 + CRUD

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| V1.1 | 🔴RED 测试: volume_skeletons + chapter_cast CRUD | 2h | 🔴 | 唯一约束(novel_id,volume_number) + 外键级联 |
| V1.2 | 🟢GREEN 实现: 分卷 CRUD 路由 | 3h | 🟢 | POST generate/GET/PUT/GET list/sort |
| V1.3 | 🟢GREEN 实现: chapter_cast CRUD 路由 | 2h | 🟢 | GET/PUT cast + POST cast-assign AI 建议 |

### 阶段二：校验服务

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| V2.1 | 🔴RED 测试: 卷间主题演进校验 | 2h | 🔴 | 独立主题/钩子链/高潮分布 |
| V2.2 | 🟢GREEN 实现: volume_validator | 2h | 🟢 | 三项校验规则 + 结果结构体 |

### 阶段三：前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| V3.1 | 🟢GREEN 实现: VolumeDesignView 骨架 + 拖拽排序 | 4h | 🟢 | vue-draggable + sort 端点 |
| V3.2 | 🟢GREEN 实现: 主题演进校验可视化 | 2h | 🟢 | 标红/标黄提示 |
| V3.3 | 🟢GREEN 实现: CastAssignView 角色矩阵 | 3h | 🟢 | 矩阵开关 + 行/列计数 + AI 建议 |

---

## 依赖顺序

```
V1.1 → V1.2 → V1.3
              ↓
        V2.1 → V2.2
              ↓
  V3.1 → V3.2 → V3.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 从 writing-pipeline §二 拆分独立 |
