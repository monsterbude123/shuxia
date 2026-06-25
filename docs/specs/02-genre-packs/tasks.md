# Tasks: 题材包系统

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：数据层 + 预置包加载

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| G1.1 | 🔴RED 测试: YAML 题材包加载 + 字段校验 | 2h | 🔴 | 4 预置包完整加载 + taboos/style/anti schema |
| G1.2 | 🔴RED 测试: 题材包 CRUD | 2h | 🔴 | 创建/获取/列表/更新/删除 + ID 重复校验 |
| G1.3 | 🟢GREEN 实现: genre_pack_service + YAML 解析 | 3h | 🟢 | 预置包加载 + 自定义包 CRUD |
| G1.4 | 🟢GREEN 实现: 题材包路由 | 2h | 🟢 | GET list/by id/POST/PUT/DELETE/validate |

### 阶段二：上下文引擎集成

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| G2.1 | 🔴RED 测试: T0 层加载题材 taboos | 1h | 🔴 | taboos 列表正确传递 |
| G2.2 | 🟢GREEN 实现: T0 硬约束集成题材包 | 2h | 🟢 | 从 genre_pack_id 加载 + exemption 支持 |

### 阶段三：前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| G3.1 | 🟢GREEN 实现: GenrePackManager 列表 + 详情 | 3h | 🟢 | 卡片列表 + YAML 详情预览 |
| G3.2 | 🟢GREEN 实现: 题材包编辑器 | 3h | 🟢 | 表单编辑 tabs/anti/style + YAML 实时预览 |
| G3.3 | 🟢GREEN 实现: 小说创建 Step1 题材选择联动 | 2h | 🟢 | 与 novel-management 集成 |

---

## 依赖顺序

```
G1.1 → G1.2 → G1.3 → G1.4
                      ↓
                G2.1 → G2.2
                      ↓
          G3.1 → G3.2 → G3.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
