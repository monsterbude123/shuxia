# CODEMAP: Backend — DDD 四层架构

> 文件: `docs/CODEMAPS/backend-overview.md`
> 版本: v0.6 | 日期: 2026-06-23 | 覆盖: `backend/` 全部模块

---

## 模块地图

```
backend/
├── main.py                           ← FastAPI 应用入口 + 生命周期
├── database.py                       ← SQLite 初始化（按模块加载 schema）
├── pyproject.toml                    ← Python 依赖 (uv)
│
├── interfaces/api/v1/                ← [接口层] 写作引擎 API
│   ├── writing.py                    ← 12+ 路由：novel CRUD / 总纲 / 分卷 / 章节 / 角色 / 审计
│   ├── world_builder.py              ← 世界观构建器路由
│   ├── settings.py                   ← AI 配置状态 + 日志
│   └── reimport_route.py             ← 重新导入亚文化包
│
├── subculture/                       ← [核心域] 亚文化世界观管理
│   ├── models/
│   │   ├── subculture.py             ← Pydantic 模型（Package/Document/Category/Dimension/Validation）
│   │   └── schemas.py                ← API Request/Response Schema
│   ├── routers/
│   │   ├── packages.py               ← 包 CRUD（list/get/create/delete）
│   │   ├── import_export.py          ← ZIP/文件夹导入/导出
│   │   ├── documents.py              ← 文档列表/阅读/搜索
│   │   ├── validation.py             ← 五维验证/术语红线触发
│   │   └── dimensions.py             ← 维度 CRUD（v0.6 新增）
│   └── services/
│       ├── package_service.py        ← 包业务逻辑
│       ├── import_service.py         ← ZIP 安全解压 + manifest 解析
│       ├── export_service.py         ← PlotPilot 兼容 ZIP 导出
│       ├── document_service.py       ← 文档索引/搜索
│       ├── validation_service.py     ← 五维评分 + 9 组 TERM_REDLINES
│       ├── term_scanner.py           ← 术语扫描引擎
│       ├── scoring.py                ← 评分算法
│       ├── ref_parser.py             ← Markdown 引用解析
│       ├── graph_service.py          ← 引用图构建 + 循环/断裂检测
│       ├── embedding_service.py      ← BGE-M3 向量化
│       ├── chroma_store.py           ← ChromaDB 嵌入式存储
│       ├── audit_service.py          ← 审计服务
│       └── evaluate_service.py       ← 六维评估
│
├── engine/                           ← [核心域] AI 写作引擎
│   ├── graph/
│   │   ├── states.py                 ← WriterState(16字段) + PlotDesignState(13字段)
│   │   ├── supervisor.py             ← 双图调度器
│   │   ├── plot_design_graph.py      ← PlotDesignGraph 编译（7 Agent SSE）
│   │   ├── plot_design_nodes.py      ← 大纲规划/故事线/伏笔/角色/世界观/节拍/中断 7 个 AgentNode
│   │   ├── chapter_writing_graph.py  ← ChapterWritingGraph 编译（10 Agent + 审查循环）
│   │   ├── chapter_writing_nodes.py  ← 门禁/上下文/节拍/伏笔/文风/生成/审查/修正 10 个 AgentNode
│   │   ├── checkpoint.py             ← AsyncSqliteSaver 持久化
│   │   └── subculture_importer.py    ← 亚文化→小说 world_info 维度化映射
│   └── context/
│       └── __init__.py               ← T0-T3 洋葱上下文构建器
│
├── infrastructure/                   ← [基础设施层]
│   ├── ai/
│   │   ├── llm_client.py             ← LLM Client（统一入口 + Mock 降级）
│   │   ├── cpms/manager.py           ← CPMS 提示词管理系统（80+ 节点，6 类别）
│   │   └── providers/
│   │       ├── base.py               ← BaseProvider 抽象基类
│   │       ├── openai_provider.py    ← OpenAI/Ark 兼容 Provider
│   │       └── provider_factory.py   ← ProviderFactory 热切换
│   └── persistence/schema/
│       ├── subculture.sql            ← 亚文化管理 7 表 DDL
│       └── writing.sql               ← 写作引擎 15 表 DDL
│
├── exceptions/
│   └── domain.py                     ← ShuxiaError/EntityNotFound/ValidationError/ImportError
│
├── middleware/
│   └── error_handler.py              ← 全局异常中间件 → {success, message, code, details}
│
├── responses/
│   └── api.py                        ← 统一响应模型
│
├── config/
│   ├── genre_packs/                  ← 题材包 YAML 配置
│   │   ├── base.yaml                 ← 基础配置
│   │   ├── xuanhuan.yaml             ← 玄幻题材
│   │   ├── dushi.yaml                ← 都市题材
│   │   └── romance.yaml              ← 言情题材
│   └── generation_profiles.yaml      ← 生成配置
│
└── tests/                            ← 测试
    ├── conftest.py                   ← pytest fixtures
    ├── test_models.py                ← 模型测试
    ├── test_services.py              ← 服务测试
    ├── test_api.py                   ← API 测试
    ├── test_writing_api.py           ← 写作引擎 API 测试
    ├── test_writing_graph.py         ← LangGraph 管线测试
    ├── test_cpms.py                  ← CPMS 提示词系统测试
    ├── test_providers.py             ← LLM Provider 测试
    ├── test_dimensions_api.py        ← 维度管理测试
    ├── test_error_handler.py         ← 错误处理测试
    ├── test_roundtrip.py             ← 导入导出一致性测试
    └── test_interrupt_debug.py       ← 中断调试测试
```

---

## DDD 四层依赖关系

```
interfaces/api/v1/          ← 调用 subculture.routers + engine
  ↓ 不可反向依赖
subculture/                  ← 调用 infrastructure.ai + infrastructure.persistence
engine/                      ← 调用 infrastructure.ai + infrastructure.persistence + subculture.services
  ↓ 不可反向依赖
infrastructure/ai/           ← 调用 providers/ + cpms/
infrastructure/persistence/  ← SQL DDL（无业务逻辑）
```

---

## 关键数据流

### 导入亚文化包

```
POST /api/packages/import/zip
  → import_export.py 路由
  → import_service.py → safe_extract() → 安全检查
  → manifest 解析 → 分类/触发词/查询链
  → embedding_service.py → BGE-M3 向量化 → chroma_store.py
  → validation_service.py → 五维评分 + TERM_REDLINES 扫描
  → package_service.py → packages + documents + dimensions 写入 SQLite
  → 响应 {success, data: package}
```

### 章节写作

```
POST /api/writing/novels/{id}/chapters/write
  → writing.py 路由
  → chapter_writing_graph.py 编译
  → DOC SYNC GATE 门禁
  → context/ T0-T3 上下文构建
  → [并行] 文风分析 + 节拍规划 + 伏笔推进
  → CPMS 提示词 → llm_client.py → ProviderFactory → LLM API
  → SSE 流式输出正文
  → 6 维审查（宪法/术语/角色/剧情/文风/结构）
  → 修正循环（最多 5 轮）→ 定稿
  → checkpoint.py 持久化
```

---

## 22 张数据表

| 域 | Schema 文件 | 表 |
|----|-----------|-----|
| 亚文化管理 | `subculture.sql` | packages, documents, categories, query_chains, validations, dimensions, settings |
| 写作引擎 | `writing.sql` | novels, chapters, beat_sheets, storylines, foreshadows, bibles, prompt_nodes, llm_configs, novel_snapshots, outlines, volume_skeletons, chapter_cast, character_arcs, character_trails, chat_logs |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.6 | 初始创建：覆盖 backend/ 全部模块地图 + DDD 依赖 + 关键数据流 |
