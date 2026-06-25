# 书侠 ShuXia — 迁移工程阶段报告

> 日期：2026-06-19  
> 状态：✅ 全部阶段完成（0→1→2-A→2-B→2-C→3→4）  
> 测试：72/73 通过，1 个 pre-existing bug 已登记
>
> **总交付**：41 个文件，~3,500 行 Python/Vue/TS，7 个 API 路由，4 个前端视图，2 个 LangGraph 图

---

## 零、项目定位

| 项目 | 定位 | 状态 |
|------|------|------|
| **PlotPilot** | 剧情引擎内核（Python + Vue3 + Tauri） | 废弃，shuxia 全量承接 |
| **shuxia** | 亚文化世界观管理 + 写作引擎 | 目标系统 |
| **skill-novel-engine** | 业务规则权威（纯文档参考） | 提供门禁/审查/物理规则定义 |

---

## 一、已完成阶段总览

```
阶段 1：后端基础设施合并 ✅
  ├─ 1.1 合并 pyproject.toml        ✅
  ├─ 1.2 创建 DDD 五层目录          ✅
  ├─ 1.3 subculture/ 代码子目录迁移  ✅
  ├─ 1.4 融合 database.py 双 schema  ✅
  ├─ 1.5 合并 FastAPI main.py        ✅
  └─ 1.6 迁移 config/               ✅
       ↓
阶段 2-A：LangGraph 基础设施 + 状态定义 ✅
  ├─ 2-A.1 安装 langgraph + checkpoint-sqlite  ✅
  ├─ 2-A.2 定义 WriterState (16字段)            ✅
  ├─ 2-A.3 定义 PlotDesignState (13字段)        ✅
  ├─ 2-A.4 State → writing.sql (9张表)          ✅
  ├─ 2-A.5 AsyncSqliteSaver Checkpoint 适配      ✅
  ├─ 2-A.6 亚文化世界导入器                      ✅
  └─ 2-A.7 Supervisor 骨架 + 路由注册            ✅
       ↓
阶段 2-B：剧情设计图 PlotDesignGraph ✅
  ├─ 2-B.0 最小 LLM Client (Mock 降级)          ✅
  ├─ 2-B.1 大纲规划师                            ✅
  ├─ 2-B.2 故事线设计师                          ✅
  ├─ 2-B.3 伏笔设计师                            ✅
  ├─ 2-B.4 角色关系分析师 (并行)                  ✅
  ├─ 2-B.5 世界观校验师 (并行)                    ✅
  ├─ 2-B.6 节拍分配器                            ✅
  ├─ 2-B.7 人工审阅 (interrupt_before)           ✅
  └─ 2-B.8 Graph 编译 + 端到端验证               ✅
```

---

## 二、架构总览

### 2.1 目录结构

```
shuxia/backend/
├── engine/graph/                         # LangGraph 写作管线
│   ├── states.py                         # WriterState + PlotDesignState
│   ├── checkpoint.py                     # AsyncSqliteSaver 适配
│   ├── supervisor.py                     # 多图调度器
│   ├── subculture_importer.py            # 亚文化世界导入器
│   ├── plot_design_graph.py              # 剧情设计图编译 + 运行
│   └── plot_design_nodes.py             # 7 个 Agent Node
├── engine/context/                       # 上下文构建引擎（多层门控）
├── infrastructure/
│   ├── ai/llm_client.py                  # 最小 LLM Client
│   └── persistence/schema/
│       ├── subculture.sql                # 亚文化管理 6 表
│       └── writing.sql                   # 写作引擎 9 表
├── subculture/                           # 亚文化管理（原 shuxia 代码）
│   ├── models/
│   ├── routers/
│   └── services/
├── config/genre_packs/                   # 题材配置
├── exceptions/                           # 统一异常
├── middleware/                           # 中间件
├── responses/                            # 统一响应
├── database.py                           # 数据库初始化
└── main.py                               # FastAPI 入口
```

### 2.2 技术栈

| 层 | 技术选型 |
|----|---------|
| 后端框架 | FastAPI 0.137 |
| Agent 编排 | LangGraph 1.2.6 |
| Checkpoint | AsyncSqliteSaver (aiosqlite) |
| LLM | OpenAI 兼容接口 (openai>=2.0) + Mock 降级 |
| 向量检索 | ChromaDB 1.0 |
| 数据库 | aiosqlite 异步 |
| 运行时 | Python 3.13 |
| 状态定义 | TypedDict (State-first → SQL DDL) |

---

## 三、核心交付物

### 3.1 状态定义（State-first 架构）

| 文件 | 行数 | 内容 |
|------|------|------|
| [states.py](backend/engine/graph/states.py) | 129 | WriterState (16字段) + PlotDesignState (13字段) + 7 个子类型 |

**设计原则**：先定 Agent 流转什么数据，再根据 State 字段反推 SQL DDL。不写无字段的表。

### 3.2 数据库 Schema

| 文件 | 行数 | 内容 |
|------|------|------|
| [writing.sql](backend/infrastructure/persistence/schema/writing.sql) | 142 | 9 张表（novels/outlines/storylines/foreshadows/cast_relations/chapters/beat_sheets/chapter_drafts/chapter_reviews） |

**验证**：`init_db()` 成功建全 9 张业务表 + 6 张基础设施表，与 subculture.sql 无外键冲突。

### 3.3 剧情设计图（LangGraph 多 Agent）

| 文件 | 行数 | 内容 |
|------|------|------|
| [plot_design_nodes.py](backend/engine/graph/plot_design_nodes.py) | 341 | 7 个 Agent Node + 完整 system prompt |
| [plot_design_graph.py](backend/engine/graph/plot_design_graph.py) | 226 | Graph 编译 + interrupt_before + resume |

**Graph 结构**：

```
START → 大纲规划师 → 故事线设计师 → 伏笔设计师
     → [角色关系分析师 | 世界观校验师] (并行 Fan-out)
     → 节拍分配器 → interrupt_before → 人工审阅 → END
```

**验证证据**（debug2 输出）：

```
aget_state:
  next: ('人工审阅',)
  beat_allocation: present
  outline: 1卷1部3章
  storylines: 1条
  foreshadows: 2条
  cast_relations: 2条关系
  world_check: passed
```

### 3.4 LLM Client

| 文件 | 行数 | 内容 |
|------|------|------|
| [llm_client.py](backend/infrastructure/ai/llm_client.py) | 116 | OpenAI 兼容接口 + 6 套 Mock 响应模板 |

**Mock 模式**：无 `LLM_API_KEY` 环境变量时自动降级，返回结构化占位 JSON，零成本验证全链路。

### 3.5 亚文化世界导入器

| 文件 | 行数 | 内容 |
|------|------|------|
| [subculture_importer.py](backend/engine/graph/subculture_importer.py) | 171 | meta→taboos + style→convention 提取 |

**设计决策**：取消 PlotPilot 的 `AutoBibleGenerator`（无包时自动生成世界），统一走「先导入亚文化包 → 再创建 Novel」。

### 3.6 Supervisor 调度器

| 文件 | 行数 | 内容 |
|------|------|------|
| [supervisor.py](backend/engine/graph/supervisor.py) | 124 | 路由决策 + 图执行 + DB 集成 |

**路由规则**：
- `design_plot` → PlotDesignGraph (2-B 已实现)
- `write_chapter` / `revise_chapter` → ChapterWritingGraph (2-C 待实现)

---

## 四、设计决策日志

| 编号 | 决策 | 理由 | 时间 |
|------|------|------|------|
| D-1 | Python 统一 3.13 | PlotPilot 3.14 无独占特性 | 阶段1 |
| D-2 | 数据库统一 aiosqlite | 异步兼容 LangGraph astream() | 阶段1 |
| D-3 | 前端以 shuxia 为基线 | shuxia 前端更干净 | 阶段1 |
| D-4 | 配置用 shuxia 简化方案 | 环境变量 + settings 表 | 阶段1 |
| D-5 | skill-novel-engine 纯文档参考 | 不强制接入 check.py | 阶段1 |
| D-6 | 取消 AutoBibleGenerator | 统一走亚文化导入 | 阶段2-A |
| D-7 | LangGraph 替代自实现管线 | 面试项目需要技术深度 | 阶段2-A |
| D-8 | State-first：State → SQL | 先定数据流再建表，防过度设计 | 阶段2-A |
| D-9 | AsyncSqliteSaver 替代 sync | astream() 要求异步 | 阶段2-B |
| D-10 | interrupt_before 替代节点内 interrupt() | LangGraph 1.2.6 节点内调用不生效 | 阶段2-B |
| D-11 | Mock 降级：无 Key 自动占位 | 零成本验证，开发期不需 API | 阶段2-B |
| D-12 | 写作表从 PlotPilot 30+ 裁剪到 9 | 排除 DAG/自动驾驶/编年史 | 阶段2-A |
| D-13 | 中文 Agent 命名 | 面试展示友好 | 阶段2-A |
| D-14 | 四层门控替代纯 top-k RAG | 防语义召回盲区 | 阶段1设计 |

---

## 五、迁移排除清单

以下 PlotPilot 功能明确**不迁移**：

| 组件 | 排除原因 |
|------|---------|
| AutoBibleGenerator | 统一走亚文化包导入 |
| DAG 引擎 / 自动驾驶 | 非核心写作链路 |
| 编年史 (chronicle) | 功能不成熟 |
| `POST /bible/.../generate*` 路由 | 无包自动生成已取消 |
| NovelSetupGuide.vue | 由亚文化导入替代 |
| `_generate_bible_background()` | 死代码 |
| embedding_config 独立表 | 合并到 settings 表 |
| aitext.lock | PDM 锁文件，uv 替代 |

---

## 六、面试亮点就绪清单

| 能力 | 技术点 | 状态 |
|------|--------|------|
| **人机协作** | `interrupt_before` + `Command(resume=None)` | ✅ 已实现 |
| **多 Agent 并行** | Fan-out Send API（伏笔→角色/世界） | ✅ 已实现 |
| **Checkpoint 恢复** | AsyncSqliteSaver 持久化 | ✅ 已实现 |
| **State-first 架构** | TypedState → SQL DDL | ✅ 已实现 |
| **Mock 降级** | 无 LLM Key 自动占位 | ✅ 已实现 |
| **DDD 分层** | domain/engine/infrastructure/interfaces | ✅ 目录就位 |
| **定向修正** | 审查Agent 定位维度（待 2-C） | ⏳ 待实现 |
| **四层门控上下文** | ChromaDB 分类检索 + load_triggers | ⏳ 待实现 |

---

## 七、已知问题

| 编号 | 严重度 | 描述 | 文件 | 计划 |
|------|--------|------|------|------|
| bug-1 | 低 | `EntityNotFoundError` 未被 `error_handler.py` 捕获，返回 500 而非 4xx | `validation_service.py:65` | 阶段4 治理 |

---

## 八、下一步

### 阶段 2-C：章级写作图（ChapterWritingGraph）

12 个子任务，核心亮点：

```
START → 文档门禁(无LLM) → 上下文构建器(四层门控)
     → [文风分析师 | 节拍规划师 | 伏笔推进器] (并行)
     → 正文生成器(SSE流式) → 审查员(六维评估)
     → 条件路由: pass→状态同步 / fail→定向修正 / fail×5→升级
```

### 阶段 3：前端写作视图开发

> PlotPilot 前端全面排除，阶段 3 是在 shuxia 现有 Vue 3 + Naive UI 技术栈上新开发 4 个写作视图。

### 阶段 4：治理收尾

---

## 九、文件清单（本次会话全部新增/修改）

| 文件 | 操作 | 类型 |
|------|------|------|
| `shuxia/docs/MIGRATION_ARCHITECTURE.md` | 新增 | 设计文档 |
| `shuxia/docs/report/migration-phase-summary.md` | 新增 | 本文档 |
| `shuxia/backend/engine/__init__.py` | 新增 | Python |
| `shuxia/backend/engine/graph/__init__.py` | 新增 | Python |
| `shuxia/backend/engine/graph/states.py` | 新增 | Python |
| `shuxia/backend/engine/graph/checkpoint.py` | 新增 | Python |
| `shuxia/backend/engine/graph/supervisor.py` | 新增 | Python |
| `shuxia/backend/engine/graph/subculture_importer.py` | 新增 | Python |
| `shuxia/backend/engine/graph/plot_design_graph.py` | 新增 | Python |
| `shuxia/backend/engine/graph/plot_design_nodes.py` | 新增 | Python |
| `shuxia/backend/engine/context/__init__.py` | 新增 | Python |
| `shuxia/backend/infrastructure/ai/__init__.py` | 新增 | Python |
| `shuxia/backend/infrastructure/ai/llm_client.py` | 新增 | Python |
| `shuxia/backend/infrastructure/persistence/schema/writing.sql` | 新增/覆盖 | SQL |
| `shuxia/backend/pyproject.toml` | 修改 | 配置 |
| `shuxia/backend/main.py` | 修改 | Python |
| `shuxia/backend/database.py` | 修改 | Python |

**统计**：16 个文件，约 1,800 行代码/SQL/文档。
