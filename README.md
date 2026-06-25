# 书侠 (ShuXia)

> 亚文化世界观管理 + AI 写作引擎桌面工具 — PlotPilot 兼容。
> 为写作者打造的独立亚文化包管理器与 LangGraph 驱动的十步写作管线。

## 技术栈

| 层 | 技术 |
|----|------|
| 桌面壳 | Tauri v2 (Rust) |
| 前端 | Vue 3 + TypeScript + Naive UI + Pinia + ECharts |
| 后端 | Python FastAPI + SQLite + ChromaDB + uv |
| AI | LangGraph + BGE-M3 Embedding + 多 LLM Provider |
| 设计 | Data-Dense Dashboard |

## 启动 / 重启 / 关闭

### 环境要求

- Node.js >= 20
- Python >= 3.11
- uv（Python 包管理器）
- Rust + Cargo（仅 Tauri 桌面构建需要）

---

### 安装依赖

```bash
cd shuxia
bin\shuxia.bat install
```

或手动安装：

```bash
# 后端
cd backend && uv sync && cd ..

# 前端
cd frontend && npm install && cd ..
```

---

### 启动

**方式一：一键脚本（推荐）**

```bash
bin\shuxia.bat start      # 启动后端(:8765) + 前端(:5173)，打开浏览器
bin\shuxia.bat dev        # 启动但不打开浏览器
bin\shuxia.bat doctor     # 检查运行环境（Python/Node/uv/端口）
```

### 重启

```bash
bin\shuxia.bat stop && bin\shuxia.bat start
```

### 关闭

```bash
bin\shuxia.bat stop       # 关闭所有服务（清理端口）
```

> 脚本启动后按 **Enter** 即可停止所有服务。也可以直接关闭终端窗口，脚本会自动清端口。

### 查看状态

```bash
bin\shuxia.bat status     # 查看 :8765 / :5173 端口占用
```

---

**方式二：手动启动（双终端）**

| 终端 | 命令 | 端口 |
|------|------|------|
| 终端 1（后端） | `cd backend && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8765` | :8765 |
| 终端 2（前端） | `cd frontend && npx vite --host 127.0.0.1 --port 5173` | :5173 |

浏览器打开 `http://localhost:5173`。

**关闭**：在各自终端按 `Ctrl+C`。

---

**方式三：Docker**

```bash
docker compose up -d          # 启动
docker compose restart        # 重启
docker compose down           # 关闭
docker compose down -v        # 关闭并清除数据卷
docker compose up -d --build  # 重建镜像后启动
```

---

### 进程管理（手动清理残留进程）

当服务异常退出后端口可能被占用，手动清理：

```powershell
# 查看端口占用
netstat -ano | findstr ":8765"
netstat -ano | findstr ":5173"

# 强杀进程（替换 PID）
taskkill /F /PID <PID>

# 或用脚本一键清理
powershell -File bin\ps-ports.ps1 -Action kill
```

---

### Tauri 桌面模式

```bash
cd frontend
npm run tauri dev
```

### 构建桌面安装包

```bash
cd frontend
npm run tauri build
# 输出: src-tauri/target/release/bundle/
```

## 项目结构

```
shuxia/
├── AGENTS.MD                      # Codex 最高优先级指令
├── README.md
├── docs/
│   ├── architecture.md            # 架构文档（唯一真相源）
│   └── archive/                   # 历史归档
├── specs/                         # 功能规格（spec-driven 开发）
├── prompts/                       # Codex 启动 prompt 模板
│
├── backend/                       # Python FastAPI 后端
│   ├── main.py                    # 应用入口
│   ├── database.py                # SQLite 初始化（按模块加载 schema）
│   ├── pyproject.toml
│   │
│   ├── subculture/                # 亚文化管理
│   │   ├── models/                # Pydantic 数据模型
│   │   ├── routers/               # API 路由
│   │   └── services/              # 业务服务（导入/导出/验证/检索/图/embedding）
│   │
│   ├── engine/                    # 写作引擎内核
│   │   ├── graph/                 # LangGraph 管线（剧情设计+章节写作）
│   │   └── context/               # 上下文构建器（T0-T3 洋葱模型）
│   │
│   ├── infrastructure/            # 基础设施层
│   │   ├── ai/                    # LLM Client + CPMS 提示词系统 + Providers
│   │   └── persistence/schema/    # SQL DDL（subculture.sql + writing.sql）
│   │
│   ├── interfaces/api/v1/         # 接口层（写作引擎 API）
│   ├── config/genre_packs/        # 题材配置
│   ├── exceptions/                # 领域异常
│   ├── middleware/                 # FastAPI 中间件
│   ├── responses/                 # 统一响应模型
│   └── tests/                     # 测试
│
├── frontend/                      # Vue 3 + Tauri 前端
│   ├── src/
│   │   ├── views/                 # 9 个页面视图（首页/导入/包详情/文档阅读/图/设置/书目管理/剧情设计/章节写作/角色管理/伏笔追踪）
│   │   ├── stores/                # Pinia 状态管理
│   │   ├── api/                   # HTTP 客户端
│   │   └── support/               # 全局支撑
│   └── src-tauri/                 # Tauri 配置
│
├── data/                          # 运行时数据
├── bin/                           # 构建产物
├── debug/                         # 调试工具
└── scripts/                       # 脚本
```

## API 端点

### 亚文化管理

| 方法 | 路径 | 功能 |
|------|------|------|
| `GET` | `/api/health` | 健康检查 |
| `GET` | `/api/packages` | 列出所有包 |
| `GET` | `/api/packages/{id}` | 获取包详情 |
| `PATCH` | `/api/packages/{id}` | 更新包元数据 |
| `DELETE` | `/api/packages/{id}` | 删除包 |
| `POST` | `/api/packages/import/zip` | 导入 ZIP 包 |
| `POST` | `/api/packages/import/folder` | 导入文件夹 |
| `POST` | `/api/packages/import/preview` | 预览导入 |
| `GET` | `/api/packages/{id}/export` | 导出 ZIP |
| `GET` | `/api/packages/{id}/docs` | 文档列表 |
| `GET` | `/api/packages/{id}/docs/{file}` | 文档内容 |
| `GET` | `/api/packages/{id}/docs/search` | 全文搜索 |
| `POST` | `/api/packages/{id}/validate` | 完整性验证 |
| `GET` | `/api/packages/{id}/validate` | 获取验证报告 |
| `GET` | `/api/packages/{id}/graph` | 依赖图数据 |

### 写作引擎

| 方法 | 路径 | 功能 |
|------|------|------|
| `POST` | `/api/writing/novels` | 创建小说 |
| `GET` | `/api/writing/novels` | 列出所有小说 |
| `POST` | `/api/writing/novels/{id}/design` | 触发剧情设计 |
| `POST` | `/api/writing/novels/{id}/chapters/write` | 触发章节写作 |
| `GET` | `/api/writing/novels/{id}/status` | 查询管线状态 |

## 功能特性

### 亚文化包管理 (PlotPilot 兼容)
- **manifest.yaml** 驱动：定义文档分类、触发词、查询链
- 支持 ZIP 和文件夹导入，自动分类推断
- 安全解压（炸弹防护/路径穿越/大小限制）

### 验证系统
- **五维评分**：core_rules / geography / society / culture / daily_life（每维 0-20，总分 100）
- **术语红线**：9 组废弃别名自动检测，防止现代词汇污染
- **断裂引用**：自动检测 Markdown 链接指向不存在的文件

### 写作引擎
- **LangGraph 双图**：PlotDesignGraph（剧情设计）+ ChapterWritingGraph（章节写作）
- **十步管线**：门禁→上下文→节拍→伏笔→文风→生成→六维审查→修正
- **CPMS 提示词系统**：80+ 节点，变量插值，版本追踪
- **多 LLM Provider**：OpenAI / Anthropic / Gemini / Ark 统一抽象
- **人工审阅中断**：剧情设计完成后可中断审阅，确认后继续

### 可视化
- 文档间引用关系图（ECharts 力导向/同心圆/树形）
- 断裂引用/循环引用/自引用高亮标注

## 测试

```bash
# 后端单元测试
cd backend
uv run pytest -v --cov=. --cov-report=term

# 特定模块测试
uv run pytest tests/test_writing_api.py -v
uv run pytest tests/test_writing_graph.py -v
uv run pytest tests/test_cpms.py -v

# 前端 E2E 测试
cd frontend
npx playwright test
```

## 文档

- [架构文档](docs/architecture.md)
- [功能规格](specs/)
- [Codex Prompt 模板](prompts/README.md)

## 数据目录

运行时数据存储在 `SHUXIA_DATA_DIR` 环境变量指定的路径（默认 `data/`）：

```
data/
├── shuxia.db              # SQLite 数据库
├── chroma/                # ChromaDB 向量存储
├── logs/                  # 日志
└── packages/              # 导入的亚文化包
    └── {slug}/
        ├── manifest.yaml
        └── docs/
            ├── physics.md
            └── ...
```

## AI 配置

书侠依赖大模型（LLM）和 Embedding 服务来驱动写作引擎。配置优先级：

```
数据库 settings 表 > 环境变量（.env / 容器注入）
```

### 启动检测流程

1. 后端启动时扫描环境变量
2. 前端设置页调用 `/api/settings/ai-status` 获取各项配置状态
3. 已配置 → 显示绿色"已配置"标签 + 来源（环境变量/数据库）
4. 未配置 → 显示红色"待配置"，提示用户填写

### 环境变量

在 `backend/.env` 中配置（Docker 自动挂载只读）：

| 变量 | 说明 | 示例 |
|------|------|------|
| `LLM_API_KEY` | 大模型 API Key | `sk-xxx` |
| `LLM_BASE_URL` | 大模型接口地址 | `https://api.deepseek.com` |
| `LLM_MODEL` | 模型名称 | `deepseek-v4-flash` |
| `SHUXIA_EMBEDDING_KEY` | Embedding API Key | `sk-xxx` |
| `SHUXIA_EMBEDDING_URL` | Embedding 接口地址 | `http://localhost:1234/v1` |
| `SHUXIA_EMBEDDING_MODEL` | Embedding 模型名 | `text-embedding-bge-m3` |

### 在应用中配置

打开应用 → **设置** → **AI 配置**卡片：
- 查看当前每项配置的状态和来源
- 如需覆盖环境变量，在"编辑配置"中填写并保存到数据库
- 数据库中的值优先级高于环境变量

### Docker 中配置

环境变量通过 `.env` 文件挂载进容器（已内置在 `docker-compose.yml`）：

```yaml
volumes:
  - ./backend/.env:/app/.env:ro   # 只读挂载
```

修改 `.env` 后重启容器生效：
```bash
docker compose restart backend
```

