# Tasks: 上下文引擎

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：T0-T1 基础层

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| C1.1 | 🔴RED 测试: T0 硬约束加载 | 2h | 🔴 | taboos + character_anchors + constitution |
| C1.2 | 🔴RED 测试: 触发词注册 + T1 匹配 | 2h | 🔴 | 三种 context_mode + 优先级排序 |
| C1.3 | 🟢GREEN 实现: T0 硬约束加载器 | 2h | 🟢 | novels JOIN genre-packs |
| C1.4 | 🟢GREEN 实现: trigger_registry + T1 匹配器 | 3h | 🟢 | 触发词 CRUD + 遍历匹配 |

### 阶段二：T2-T3 高级层

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| C2.1 | 🔴RED 测试: T2 分类门控语义搜索 | 2h | 🔴 | BGE-M3 + ChromaDB mock |
| C2.2 | 🔴RED 测试: T3 动态填充 | 2h | 🔴 | 伏笔 + 弧光 + 前文摘要 |
| C2.3 | 🟢GREEN 实现: semantic_gate T2 搜索 | 3h | 🟢 | 按维度独立搜索 + 去重 |
| C2.4 | 🟢GREEN 实现: dynamic_fill T3 填充 | 3h | 🟢 | 预算分配 + 优先级裁剪 |

### 阶段三：集成 + API

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| C3.1 | 🔴RED 测试: build 端点集成测试 | 2h | 🔴 | 四层联合 + token 预算不超限 |
| C3.2 | 🟢GREEN 实现: context builder 统一入口 | 2h | 🟢 | 四层编排 + token 计算 |
| C3.3 | 🟢GREEN 实现: 分类门控配置 CRUD | 2h | 🟢 | get/put config + 即时生效 |

---

## 依赖顺序

```
C1.1 → C1.2 → C1.3 → C1.4
                      ↓
                C2.1 → C2.2 → C2.3 → C2.4
                                      ↓
                                C3.1 → C3.2 → C3.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
