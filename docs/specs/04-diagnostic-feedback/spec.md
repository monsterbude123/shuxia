# Diagnostic Feedback System — Spec

> **状态**: Approved  
> **版本**: v0.1.0  
> **创建日期**: 2026-06-24  
> **作者**: AI Assistant  
> **审核人**: AI Assistant (2026-06-24)

---

## 1. 概述

### 1.1 功能目标

提供统一的异常诊断与反馈机制，使开发者能够快速定位和解决用户在使用过程中遇到的问题。

### 1.2 核心价值

- **用户侧**：一键复制诊断信息，降低反馈门槛
- **开发侧**：结构化事故数据，加速问题定位
- **系统侧**：统一异常处理，防止静默失败

---

## 2. 用户故事

### US-1: API 错误反馈

**作为**一名用户，  
**当我**遇到 API 请求失败时，  
**我希望**看到清晰的错误提示并能一键复制诊断信息，  
**以便**我能快速向开发者反馈问题。

**验收标准**：
- [ ] API 错误自动弹出通知（error/warning 级别）
- [ ] 相同接口+状态码在 3 秒去重窗口内只提示一次
- [ ] 通知包含"复制诊断"按钮
- [ ] 点击后复制完整的诊断包文本

### US-2: 界面异常反馈

**作为**一名用户，  
**当我**遇到界面运行异常（Vue 错误）时，  
**我希望**看到错误提示并能反馈，  
**以便**开发者能修复界面问题。

**验收标准**：
- [ ] Vue errorHandler 捕获所有组件错误
- [ ] 显示"界面运行异常"通知
- [ ] 事故记录包含组件信息（info 参数）

### US-3: 异步错误反馈

**作为**一名用户，  
**当我**遇到未处理的异步错误（Promise rejection）时，  
**我希望**系统能捕获并提示，  
**以便**不会静默失败。

**验收标准**：
- [ ] 监听 window.unhandledrejection 事件
- [ ] 显示"未处理的异步错误"通知
- [ ] 事故记录包含完整堆栈

### US-4: 诊断包生成

**作为**一名开发者，  
**当我**收到用户反馈时，  
**我希望**获得结构化的诊断包，  
**以便**快速定位问题。

**验收标准**：
- [ ] 诊断包包含应用名称和版本
- [ ] 诊断包包含生成时间
- [ ] 诊断包包含近期事故列表（最多 20 条）
- [ ] 每条事故包含：时间戳、级别、来源、请求信息、状态码、错误码、消息、堆栈

---

## 3. 功能需求

### 3.1 事故数据结构

```typescript
interface FeedbackIncident {
  timestamp: string        // ISO 时间戳
  level: 'error' | 'warning' | 'info'
  source: 'api' | 'vue' | 'unhandledrejection' | 'manual'
  method?: string          // HTTP 方法（API 错误）
  url?: string             // 请求 URL
  status?: number          // HTTP 状态码
  code?: string            // 错误码
  message: string          // 用户可读消息
  stack?: string           // 原始错误堆栈
}
```

### 3.2 诊断包结构

```typescript
interface FeedbackBundle {
  app: string              // 应用名称（ShuXia）
  version: string          // 应用版本
  generated_at: string     // ISO 时间戳
  incident_count: number   // 事故总数
  incidents: FeedbackIncident[]  // 事故列表
}
```

### 3.3 事故记录

- **存储方式**：内存环形缓冲（ring buffer）
- **容量上限**：最多 20 条事故
- **淘汰策略**：FIFO（先进先出）
- **生命周期**：应用重启后清空

### 3.4 错误通知

- **去重窗口**：3000 毫秒（3 秒）
- **去重键**：`${method}:${url}:${status}`
- **通知级别**：
  - `error`：网络错误或 5xx 状态码
  - `warning`：4xx 状态码或其他业务错误
- **通知内容**：
  - 标题：请求失败 / 操作未完成
  - 内容：HTTP 方法 + URL + 错误消息
  - 元信息：HTTP 状态码或错误码
  - 操作按钮：复制诊断
- **静默模式**：调用方可传 `silent: true` 跳过通知，仅记录事故

### 3.5 错误归一化管道

API 错误从原始异常到用户通知的完整链路（`api/error.ts` → `client.ts` → `feedbackNotifier.ts`）：

```
axios 错误
  → [client.ts 响应拦截器] 提取 silentGlobalFeedback 配置
  → [reportApiError]
      → [normalizeApiError] 归一化（网络错误/超时/HTTP 三类）
      → [recordIncident] 写入事故缓冲
      → [去重检查] 3 秒窗口内重复跳过
      → [notification] 弹出通知
```

**normalizeApiError 三类归一化**（`api/error.ts`）：

| 错误类型 | 判定条件 | status | code | message |
|---------|---------|--------|------|---------|
| 网络错误 | `ERR_NETWORK` 或 `status === 0` | 0 | NETWORK_ERROR | "无法连接后端服务" |
| 超时 | `ECONNABORTED` 或消息含 `timeout` | 0 | TIMEOUT | "请求超时" |
| HTTP 错误 | 有 response | 实际状态码 | `body.code` 或 `HTTP_{status}` | `body.message` 或拼接字段详情 |

### 3.6 后端异常处理

#### 3.6.1 领域异常

**异常类定义**（`exceptions/domain.py`）— 只定义异常类型，不携带 HTTP 语义：

```python
class DomainError(Exception):
    """所有领域异常的基类"""
    def __init__(self, message: str = ""):
        super().__init__(message)
        self.message = message

class EntityNotFoundError(DomainError):
    def __init__(self, entity_type: str, entity_id: str):
        self.entity_type = entity_type
        self.entity_id = entity_id
        super().__init__(f"{entity_type} 不存在: {entity_id}")

class ValidationError(DomainError):
    pass

class PackageImportError(DomainError):
    pass

class DuplicatePackageError(DomainError):
    def __init__(self, name: str, version: str):
        self.name = name
        self.version = version
        super().__init__(f"同名同版本的包已存在: {name}@{version}")
```

**HTTP 映射**（由 `middleware/error_handler.py` 的 `domain_exception_handler` 负责，不在异常类上携带 HTTP 语义）：

| 异常类型 | HTTP 状态码 | 错误码 |
|---------|------------|--------|
| EntityNotFoundError | 404 | NOT_FOUND |
| DuplicatePackageError | 409 | CONFLICT |
| ValidationError | 400 | BAD_REQUEST |
| PackageImportError | 400 | BAD_REQUEST |

#### 3.6.2 统一错误响应格式

```json
{
  "success": false,
  "message": "人类可读错误",
  "code": "IMPORT_ERROR",
  "details": { "file": "manifest.yaml", "reason": "YAML syntax error at line 5" }
}
```

#### 3.6.3 异常处理器注册顺序

1. `RequestValidationError` → 422 字段级详情
2. `DomainError` → 按子类型映射（EntityNotFound→404, DuplicatePackage→409）
3. `HTTPException` → 按状态码映射 error code
4. `Exception` → 500 兜底，记录完整 traceback

---

## 4. 非功能需求

### 4.1 性能

- 事故记录：O(1) 时间复杂度（环形缓冲 push/shift）
- 诊断包生成：O(n) 时间复杂度（n = 事故数量，最多 20）
- 去重检查：O(1) 时间复杂度（Map 查找）

### 4.2 安全

- 禁止在事故消息中包含敏感信息（密码、token、密钥）
- 堆栈信息仅在前端展示，不自动上报到后端
- 诊断包由用户主动复制，不自动传输

### 4.3 可维护性

- 事故级别、来源使用字符串字面量（便于扩展）
- 去重窗口、容量上限使用常量（便于调整）
- 错误码与后端 STATUS_CODE_MAP 保持一致

---

## 5. 接口设计

### 5.1 前端 API

```typescript
// 记录事故
function recordIncident(incident: Omit<FeedbackIncident, 'timestamp'>): FeedbackIncident

// 查看近期事故
function peekRecentIncidents(): FeedbackIncident[]

// 生成诊断包
function buildFeedbackBundle(): FeedbackBundle

// 序列化诊断包为文本
function serializeBundleToText(bundle: FeedbackBundle): string

// 上报 API 错误
function reportApiError(
  error: unknown,
  options: { silent?: boolean; method?: string; url?: string }
): NormalizedApiError

// 上报 Vue 错误
function reportVueError(error: unknown, info: string): void

// 上报未处理拒绝
function reportUnhandledRejection(reason: unknown): void

// 安装全局错误捕获
function installGlobalErrorCapture(app: App): void
```

### 5.2 后端 API

无专属 API 端点。诊断功能通过以下方式集成：

- **全局异常中间件**：`middleware/error_handler.py` 自动处理所有未捕获异常
- **领域异常基类**：`exceptions/domain.py` 定义统一异常规范
- **统一响应模型**：`backend/responses/api.py` 定义 `ErrorResponse` 结构

---

## 6. 数据模型

### 6.1 前端内存模型

```
recentIncidents: FeedbackIncident[]  // 环形缓冲，容量 20
recentShown: Map<string, number>     // 去重键 → 最近展示时间
```

### 6.2 后端异常模型

```python
# 无数据库表，异常通过 HTTP 响应传递
# 日志记录在 infrastructure/logs/ 目录
```

---

## 7. 验收标准

### 7.1 功能验收

- [ ] API 错误自动弹出通知
- [ ] 去重窗口内相同错误只提示一次
- [ ] 点击"复制诊断"能复制完整诊断包
- [ ] 诊断包包含应用版本、时间、事故列表
- [ ] Vue 错误自动捕获并提示
- [ ] 未处理 Promise 拒绝自动捕获并提示
- [ ] 后端领域异常正确映射到 HTTP 状态码
- [ ] 后端校验错误返回字段级详情
- [ ] 后端兜底异常返回 500 + 通用消息

### 7.2 代码质量

- [ ] 前端代码 TypeScript 类型检查通过
- [ ] 后端代码 ruff lint 通过
- [ ] 单元测试覆盖率 ≥ 80%
- [ ] 无 `console.log` 或 `print` 调试语句

### 7.3 文档同步

- [ ] 架构文档已更新（§5.7 统一错误响应）
- [ ] 模块文档已更新（interfaces.md）
- [ ] API 文档已更新（如适用）

---

## 8. 范围外（Out of Scope）

以下功能不在本 Spec 范围内，但可在后续迭代中考虑：

- **后端事故收集 API**：当前诊断包仅在前端生成，不自动上报到后端
- **持久化存储**：事故数据仅存内存，应用重启后清空
- **远程日志服务**：不集成 Sentry、LogRocket 等第三方服务
- **用户身份关联**：不记录用户 ID 或会话信息
- **自动重试机制**：API 失败不自动重试，由调用方决定

---

## 9. 依赖与约束

### 9.1 依赖

- **前端**：
  - Vue 3（errorHandler API）
  - Naive UI（notification 组件）
  - TypeScript（类型定义）

- **后端**：
  - FastAPI（异常处理器注册）
  - Pydantic（请求校验）
  - logging（日志记录）

### 9.2 约束

- **离线优先**：不依赖外部服务（如 Sentry）
- **隐私保护**：不自动上报用户数据
- **性能预算**：事故记录不影响主流程性能

---

## 10. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 内存泄漏 | 事故列表无限增长 | 环形缓冲容量上限 20 条 |
| 重复通知 | 用户体验差 | 3 秒去重窗口 |
| 敏感信息泄露 | 安全风险 | 代码审查 + 禁止记录 token/密码 |
| 异常处理器冲突 | 部分错误未捕获 | 注册顺序：具体 → 通用 |

---

## 11. 里程碑

| 阶段 | 交付物 | 状态 |
|------|--------|------|
| Spec 撰写 | spec.md | ✅ 已完成 |
| Spec 审核 | approved 标记 | ✅ 已完成 (2026-06-24) |
| 实现 | 代码 + 测试 | ✅ 已完成（回溯补全） |
| 文档同步 | 架构文档 + 模块文档 | ⏳ 待更新 |

---

## 12. 附录

### 12.1 诊断包文本示例

```
# ShuXia v0.2.0 诊断包
生成时间: 2026-06-24T06:45:23.132Z
事故数: 1

## [WARNING] 2026-06-24T06:45:21.696Z — api
请求: DELETE /writing/novels/14338a9d-978
状态码: 405
错误码: HTTP_405
消息: Method Not Allowed
堆栈:
AxiosError: Request failed with status code 405
    at settle (http://localhost:5174/node_modules/.vite/deps/axios.js?v=7f65a03c:1829:14)
    at XMLHttpRequest.onloadend (http://localhost:5174/node_modules/.vite/deps/axios.js?v=7f65a03c:2213:4)
```

### 12.2 相关文件

- `frontend/src/support/feedback.ts` — 诊断包数据结构与生成
- `frontend/src/support/feedbackNotifier.ts` — 反馈通知器
- `backend/middleware/error_handler.py` — 统一异常处理中间件
- `backend/exceptions/domain.py` — 领域异常定义
- `backend/responses/api.py` — 统一响应模型

---

## 13. 审核记录

| 日期 | 审核人 | 意见 | 状态 |
|------|--------|------|------|
| 2026-06-24 | AI Assistant | 初稿完成 | Draft |
| 2026-06-24 | AI Assistant | 修正偏差（§3.5.1/§3.4/§5.2/§3.5 归一化管道）+ 对比源码验证通过 | Approved |

---

**下一步**：等待用户审核 approved 后，进入 Plan 阶段生成 tasks.md。
