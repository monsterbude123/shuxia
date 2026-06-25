# Diagnostic Feedback System — Tasks

> Spec: [spec.md](./spec.md) | 版本: v0.1.0 | 生成: 2026-06-24

---

## Phase 1: 文档补全（当前）

| # | 任务 | 依赖 | 预计 | 状态 |
|---|------|------|------|------|
| T1.1 | 创建 Spec 文档 | — | 1 | ✅ |
| T1.2 | Spec 审核与修正 | T1.1 | 1 | ✅ |
| T1.3 | 生成 tasks.md（本文件） | T1.2 | 1 | ✅ |
| T1.4 | 生成 checklist.md | T1.2 | 1 | ✅ |
| T1.5 | 更新 `docs/modules/interfaces.md` — 补充诊断反馈模块 | T1.2 | 2 | ✅ |
| T1.6 | 更新 `docs/architecture.md` §5.7 统一错误响应 — 链接到 Spec | T1.2 | 1 | ✅ |

---

## Phase 2: 测试补全

| # | 任务 | 依赖 | 说明 | 状态 |
|---|------|------|------|------|
| T2.1 | 前端 feedback.ts 单元测试 | T1.2 | `recordIncident`/`buildFeedbackBundle`/`serializeBundleToText` 覆盖 | ✅ 8 tests |
| T2.2 | 前端 feedbackNotifier.ts 单元测试 | T1.2 | `reportApiError`/`reportVueError`/`reportUnhandledRejection` 覆盖 | ✅ 7 tests |
| T2.3 | 前端 api/error.ts 单元测试 | T1.2 | `normalizeApiError` 三类归一化（网络/超时/HTTP） | ✅ 9 tests |
| T2.4 | 后端 DomainError 映射测试 | T1.2 | `test_error_handler.py` 补充异常类型映射用例 | ✅ 4 tests |
| T2.5 | E2E: 诊断包复制功能验证 | T1.2 | 触发 API 错误 → 点击"复制诊断" → 验证剪贴板内容 | ⏳ |

---

## Phase 3: 功能增强（Out of Scope，后续迭代）

| # | 任务 | 依赖 | 说明 | 状态 |
|---|------|------|------|------|
| T3.1 | 诊断包持久化（localStorage） | — | 应用重启后保留事故历史 | ❌ |
| T3.2 | 后端事故上报 API | — | 用户可选择上传诊断包到后端 | ❌ |
| T3.3 | 诊断包导出为 JSON 文件 | — | 替代剪贴板方案，避免大堆栈截断 | ❌ |
| T3.4 | 事故聚合通知 | — | 并发多个请求失败合并为一条 | ❌ |
| T3.5 | 后端日志自动关联诊断包 | — | 后端 sidecar 日志与前端事故按时间戳匹配 | ❌ |

---

## 执行记录

| 日期 | Phase | 完成项 |
|------|-------|--------|
| 2026-06-24 | Phase 1 | T1.1-T1.6 |
| 2026-06-24 | Phase 2 | T2.1-T2.4（前端 24 tests + 后端 4 tests，全部通过） |
