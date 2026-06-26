# 模块: 接口层 (interfaces)

> 域: interfaces | DDD 层: 接口层
> 关联: `docs/architecture.md` §5 | `docs/modules/engine.md` | `docs/modules/subculture.md`

---

## 职责

为前端和外部消费者提供 HTTP REST API，处理参数校验、认证、流式传输和统一错误响应。不包含业务逻辑（DDD 铁律：接口层只做协议转换，不写业务）。

## 子模块

| 子模块 | 路径 | 状态 |
|--------|------|------|
| 写作引擎路由 | `interfaces/api/v1/writing.py` | ✅ v0.3 |
| 世界构建器路由 | `interfaces/api/v1/world_builder.py` | ⚠️ v0.6 |
| 设置路由 | `interfaces/api/v1/settings.py` | ✅ |
| 重新导入路由 | `interfaces/api/v1/reimport_route.py` | ✅ |
| 统一异常中间件 | `middleware/error_handler.py` | ✅ |
| 统一响应模型 | `responses/api.py` | ✅ |

## API 端点全览（65+）

### 写作引擎（10 端点）

| 方法 | 路径 | 功能 | 状态 |
|------|------|------|------|
| POST | `/api/writing/novels` | 创建小说 | ✅ |
| GET | `/api/writing/novels` | 列出所有小说 | ✅ |
| GET | `/api/writing/novels/{id}` | 获取小说详情 | ✅ |
| POST | `/api/writing/novels/{id}/design` | 触发剧情设计图 | ✅ |
| GET | `/api/writing/novels/{id}/design/status` | 查询设计进度 | ✅ |
| POST | `/api/writing/novels/{id}/design/resume` | 恢复人工审阅中断 | ✅ |
| POST | `/api/writing/novels/{id}/chapters/write` | 触发章节写作 | ✅ |
| GET | `/api/writing/novels/{id}/chapters/{num}` | 获取章节详情 | ✅ |
| GET | `/api/writing/novels/{id}/chapters` | 列出所有章节 | ✅ |
| GET | `/api/writing/novels/{id}/status` | 查询管线状态 | ✅ |

### 剧情编排（10 端点，v0.6 新增，v0.4 扩展）

| 方法 | 路径 | 功能 | 状态 |
|------|------|------|------|
| POST | `/api/writing/{novel_id}/outline/generate` | AI 生成总纲（流式） | ⚠️ |
| GET | `/api/writing/{novel_id}/outline` | 获取总纲 | ⚠️ |
| PUT | `/api/writing/{novel_id}/outline` | 保存总纲编辑 | ⚠️ |
| POST | `/api/writing/{novel_id}/volume/{n}/generate` | AI 生成分卷骨架 | ⚠️ |
| GET | `/api/writing/{novel_id}/volume/{n}` | 获取分卷骨架 | ⚠️ |
| PUT | `/api/writing/{novel_id}/volume/{n}` | 保存分卷骨架 | ⚠️ |
| POST | `/api/writing/{novel_id}/volume/{n}/cast-assign` | 章节-角色映射 | ⚠️ |
| POST | `/api/writing/{novel_id}/volume/{n}/foreshadows/generate` | 分卷伏笔生成 | ⚠️ |
| POST | `/api/writing/{novel_id}/execute` | 统一指令执行（Orchestrator SSE） | ✅ v0.4 |
| POST | `/api/writing/{novel_id}/inline-edit` | 编辑器内联 AI 编辑（SSE） | ✅ v0.4 |

### 角色管理（9 端点，v0.6 新增）

| 方法 | 路径 | 功能 | 状态 |
|------|------|------|------|
| GET | `/api/writing/{novel_id}/arcs` | 列角色弧光 | ⚠️ |
| POST | `/api/writing/{novel_id}/arcs` | 创建弧光 | ⚠️ |
| PUT | `/api/writing/{novel_id}/arcs/{id}` | 更新弧光 | ⚠️ |
| DELETE | `/api/writing/{novel_id}/arcs/{id}` | 删除弧光 | ⚠️ |
| POST | `/api/writing/{novel_id}/arcs/suggest` | AI 弧光建议 | ⚠️ |
| GET | `/api/writing/{novel_id}/trails` | 列角色动线 | ❌ |
| POST | `/api/writing/{novel_id}/trails` | 创建动线 | ❌ |
| PUT | `/api/writing/{novel_id}/trails/{id}` | 更新动线 | ❌ |
| DELETE | `/api/writing/{novel_id}/trails/{id}` | 删除动线 | ❌ |

### 亚文化管理（24 端点，v0.9 扩展）

#### 包/文档管理（15 端点）

| 方法 | 路径 | 功能 | 状态 |
|------|------|------|------|
| GET | `/api/health` | 健康检查 | ✅ |
| GET | `/api/packages` | 列出所有包 | ✅ |
| GET | `/api/packages/{id}` | 获取包详情 | ✅ |
| PATCH | `/api/packages/{id}` | 更新包元数据 | ⚠️ |
| DELETE | `/api/packages/{id}` | 删除包 | ✅ |
| POST | `/api/packages/import/zip` | 导入 ZIP 包 | ✅ |
| POST | `/api/packages/import/folder` | 导入文件夹 | ✅ |
| POST | `/api/packages/import/preview` | 预览导入 | ✅ |
| GET | `/api/packages/{id}/export` | 导出 ZIP | ⚠️ |
| GET | `/api/packages/{id}/docs` | 文档列表 | ✅ |
| GET | `/api/packages/{id}/docs/{file}` | 文档内容 | ✅ |
| GET | `/api/packages/{id}/docs/search` | 全文搜索 | ✅ |
| POST | `/api/packages/{id}/validate` | 完整性验证 | ✅ |
| GET | `/api/packages/{id}/validate` | 获取验证报告 | ✅ |
| GET | `/api/packages/{id}/graph` | 依赖图数据 | ✅ |

#### 亚文化库 CRUD（4 端点，`/api/v1/subculture-library` 前缀）

| 方法 | 路径 | 功能 | 状态 |
|------|------|------|------|
| GET | `/api/v1/subculture-library` | 库列表（支持 `type` 过滤）| ✅ v0.6 |
| POST | `/api/v1/subculture-library` | 创建库条目（手工） | ✅ v0.6 |
| GET | `/api/v1/subculture-library/{item_id}` | 获取单条 | ✅ v0.6 |
| PUT | `/api/v1/subculture-library/{item_id}` | 更新条目 | ✅ v0.6 |
| DELETE | `/api/v1/subculture-library/{item_id}` | 删除条目 | ✅ v0.6 |
| POST | `/api/v1/subculture-library/extract` | 从包提取（body 形式 `{"package_id": "..."}`，D2 双层存储）| ✅ v0.9 (D2) |

> **新字段说明**（v0.9 D1）：库条目响应中新增 `source_doc_file` 字段（TEXT，可空）。表级首文件，用于"查看原文"快速入口。手工条目为 NULL。

#### 亚文化 v1 API（5 端点，`/api/v1/subculture` 前缀，v0.9 新增，design.md §3.3）

| 方法 | 路径 | 功能 | 状态 |
|------|------|------|------|
| POST | `/api/v1/subculture/extract/{package_id}` | 从包提取（路径参数形式，D7 串行流程用，body 形式的别名） | ✅ D7 |
| GET | `/api/v1/subculture/entries/{entry_id}/source` | 获取 entry 原文（spec subculture-source-tracing scenario 4-5） | ✅ |
| GET | `/api/v1/subculture/entries/{entry_id}/diff` | 获取解析对比数据（spec parse-diff-view scenario 1-3） | ✅ |
| POST | `/api/v1/subculture/packages/{package_id}/reparse` | 重解析含库同步（spec reparse-library-sync scenario 5） | ✅ D3 |
| GET | `/api/v1/subculture/library` | 库列表（支持 `package_id` + `source_doc_file` 过滤，D8 反向跳转）| ✅ D8 |

**路由注册**（`backend/main.py:52,55`）：
```python
from interfaces.api.v1.subculture import router as subculture_router
from interfaces.api.v1.subculture import subculture_api_router

app.include_router(subculture_router)       # /api/v1/subculture-library
app.include_router(subculture_api_router)   # /api/v1/subculture (NEW v0.9)
```

##### POST /api/v1/subculture/extract/{package_id}（design.md §3.3.1）

**请求**：路径参数 `package_id: str`

**响应 200**：
```json
{
  "package_id": "pkg-001",
  "extracted": [{"type": "style", "name": "赛博朋克2077 · style", "entries": 3, "skipped": false}],
  "created_count": 1
}
```

**错误**：404 Package not found（`EntityNotFoundError`）

**实现**：`interfaces/api/v1/subculture.py::extract_library_by_path` → `library_sync_service.extract_library_inner`

##### GET /api/v1/subculture/entries/{entry_id}/source（design.md §3.3.2）

**请求**：路径参数 `entry_id: str`

**响应 200（原文存在）**：
```json
{
  "entry_id": "item-abc",
  "source_doc_file": "yiuti.md",
  "source_package_id": "pkg-001",
  "content": "# 义体改造\n赛博精神病...",
  "exists": true
}
```

**响应 200（原文已删除或手工条目）**：
```json
{"entry_id": "item-abc", "source_doc_file": "gone.md", "exists": false}
```

**错误**：404 Entry not found

**实现**：`interfaces/api/v1/subculture.py::get_entry_source`

##### GET /api/v1/subculture/entries/{entry_id}/diff（design.md §3.3.3）

**请求**：路径参数 `entry_id: str`

**响应 200**：
```json
{
  "entry_id": "item-abc",
  "source_doc_file": "yiuti.md",
  "raw_markdown": "# 义体改造\n赛博精神病...",
  "parsed": {
    "title": "义体改造",
    "category": "style",
    "description": "赛博精神病...",
    "load_triggers": ["义体", "精神病"]
  },
  "referenced_count": 2
}
```

**空态**：手工条目（`source_doc_file IS NULL`）或原文已删除 → `raw_markdown=null`，`parsed` 字段全 null，`referenced_count=0`

**实现**：`interfaces/api/v1/subculture.py::get_entry_diff`，`referenced_count` = `COUNT(subculture_library WHERE source_doc_file=该 entry 的 file)`

##### POST /api/v1/subculture/packages/{package_id}/reparse（design.md §3.3.4）

**请求**：路径参数 `package_id: str`

**响应 200**：
```json
{
  "success": true,
  "reclassified": 3,        // 兼容旧前端
  "total": 5,               // 兼容旧前端
  "updated_docs": 3,        // D3 新增：documents.category 实际更新行数
  "deleted_items": 1,       // D3 新增：删除的 extract 产生条目数
  "created_items": 1        // D3 新增：重建的新条目数
}
```

**错误**：404 Package not found；500 reparse 同步事务失败（事务已 ROLLBACK）

**实现**：`interfaces/api/v1/subculture.py::reparse_package_alias` 委托给 `subculture/routers/packages.py::api_reparse_package`（共享同一 handler，事务边界在 packages.py 行 178-199）

##### GET /api/v1/subculture/library（design.md §3.3.5）

**请求**：query 参数（均可选）
- `package_id: str` — 按 `source_package_id` 过滤
- `source_doc_file: str` — 按 `source_doc_file` 过滤（spec L1-050 scenario 6 反向跳转用）

**响应 200**：
```json
{
  "items": [
    {
      "id": "item-abc",
      "type": "style",
      "name": "赛博朋克2077 · style",
      "source_package_id": "pkg-001",
      "source_doc_file": "yiuti.md",
      "tags": ["style"],
      "content": {"entries": [{"key": "义体改造", "value": "...", "source_doc_file": "yiuti.md"}]},
      "created_at": "2026-06-26T10:00:00Z"
    }
  ],
  "total": 1
}
```

**实现**：`interfaces/api/v1/subculture.py::list_library_v1`

### 全局能力（5 端点，v0.6+）

| 方法 | 路径 | 功能 | 状态 |
|------|------|------|------|
| GET | `/api/writing/{novel_id}/search?q=keyword` | 全局搜索 | ⚠️ |
| POST | `/api/writing/{novel_id}/consistency-check` | 一致性检查 | ⚠️ |
| GET | `/api/settings/ai-status` | AI 配置状态 | ✅ |
| PATCH | `/api/settings` | 更新设置 | ✅ |
| GET | `/api/writing/{novel_id}/audit/{type}` | 全局审计（5 类型） | ⚠️ |

## 统一错误响应格式

所有 API 错误统一格式：

```
{success: false, message: "可读错误", code: "ERROR_CODE", details: {}}
```

- 禁止路由层手写 JSON 错误体
- 通过 `middleware/error_handler.py` 全局异常中间件收口
- 前端通过 `api/client.ts` 拦截器 + `api/error.ts` 解析

## 诊断反馈系统 (v0.2.0) <!-- new -->

> Spec: [specs/diagnostic-feedback/spec.md](./specs/diagnostic-feedback/spec.md)  
> 提供前端异常捕获、诊断包生成、一键复制反馈的完整闭环。

### 前端诊断链路

```
axios 错误
  → [client.ts 响应拦截器] silentGlobalFeedback 配置提取
  → [feedbackNotifier.ts] reportApiError
      → [error.ts] normalizeApiError 归一化（网络/超时/HTTP）
      → [feedback.ts] recordIncident 写入事故缓冲
      → [去重] 3 秒窗口
      → [Naive UI notification] "复制诊断"
```

### 后端异常处理链路

```
路由层异常
  → [error_handler.py] 异常处理器注册链（具体→通用）
      1. RequestValidationError → 422 + 字段级详情
      2. DomainError → 按子类型映射（404/400/409）
      3. HTTPException → 按状态码映射
      4. Exception → 500 兜底 + traceback 日志
  → [responses/api.py] ErrorResponse 统一体
```

### 关键文件

| 文件 | 职责 | 状态 |
|------|------|------|
| `frontend/src/support/feedback.ts` | 诊断包数据结构与生成（环形缓冲 20 条） | ✅ |
| `frontend/src/support/feedbackNotifier.ts` | 反馈通知器（API/Vue/Promise 三类错误捕获） | ✅ |
| `frontend/src/api/error.ts` | API 错误归一化（网络/超时/HTTP 三类） | ✅ |
| `frontend/src/api/client.ts` | axios 响应拦截器集成（silentGlobalFeedback） | ✅ |
| `frontend/src/main.ts` | installGlobalErrorCapture 注册 | ✅ |
| `backend/middleware/error_handler.py` | 统一异常处理中间件 | ✅ |
| `backend/exceptions/domain.py` | 领域异常基类 | ✅ |
| `backend/responses/api.py` | ErrorResponse 统一响应模型 | ✅ |

### 测试覆盖

| 层级 | 文件 | 状态 |
|------|------|------|
| 后端 | `tests/test_error_handler.py` | 部分覆盖（HTTP/Generic/Validation） |
| 前端 | — | 待补全（feedback/feedbackNotifier/error） |

## 关联

- 调用 `subculture/routers/` 和 `subculture/services/` 处理亚文化管理请求
- 调用 `engine/graph/` 触发写作管线
- 被前端 `api/client.ts` 通过 HTTP 调用
- 不调用 interfaces 内部其他模块（接口层内聚）
- 不可被 subculture/engine/infrastructure 反向依赖

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-26 | v0.9 | 06-26-subculture-ux-refactor DOC SYNC：亚文化管理小节拆为 3 子表（包/文档 15 + 库 CRUD 6 + v1 API 5）；新增 5 个 `/api/v1/subculture` 端点签名（design.md §3.3）；标注库条目响应新增 `source_doc_file` 字段（D1）；标注 reparse 响应新增三计数字段 `updated_docs`/`deleted_items`/`created_items`（D3）|
| 2026-06-25 | v0.8 | 04-22 工作台整合：新增 `POST /execute`（Orchestrator SSE）和 `POST /inline-edit` 端点 |
| 2026-06-24 | v0.7 | 新增诊断反馈系统章节（前后端诊断链路 + 关键文件清单 + 测试覆盖） |
| 2026-06-23 | v0.6 | 初始创建：从 SDD 缺口扫描补全接口层模块文档，含 65+ 端点全览 |
