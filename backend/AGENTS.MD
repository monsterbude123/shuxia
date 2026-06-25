# Backend — Codex 子目录指令

> 继承项目根 `AGENTS.MD`。本文件聚焦 Python FastAPI 后端专属规则。

---

## 技术栈约束

- Python 3.12+（用 `uv` 管理依赖，不要 `pip install`）
- FastAPI 0.115，aiosqlite，Pydantic v2
- 不允许引入同步阻塞库（如 `requests`、`time.sleep`），用 `httpx.AsyncClient` / `asyncio.sleep`
- 不允许引入 ORM（SQLAlchemy/Tortoise），本项目用原生 `aiosqlite` + 手写 SQL

---

## DDD 分层（违反必退回重写）

```
interfaces/api/v1/    ← 只做 HTTP 进出：参数校验、异常转 HTTPException
  ↓ 调用
subculture/           ← 亚文化管理子域
  ├── routers/        ← 亚文化 API 路由
  └── services/       ← 业务逻辑（导入/导出/验证/检索/图/embedding/chroma）
engine/               ← 写作引擎内核
  ├── graph/          ← LangGraph 管线（supervisor / plot_design / chapter_writing）
  └── context/        ← 上下文构建器（T0-T3 洋葱模型）
infrastructure/       ← 基础设施层
  ├── ai/             ← LLM Client / CPMS 提示词 / Providers
  └── persistence/    ← SQL schema
exceptions/           ← 领域异常定义
middleware/           ← FastAPI 中间件
responses/            ← 统一响应模型
```

**禁止**：
- routers 直接操作 DB
- services 抛 HTTPException（只能抛领域异常，由 interfaces 层转 HTTPException）
- models 里写业务逻辑
- 跨层反向依赖（engine 不能 import interfaces，services 不能 import routers）

---

## 异常处理（必须遵守）

### 领域异常（`exceptions/domain.py`）

```python
class ShuxiaError(Exception):
    """所有书侠领域异常的基类。"""
    code: str = "SHUXIA_ERROR"
    http_status: int = 500

class EntityNotFoundError(ShuxiaError):
    code = "NOT_FOUND"
    http_status = 404

class ValidationError(ShuxiaError):
    code = "VALIDATION_ERROR"
    http_status = 422

class ImportError(ShuxiaError):
    code = "IMPORT_ERROR"
    http_status = 400
```

### 路由层用法

```python
# 正确：service 抛领域异常，router 转 HTTPException
@router.get("/{pkg_id}")
async def get_package(pkg_id: str):
    try:
        return await package_service.get(pkg_id)
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail={
            "success": False, "message": str(e),
            "code": e.code, "details": None
        })

# 错误：service 抛 HTTPException
async def get_package(pkg_id: str):
    pkg = await db.fetch_one(...)
    if not pkg:
        raise HTTPException(404, ...)  # 禁止：service 不应感知 HTTP
```

### 全局兜底（`middleware/error_handler.py` 已注册）

- `HTTPException` → 统一错误体
- `RequestValidationError` → 422 + 字段级 `details`
- 兜底 `Exception` → 500 + 完整 traceback 写日志

**禁止** `except Exception: pass` / `except Exception: return None`。最少 `logger.warning(..., exc_info=True)`。

---

## 数据库操作规则

### 连接管理

```python
# 正确：每次操作获取连接，用完归还
async def get_package(pkg_id: str):
    async with db.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM packages WHERE id = ?", pkg_id
        )
    return row

# 错误：模块级持有连接、共享 cursor
_conn = None
async def init():
    global _conn
    _conn = await aiosqlite.connect(...)  # 禁止
```

### SQL 写法

- 全部用参数化查询 `?`，**禁止 f-string / % 拼接 SQL**（防注入）
- 写操作必须显式 `COMMIT`（aiosqlite 默认 autocommit=False）
- 大查询分页：`LIMIT ? OFFSET ?`，不允许一次性 fetch 全表
- JSON 字段存储为 `TEXT`，读写用 `json.dumps/loads`

### Schema 管理

- Schema 文件按模块放在 `infrastructure/persistence/schema/`（`subculture.sql` + `writing.sql`）
- `database.py` 的 `init_db()` 按文件名排序加载所有 `.sql` 文件
- 不引入 Alembic。新增字段用 `ALTER TABLE ... ADD COLUMN` + `IF NOT EXISTS` + 默认值
- 破坏性变更必须先在 `specs/` 立项

---

## 文件 I/O 规则

### ZIP 导入（安全红线）

实现位置：`subculture/services/import_service.py` 中 `safe_extract()`

```python
MAX_ZIP_SIZE = 100 * 1024 * 1024       # 100MB
MAX_EXTRACTED_SIZE = 500 * 1024 * 1024  # 500MB
MAX_FILES = 5000

def safe_extract(zip_path: Path, dest: Path):
    # 1. 大小检查
    # 2. 路径穿越防护
    # 3. 解压炸弹防护
    # 4. 文件数限制
    # 5. 软链接/硬链接跳过
```

**禁止**：`zf.extractall(dest)` 不做任何检查直接调用。

### 文件路径

- 所有路径用 `pathlib.Path`，禁止字符串拼接
- 用户数据目录通过 `database.py` 的 `DATA_DIR` 获取，不要硬编码
- 跨平台：用 `Path` 而非 `os.path.join`

---

## 五维验证算法（核心，改动需慎重）

### 评分维度（禁止改名）

| key | label | 满分 |
|-----|-------|------|
| core_rules | 核心规则 | 20 |
| geography | 地理 | 20 |
| society | 社会 | 20 |
| culture | 文化 | 20 |
| daily_life | 日常 | 20 |

实现位置：`subculture/services/validation_service.py`

### 测试要求

- 每个维度至少 3 个用例：满分 / 部分分 / 零分
- 术语红线：每个废弃别名至少 1 个命中用例 + 1 个误报排除用例
- 断裂引用：含循环引用、自引用、不存在文件三种

---

## 术语红线（9 组，改动需立项）

| 废弃 | 替换 |
|------|------|
| 杀毒软件 / 极致的职业化 | 偏执的完美主义者 / 猎人 |
| 调取监控 / 逐帧筛查 | 神识追踪 / 灵场追踪 |
| 关键词扫描 / 算法判断 | 个人审阅 / 直觉 |
| SOP / 例行扫描 / 算法扫描 | 宗门规矩 / 执事审查 |
| 标记库 / 数据库 | 名册 / 档案 |
| 系统判定 / 算法判定 | 执事判断 |
| 系统 / 代码 / 算法（通用） | 禁用（现代词→修真词） |

实现位置：`subculture/services/validation_service.py` 的 `TERM_REDLINES` 常量。

**改动规则**：
- 新增别名 → 必须在 `specs/term-redline-accuracy.md` 立项讨论
- 修改替换词 → 必须同步更新所有已有包数据
- 删除规则 → 必须有数据支撑

---

## 写作引擎约束

### LangGraph 管线

- 两个图：`PlotDesignGraph` + `ChapterWritingGraph`，由 `supervisor.py` 统一调度
- State 定义在 `engine/graph/states.py`（PlotDesignState 13 字段 / WriterState 16 字段）
- State 字段变更 → 必须同步更新 `infrastructure/persistence/schema/writing.sql`

### LLM 调用

- 统一走 `infrastructure/ai/llm_client.py`，禁止各模块直接调 openai/anthropic SDK
- 新 Provider 在 `infrastructure/ai/providers/` 下新增，继承 `BaseProvider`
- 必须保留 Mock 降级路径，测试环境不依赖真实 API Key

### 题材配置

- 题材差异走 `config/genre_packs/` YAML 配置，禁止在代码中硬编码题材逻辑
- 新增题材：加 YAML → 跑现有测试确认不回归

---

## 测试要求

### 必须覆盖

- 每个 service 的 public 方法至少 1 个 happy path + 1 个 error path
- 每个 router 端点至少 1 个 200 + 1 个 4xx
- 数据库操作：用 `aiosqlite` 内存模式（`:memory:`），禁止用真实文件 DB
- 文件 I/O：用 `tmp_path` fixture，禁止写真实数据目录
- LangGraph 节点：每个节点至少 1 个单元测试（mock LLM）

### 覆盖率门槛

- 整体 ≥ 95%（不允许下降）
- `subculture/services/validation_service.py` ≥ 98%（核心算法）
- `subculture/services/import_service.py` ≥ 95%（安全敏感）
- routers ≥ 90%

---

## 依赖管理

- 新增依赖必须写到 `pyproject.toml` 的 `[project.dependencies]`
- 开发依赖写到 `[project.optional-dependencies.dev]`
- 禁止 `pip install` 直接装包，必须用 `uv add`
- 禁止引入与现有功能重叠的库（如已有 `httpx` 不允许再加 `requests`）

---
