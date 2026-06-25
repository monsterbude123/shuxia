# Diagnostic Feedback System — Checklist

> Spec: [spec.md](./spec.md) | 版本: v0.1.0 | 生成: 2026-06-24

---

## A. 功能验收

### A.1 前端 — API 错误反馈 (US-1)

- [ ] API 错误自动弹出 Naive UI notification（error/warning 级别）
- [ ] 网络错误/5xx → `notification.error`（标题"请求失败"）
- [ ] 4xx → `notification.warning`（标题"操作未完成"）
- [ ] 相同 `method:url:status` 在 3 秒内只弹一次（去重）
- [ ] 通知包含"复制诊断"按钮（`action` 插槽，下划线样式）
- [ ] 点击"复制诊断"后剪贴板内容为完整诊断包文本
- [ ] `silent: true` 参数不弹通知但事故已记录
- [ ] `silentGlobalFeedback: true` 在 axios config 上跳过全局通知
- [ ] 事故记录正确写入 `recentIncidents`（`level`/`source`/`method`/`url`/`status`/`code`/`message`/`stack`）
- [ ] 网络错误（ERR_NETWORK）→ 消息"无法连接后端服务，请确认后端已启动"
- [ ] 超时（ECONNABORTED）→ 消息"请求超时，请稍后重试"
- [ ] HTTP 错误 → 优先取后端 `body.message`，回退到 `body.detail`/`details`、通用消息

### A.2 前端 — 界面异常反馈 (US-2)

- [ ] Vue errorHandler 已在 `app.mount` 前注册（`installGlobalErrorCapture`）
- [ ] 组件错误弹出"界面运行异常"通知
- [ ] 事故记录 `source: 'vue'` + `info` 参数包含组件信息
- [ ] 事故记录包含 `error.stack`

### A.3 前端 — 异步错误反馈 (US-3)

- [ ] `window.unhandledrejection` 监听器已注册
- [ ] Promise 拒绝弹出"未处理的异步错误"通知
- [ ] 事故记录 `source: 'unhandledrejection'`

### A.4 前端 — 诊断包生成 (US-4)

- [ ] `buildFeedbackBundle()` 返回 `FeedbackBundle` 结构
- [ ] 包含 `app: 'ShuXia'` / `version: '0.2.0'`
- [ ] 包含 `generated_at: ISO时间戳`
- [ ] 包含 `incident_count: 事故数量`
- [ ] 包含 `incidents: 事故数组（最近 ≤ 20 条）`
- [ ] `serializeBundleToText()` 输出与诊断包文本示例格式一致
- [ ] 环形缓冲：第 21 条事故写入时淘汰最早一条
- [ ] `peekRecentIncidents()` 返回只读副本

### A.5 后端 — 统一异常处理

- [ ] DomainError → HTTP 映射正确（EntityNotFound→404, DuplicatePackage→409, ValidationError→400, PackageImportError→400）
- [ ] HTTPException → 统一错误体 `{success, message, code, detail}`
- [ ] RequestValidationError → 422 + `details[].{field, message, type}`
- [ ] 兜底 Exception → 500 + "服务端内部错误"（不泄露内部异常文本）
- [ ] 日志输出：5xx → `logger.error`，4xx → `logger.warning`
- [ ] 路由层不手写 JSON 错误体

---

## B. 代码质量

### B.1 前端

- [ ] `npm run typecheck` 0 错误
- [ ] `npm run lint` 0 错误
- [ ] 无 `console.log` / `console.error` 调试语句
- [ ] 无 `any` 类型（用 `unknown` 或具体类型）
- [ ] 去重 Map 无内存泄漏（清理过期条目，阈值 50）

### B.2 后端

- [ ] `uv run ruff check .` 0 错误
- [ ] `uv run pytest` 全部通过
- [ ] 无 `except Exception: pass`
- [ ] 无 `print()` 调试语句
- [ ] 无 service 层直接抛 HTTPException

---

## C. 测试覆盖

### C.1 前端（待补全）

- [ ] `feedback.test.ts` — `recordIncident` happy path
- [ ] `feedback.test.ts` — 环形缓冲淘汰（21 条写入）
- [ ] `feedback.test.ts` — `buildFeedbackBundle` 结构验证
- [ ] `feedback.test.ts` — `serializeBundleToText` 格式验证
- [ ] `feedbackNotifier.test.ts` — `reportApiError` 记录事故
- [ ] `feedbackNotifier.test.ts` — 去重行为（3 秒内相同 key 只弹一次）
- [ ] `feedbackNotifier.test.ts` — silent 模式不弹通知
- [ ] `error.test.ts` — `normalizeApiError` 网络错误
- [ ] `error.test.ts` — `normalizeApiError` 超时
- [ ] `error.test.ts` — `normalizeApiError` HTTP 错误（含 details 字段解析）

### C.2 后端（部分已有，需补）

- [ ] `test_error_handler.py` — EntityNotFoundError 映射（已有 HTTPException 测试，需补充 DomainError 直接抛）
- [ ] `test_error_handler.py` — DuplicatePackageError → 409
- [ ] `test_error_handler.py` — ValidationError → 400
- [ ] `test_error_handler.py` — PackageImportError → 400
- [ ] `test_error_handler.py` — HTTPException 404/500（已有 ✅）
- [ ] `test_error_handler.py` — Generic Exception → 500（已有 ✅）
- [ ] `test_error_handler.py` — ValidationError → 422（已有 ✅）

---

## D. 文档同步

- [ ] `docs/specs/diagnostic-feedback/spec.md` — 已创建 ✅
- [ ] `docs/specs/diagnostic-feedback/tasks.md` — 已创建 ✅
- [ ] `docs/specs/diagnostic-feedback/checklist.md`（本文件）— 已创建 ✅
- [ ] `docs/modules/interfaces.md` — 补充诊断反馈模块 ✅
- [ ] `docs/architecture.md` §5.7 — 链接到 Spec ⏳

---

## E. 安全

- [ ] 诊断包不包含 token/password/key 字段
- [ ] 堆栈信息仅存前端内存，不自动上报到后端
- [ ] 诊断包由用户主动点击"复制诊断"才生成，不自动传输
- [ ] 后端 500 响应不泄露内部异常文本（"服务端内部错误"而非 `str(exc)`）

---

## F. 签收

| 角色 | 日期 | 签名 |
|------|------|------|
| 开发者 | 2026-06-24 | AI Assistant |
| 审核人 | — | — |
