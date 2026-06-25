# Tasks: 书侠 ShuXia 产品总清单

> 版本: v1.0 | 日期: 2026-06-23 | 来源: spec.md v1.1.0
> 状态: approved → 执行中

---

## 任务分解

产品总规格作为各子 spec 的索引，不独立拆分任务。本文件聚合所有子 spec 的任务入口。

### 任务聚合索引

| Phase | 子 Spec | tasks.md 路径 | 状态 |
|-------|---------|--------------|------|
| P0 底座修复 | — | plan-v0.6 §Phase 0 | 进行中 |
| P1 沙盒定义 | dimension-management | `specs/dimension-management/tasks.md` | 待实现 |
| P1 概念管理 | concept-registry | `specs/concept-registry/tasks.md` | 待实现 |
| P1 骨架搭建 | writing-pipeline §一+二 | `specs/writing-pipeline/tasks.md` | 待实现 |
| P2 剧情编织 | writing-pipeline §三+四 | `specs/writing-pipeline/tasks.md` | 待实现 |
| P2 工具生态 | tool-ecosystem | `specs/tool-ecosystem/tasks.md` | 设计阶段 |
| P3 已知问题修复 | validation-algorithm | `specs/validation-algorithm/tasks.md` | 部分实现 |
| P3 已知问题修复 | term-redline-accuracy | `specs/term-redline-accuracy/tasks.md` | 部分实现 |
| P3 已知问题修复 | graph-rendering | `specs/graph-rendering/tasks.md` | 部分实现 |
| P3 已知问题修复 | import-export-roundtrip | `specs/import-export-roundtrip/tasks.md` | 部分实现 |
| P3 已知问题修复 | sidecar-lifecycle | `specs/sidecar-lifecycle/tasks.md` | 部分实现 |

### 业务规则实施清单

| 编号 | 规则 | 验证方式 | 负责模块 |
|------|------|---------|---------|
| BR-001 | manifest.yaml 契约不变 | 导入导出 roundtrip 测试 | import-export-roundtrip |
| BR-002 | 五维验证维度名禁止改 | 常量测试 | validation-algorithm |
| BR-003 | 9 组术语红线规则改动需立项 | 代码审查门禁 | term-redline-accuracy |
| BR-004 | SQLite 单文件 | 架构合规检查 | — |
| BR-005 | DDD 四层不允许跨层依赖 | import 路径 lint | — |
| BR-006 | 所有 HTTP 走 api/client.ts | 代码审查门禁 | — |
| BR-007 | P0→P4 螺旋门禁 PASS 才进入下一阶段 | 门禁检查清单 | writing-pipeline |
| BR-008 | roundtrip 一致 | roundtrip 测试 | import-export-roundtrip |
| BR-009 | 5 轮自动修正超限 → 人工接管 | config + 计数逻辑 | writing-pipeline |
| BR-010 | author_seed 不可被 AI 修改 | provenance 保护 | concept-registry |

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v1.0 | 初始创建：聚合所有子 spec 任务入口 |
