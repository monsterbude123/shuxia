# PlotPilot → shuxia 写作能力迁移架构文档

> **DOC FIRST 产物**：本文档是代码迁移的前置门禁。文档未确认前，禁止动代码。
> **创建时间**：2026-06-19
> **状态**：✅ 全部完成

---

## 一、迁移目标与边界

### 1.1 三项已确认决策

| 决策项 | 选择 | 含义 |
|--------|------|------|
| skill-novel-engine 思想落地 | 纯文档参考 | 不强制接入 check.py/evaluate.py 等脚本，仅作方法论参考 |
| PlotPilot 去留 | 废弃，shuxia 全量承接 | 迁移完成后 PlotPilot 归档 |
| 迁移粒度 | 核心写作链路 | 多余的、与写作无关的不迁移 |

### 1.2 迁移范围（核心写作链路）

**迁移（写作核心）**：
- LLM 服务层（多 Provider + 统一抽象）
- CPMS 提示词系统（80+ 节点 + SQLite 持久化）
- AI 调用网关（InvocationPolicy 状态机）
- 领域实体（Novel/Chapter/Bible/Cast/Knowledge/Foreshadowing/Prop）
- 十步写作管线（BaseStoryPipeline）
- 上下文构建器（洋葱模型 T0-T3）
- Beat 规划（beat_planner + beat_continuation）
- 题材 Agent 系统（11 题材 + 5 Skill）
- 流派包配置（genre_packs + generation_profiles）
- 前端写作工作台（章节写作/角色/伏笔/质量面板）

**不迁移（辅助/与写作无关）**：
- PlotPilot 的亚文化包管理代码（`domain/subculture/` + 相关 API）—— 已有 bug 已还原，shuxia 自有更完善的亚文化管理
- DAG 编排引擎（36 节点 LangGraph）—— 与十步管线并行的另一路径，非必需
- 自动驾驶守护（daemon_host/daemon_loop/engine_daemon）—— 全托管模式，可选
- 编年史（codex）、读者模拟（reader）、演化系统（evolution）、治理系统（governance）—— 辅助增强，非写作核心
- 检查点/快照系统（checkpoint/snapshot 的复杂版本管理）—— 保留基础快照即可
- 工作台沙箱（workbench sandbox）—— 辅助

### 1.3 保留（shuxia 现有）

shuxia 的亚文化管理能力全部保留，作为写作上下文的 T0 层数据源：
- packages/documents/query_chains/categories/validations/settings 6 张表
- 导入（ZIP/文件夹）/导出/检索（语义+子串）/验证（5维+术语扫描）/依赖图

---

## 二、现状架构对比

### 2.1 技术栈对比

| 维度 | PlotPilot | shuxia | 融合策略 |
|------|-----------|--------|---------|
| 后端语言 | Python 3.14 | Python 3.13 | 统一到 3.13（shuxia 现状，PlotPilot 无 3.14 独占特性） |
| Web 框架 | FastAPI | FastAPI | 一致，合并 |
| 数据库 | SQLite（同步 sqlite3 + connection_pool） | SQLite（异步 aiosqlite） | **关键冲突**，见 §3.3 |
| 向量库 | ChromaDB（默认）/ FAISS / Qdrant | ChromaDB | 统一用 ChromaDB |
| Embedding | OpenAI 兼容 / 本地 bge-small-zh | BGE-M3（OpenAI 兼容客户端） | 统一到 shuxia 的 BGE-M3 方案 |
| LLM 接入 | OpenAI/Anthropic/Gemini/Ark 多 Provider | 无 | 迁移 PlotPilot 的多 Provider |
| 前端框架 | Vue 3.5 + TS + Naive UI + Tauri | Vue 3.5 + TS + Naive UI + Tauri | 一致，合并 |
| 状态管理 | Pinia（多 store） | Pinia（2 store） | 合并 store |
| 图表 | ECharts | ECharts | 一致 |
| 包管理 | aitext.lock（非标准） | uv + pyproject.toml | 统一到 uv + pyproject.toml |

### 2.2 后端目录结构对比

```
PlotPilot/                          shuxia/backend/
├── application/    (应用服务)      ├── models/        (Pydantic 模型)
├── domain/         (领域层)         ├── routers/       (API 路由)
├── engine/         (引擎内核)       ├── services/      (业务服务)
├── infrastructure/ (基础设施)       ├── middleware/    (中间件)
├── interfaces/     (接口层)         ├── tests/         (测试)
├── config/         (配置)           ├── database.py
├── frontend/       (前端)           ├── main.py
├── cli.py                          └── pyproject.toml
└── aitext.lock
```

**差异**：PlotPilot 采用 DDD 五层分层，shuxia 采用扁平结构。

### 2.3 数据库 schema 对比

| PlotPilot（30+ 表） | shuxia（6 表） | 关系 |
|---------------------|----------------|------|
| novels / chapters / beat_sheets | — | 写作核心，需新增 |
| triples / triple_* / knowledge / chapter_summaries | — | 知识图谱，需新增 |
| story_nodes / chapter_elements / chapter_scenes | — | 故事结构，需新增 |
| bibles / bible_* / unified_characters / unified_character_relationships | — | 设定库，需新增 |
| storylines / storyline_milestones / plot_arcs / plot_points | — | 故事线/弧光，需新增 |
| foreshadows / novel_foreshadow_registry | — | 伏笔，需新增 |
| voice_vault / voice_fingerprint / chapter_style_scores | — | 文风，需新增 |
| prompt_templates / prompt_nodes / prompt_versions / prompt_workflows / prompt_bindings / variable_registry / prompt_debug_logs | — | CPMS，需新增 |
| embedding_config / llm_config_meta / llm_profiles | — | LLM 配置，需新增 |
| novel_snapshots / novel_checkpoints / novel_branches | — | 快照，按需新增 |
| chapter_evolution_* | — | 演化，不迁移 |
| dag_versions | — | DAG，不迁移 |
| — | packages / documents / query_chains / categories / validations / settings | 亚文化管理，保留 |

---

## 三、目标架构设计

### 3.1 目标目录结构

采用 PlotPilot 的 DDD 分层，shuxia 现有代码并入对应层。**shuxia/backend/ 作为后端根**。

```
shuxia/
├── backend/
│   ├── application/              # 应用服务层（从 PlotPilot 迁移）
│   │   ├── ai/                   # AI 应用服务
│   │   ├── ai_invocation/        # AI 调用网关
│   │   ├── blueprint/            # 规划服务
│   │   ├── core/                 # 核心服务（novel/chapter/export）
│   │   ├── engine/               # 引擎应用服务
│   │   │   ├── services/         # 上下文构建/Beat规划/章后管线
│   │   │   └── theme/            # 题材 Agent 系统
│   │   ├── workflows/            # 写作工作流
│   │   └── world/                # 世界观服务
│   ├── domain/                   # 领域层（从 PlotPilot 迁移）
│   │   ├── ai/                   # AI 领域服务（LLM/向量/摘要）
│   │   ├── bible/                # 设定库聚合
│   │   ├── cast/                 # 卡司图聚合
│   │   ├── knowledge/            # 故事知识
│   │   ├── novel/                # 小说聚合根
│   │   ├── prop/                 # 道具聚合
│   │   └── shared/               # 共享基类
│   ├── engine/                   # 引擎内核（从 PlotPilot 迁移）
│   │   ├── pipeline/             # 十步写作管线
│   │   ├── runtime/              # 运行时委托
│   │   └── core/                 # 引擎核心实体
│   ├── infrastructure/           # 基础设施层（从 PlotPilot 迁移）
│   │   ├── ai/                   # AI 基础设施
│   │   │   ├── providers/        # LLM Provider
│   │   │   ├── prompt_packages/  # CPMS 提示词包
│   │   │   └── *.py              # LLM 客户端/向量库等
│   │   └── persistence/          # 持久化
│   │       └── database/         # 数据库 schema + 迁移
│   ├── interfaces/               # 接口层（从 PlotPilot 迁移）
│   │   └── api/                  # API 路由 + 中间件
│   ├── subculture/               # 亚文化管理（shuxia 现有，重组）
│   │   ├── models/               # ← shuxia/models
│   │   ├── routers/              # ← shuxia/routers
│   │   ├── services/             # ← shuxia/services
│   │   └── middleware/           # ← shuxia/middleware
│   ├── config/                   # 配置（从 PlotPilot 迁移）
│   │   ├── genre_packs/          # 流派包
│   │   ├── generation_profiles.yaml
│   │   └── policy_packs.yaml
│   ├── database.py               # 统一数据库初始化（融合两套 schema）
│   ├── main.py                   # 统一 FastAPI 入口
│   └── pyproject.toml            # 统一依赖
├── frontend/                     # 前端（合并）
│   └── src/
│       ├── api/                  # 合并 API 客户端
│       ├── views/                # 合并视图
│       ├── components/           # 合并组件
│       └── stores/               # 合并 store
├── bin/
│   └── restart.sh                # 重启脚本（适配新结构）
└── docs/
    └── MIGRATION_ARCHITECTURE.md # 本文档
```

### 3.2 模块边界与依赖方向

```
┌─────────────────────────────────────────────────────┐
│ interfaces/ (API 路由)                                │
├─────────────────────────────────────────────────────┤
│ application/ (应用服务)                              │
│   ├── 写作服务 ──依赖──→ subculture/ (亚文化管理)    │
│   └── subculture/ (亚文化管理，独立)                  │
├─────────────────────────────────────────────────────┤
│ domain/ (领域实体)                                    │
├─────────────────────────────────────────────────────┤
│ engine/ (写作引擎内核)                                │
├─────────────────────────────────────────────────────┤
│ infrastructure/ (基础设施：AI/持久化)                 │
└─────────────────────────────────────────────────────┘
```

**关键边界规则**：
- `subculture/` 模块独立，不依赖写作模块（亚文化管理可在无写作时独立运行）
- `application/` 的写作服务可依赖 `subculture/`（读取亚文化包作为上下文）
- `subculture/` 不反向依赖写作模块
- 这符合项目规则"模块UI内聚"——亚文化管理 UI 与写作 UI 分组，后端层面整合

### 3.3 数据库融合方案

**冲突**：PlotPilot 用同步 sqlite3 + connection_pool，shuxia 用异步 aiosqlite。

**解决方案**：统一到 **aiosqlite（异步）**。

**融合 schema 策略**：
1. 保留 shuxia 的 6 张表（packages/documents/query_chains/categories/validations/settings）原样
2. 新增 PlotPilot 的写作核心表（见 §2.3）
3. **关键关联**：在 `novels` 表新增 `subculture_id TEXT NOT NULL`，外键关联 `packages(id)`
   - 亚文化包是**可复用沙盘**——一个包可服务多部 Novel，一部 Novel 绑定一个包
   - Novel 创建时强制绑定已导入的亚文化包，无包不能创建
4. 不迁移的表（chapter_evolution_*/dag_versions 等）直接跳过
5. 迁移脚本：`subculture.sql` + `writing.sql`（已就位）

**数据库文件**：统一为 `data/shuxia.db`。

### 3.4 亚文化优先设计（Subculture-First Architecture）

> **核心原则**：skill-novel-engine 是业务权威（定义维度、验证规则、分类映射），PlotPilot 是代码模式参考（上下文构建、管线架构、RAG 集成）。

#### 3.4.1 亚文化 = 可复用沙盘

```
                    ┌──────────────────────────────────┐
                    │  亚文化包（packages 表）            │
                    │  ├─ physics/ 物理法则文档          │
                    │  ├─ geography/ 地理文档            │
                    │  ├─ faction/ 势力文档              │
                    │  ├─ character/ 角色文档            │
                    │  ├─ culture/ 文化文档              │
                    │  ├─ technique/ 功法文档            │
                    │  └─ meta/ 元规则文档               │
                    └──────────┬───────────────────────┘
                               │ 一对多
                    ┌──────────┼──────────┐
                    ▼          ▼          ▼
               Novel A     Novel B     Novel C
              （同一世界观下的不同故事）
```

- 亚文化包**独立创建**（上传 .zip / 从文件夹导入 / 平台内创建）
- 一部 Novel **选择一个**亚文化包
- 一个亚文化包**可被多部 Novel 复用**
- 亚文化和小说正文**解耦**——修改亚文化文档不影响已完成章节

#### 3.4.2 世界构建：导入替代生成

| PlotPilot 旧流程 | shuxia 新流程 |
|-----------------|--------------|
| 创建 Novel → 前端引导 → LLM 流式生成 Bible | 创建/导入亚文化包 → 创建 Novel（绑定包） → 自动导入世界 |
| AutoBibleGenerator 调 LLM 自由生成 5 维 | SubcultureWorldImporter 读取包文档，按 skill-novel-engine 维度映射 |
| 每次新建都要等 LLM 生成 | 亚文化包一次准备，多次复用 |
| 维度固定（core_rules/geography/society/culture/daily_life） | 维度由 skill-novel-engine 定义，可扩展 |

**排除迁移的 PlotPilot 模块**：
- `AutoBibleGenerator`（LLM 自由生成世界观）
- `POST /bible/novels/{id}/generate` / `generate-stream` API
- `POST /novels/{id}/bible/generate` 别名路由
- `NovelSetupGuide.vue`（前端引导生成向导）
- `_generate_bible_background()` 死代码

#### 3.4.3 写作时上下文召回：多层门控

纯语义搜索存在召回盲区（语义相似 ≠ 因果相关），采用**四层门控**保证创作不因局部信息失真。详见 §5.1。

#### 3.4.4 写作管线引擎：LangGraph 多 Agent 编排

> 技术选型：LangGraph 负责 Agent 状态图编排（条件路由 + Checkpoint + 并行汇合），PlotPilot BaseStoryPipeline 的代码模式作为 Agent 实现参考。

```
┌──────────────────────────────────────────────────────────────┐
│                   Supervisor（调度Agent）                     │
│   ┌─────────────────────┐    ┌────────────────────────────┐  │
│   │ 剧情设计图            │    │ 章级写作图                  │  │
│   │ 大纲→故事线→弧光      │    │ 门禁→上下文→并行Agent→     │  │
│   │ →伏笔→节拍分配→      │    │ 生成→审查→定向修正         │  │
│   │ 人工审阅(interrupt)  │    │ →状态同步                  │  │
│   └─────────────────────┘    └────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

**面试亮点**：
- `interrupt()` 人机协作 —— 骨架/伏笔/弧光输出后暂停等用户确认
- 多 Agent 并行 Fan-out —— 文风/节拍/伏笔三个 Agent 同时工作
- Checkpoint 持久化（SqliteSaver→shuxia.db）—— 中断续写从断点恢复
- 定向修正循环 —— 审查Agent定位具体违规维度，只修正对应部分，不重写全章

### 3.5 前端融合方案

**导航结构**（App.vue 侧边栏）：
```
┌─ 亚文化管理（shuxia 现有）
│   ├─ 亚文化包列表
│   ├─ 导入
│   └─ 设置
└─ 写作工作台（PlotPilot 迁移）
    ├─ 小说列表
    ├─ 工作台（章节写作）
    ├─ 角色/卡司
    ├─ 伏笔
    └─ 质量面板
```

**API 客户端合并**：
- shuxia 现有 `api/client.ts` 保留作为亚文化管理 API
- PlotPilot 的 38 个 API 模块迁入 `api/writing/` 子目录
- 统一 axios 实例 + 错误处理（沿用 shuxia 的 `api/error.ts`）

**端口统一**：后端 8765（shuxia 现状），前端 5173（shuxia 现状）。PlotPilot 的 8005/8000 废弃。

---

## 四、迁移阶段与顺序

### 阶段 0：迁移设计（本文档）

| # | 任务 | 状态 |
|---|------|------|
| 0.1 | 起草迁移架构文档 | ✅ 本文档 |
| 0.2 | 用户确认文档 | ✅ 已确认 |

### 阶段 1：后端基础设施合并

| # | 任务 | 状态 |
|---|------|------|
| 1.1 | 合并 pyproject.toml | ✅ |
| 1.2 | 创建目录结构 | ✅ |
| 1.3 | 迁移 shuxia 现有代码到 subculture/ | ✅ |
| 1.4 | 融合 database.py | ✅ |
| 1.5 | 合并 main.py | ✅ |
| 1.6 | 迁移 config/ | ✅ |

### 阶段 2-A：LangGraph 基础设施 + 状态定义

> ✅ 全部完成。

### 阶段 2-B：剧情设计图（PlotDesignGraph）

> ✅ 全部完成。7 Agent → interrupt → resume 端到端通过。

### 阶段 2-C：章级写作图（ChapterWritingGraph）

> ✅ 全部完成。11 Agent + 条件路由修正循环 + SSE 流式输出 + Provider 工厂 + CPMS。

### 阶段 3：前端写作视图开发

> ✅ 全部完成。Novel管理页 + 剧情设计工作台 + 章节写作工作台 + 管线状态面板。

### 阶段 4：治理与收尾

> ✅ 全部完成。文档更新，验证通过。 |

---

## 五、关键集成点详解

### 5.1 上下文召回：多层门控方案

> **动机**：纯 `ChromaDB.search(query, k=5)` 存在召回盲区——语义相似 ≠ 因果相关。例如写"严峰工厂区追杀"场景，physics/faction/角色锚点类文档可能被 geography 文档挤出 top-5，导致 AI 不知道灵场衰减 40%、不知道严峰不能调监控。

#### 四层门控架构

```
写作请求（章节=85, 场景="严峰在工厂区追杀", 角色=[严峰, 陆之一])
    │
    ├─ 第0层：硬约束注入（不检索，无条件加载）
    │   ├─ Novel.taboos（亚文化 meta 文档的宪法规约）
    │   ├─ Novel.style_convention（文风公约）
    │   ├─ genre_pack.anti_guidelines（题材禁区）
    │   └─ 场景角色行为锚点 ← 角色在场=锚点必加载
    │       （严峰→不能调监控，陆之一→不正面战斗）
    │
    ├─ 第1层：触发式必加载（load_triggers 匹配）
    │   └─ 亚文化包 manifest 的 load_triggers 机制
    │       文档声明 trigger=["灵场","追猎","工厂","万象宗"]
    │       → 场景命中任一 trigger → 必加载该文档
    │       → 文档作者（用户）定义"什么时候需要我"
    │
    ├─ 第2层：分类门控语义搜索（每类独立检索，保底覆盖）
    │   ├─ ChromaDB.search(category="physics", query, k=2)   ← 物量法则维
    │   ├─ ChromaDB.search(category="faction", query, k=2)   ← 势力/组织维
    │   ├─ ChromaDB.search(category="technique", query, k=2) ← 功法/技艺维
    │   ├─ ChromaDB.search(category="character", query, k=2) ← 角色深度维
    │   └─ ChromaDB.search(category="geography", query, k=1) ← 地理维
    │   → 保证每个业务维度至少一条上下文，不被挤出
    │
    └─ 第3层：动态填充（token 预算剩余）
        ├─ ChromaDB.search(query, k=N) ← 按剩余 token 动态确定 N
        ├─ 前文章节摘要
        └─ 历史伏笔/风格基准样本
```

#### 对比评估

| | 纯 top-k=5 | 多层门控 |
|---|-----------|---------|
| 召回物理法则 | 不确定（可能被挤出） | 保证（physics 类独立 2 条） |
| 角色锚点 | 不确定 | 保证（第0层强制注入） |
| 组织/势力约束 | 不确定 | 保证（faction 类独立 2 条） |
| Token 效率 | 固定 5 份 | 保底 11 份 + 动态扩展 |
| 文档作者意图 | 无（纯算法猜） | 有（load_triggers 由作者定义） |

#### ChromaDB 分类门控实现

```python
# 需要扩展 ChromaDB metadatas 包含 category 字段
# 当前 import_service.py 已存 category → 加一行 metadatas 即可

# 全局 top-k（旧方案，有盲区）
chroma_store.search(package_id, query, k=5)

# 分类门控（新方案，每类独立）
results = []
for cat, k in [("physics", 2), ("faction", 2), ("technique", 2),
               ("character", 2), ("geography", 1)]:
    results += chroma_store.search(package_id, query, k=k,
        where={"category": cat})
# 合并去重 → 保底每个维度有上下文
```

#### 改造代价

| 改动 | 文件 | 行数 |
|------|------|------|
| ChromaDB add_documents 增加 category metadata | `chroma_store.py` | +1 行 |
| ChromaDB search 增加 where 过滤 | `chroma_store.py` | +3 行 |
| 门控逻辑实现 | `engine/context/gate_builder.py`（新建） | ~80 行 |
| load_trigger 匹配 | `engine/context/load_trigger_matcher.py`（新建） | ~40 行 |

> ChromaDB Collection.add() 原生支持 metadatas 过滤，Collection.query() 原生支持 where 条件。改动量极小。

### 5.4 LangGraph 多 Agent 管线架构

#### 5.4.1 剧情设计图（PlotDesignGraph）

```
                        START
                          │
                   ┌──────▼──────┐
                   │ 大纲规划师    │  ← LLM：拆分卷/部/幕
                   └──────┬──────┘
                          │
                   ┌──────▼──────┐
                   │ 故事线设计师  │  ← LLM：每条线起止章+里程碑
                   └──────┬──────┘
                          │
                   ┌──────▼──────┐
                   │ 伏笔设计师    │  ← LLM+查表：每卷≥2条伏笔，回收节点
                   └──────┬──────┘
                          │
         ┌────────────────┼────────────────┐
         │                │                │
  ┌──────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
  │ 角色关系分析师│ │ 世界观校验师  │ │ 节拍分配器    │  ← 并行Fan-out
  │ (LLM+查表)   │ │ (RAG+规则)   │ │ (LLM+查表)   │
  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘
         │                │                │
         └────────────────┼────────────────┘
                          │ merge
                   ┌──────▼──────┐
                   │ 人工审阅      │  ← interrupt()暂停，前端展示整份设计
                   │              │     用户审阅/修改 → Command(resume=...)
                   └──────┬──────┘
                          │ confirm
                         END
```

#### 5.4.2 章级写作图（ChapterWritingGraph）

```
                        START
                          │
                   ┌──────▼──────┐
                   │ 文档门禁      │  ← 无LLM，纯查表：角色档案/宪法/伏笔
                   │              │     不通过→返回缺失清单，拒绝写作
                   └──────┬──────┘
                          │ pass
                   ┌──────▼──────┐
                   │ 上下文构建器  │  ← 四层门控：T0强制+T1触发+T2分类+T3动态
                   └──────┬──────┘
                          │
         ┌────────────────┼────────────────┐
         │                │                │
  ┌──────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
  │ 文风分析师    │ │ 节拍规划师    │ │ 伏笔推进器    │  ← 并行Fan-out
  │ 风格基准注入  │ │ 本章节拍JSON │ │ 需推进伏笔清单 │
  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘
         │                │                │
         └────────────────┼────────────────┘
                          │ merge
                   ┌──────▼──────┐
                   │ 正文生成器    │  ← LLM：流式SSE写正文
                   └──────┬──────┘
                          │
                   ┌──────▼──────┐
                   │ 审查员        │  ← LLM+规则：六维评估
                   │              │     输出 {passed, dimensions:{...}}
                   └──────┬──────┘
                          │
            ┌─────────────┼─────────────┐
            │ pass        │ fail<5轮    │ fail=5轮
            ▼             ▼             ▼
     ┌──────────┐  ┌──────────┐  ┌──────────┐
     │ 状态同步器 │  │ 定向修正器 │  │ 升级节点  │  ← 5轮上限→人工介入
     │ 落盘进度   │  │ 只修违规维│  │ 人工接管  │
     │ 伏笔/角色  │  │ 不重写全章│  │          │
     └────┬─────┘  └────┬─────┘  └──────────┘
          │             │
          ▼             └────→ 回到审查员
         END
```

#### 5.4.3 Checkpoint 持久化

```python
from langgraph.checkpoint.sqlite import SqliteSaver

# 复用 database.py 的 DB_PATH
checkpointer = SqliteSaver.from_conn_string(DB_PATH)

chapter_graph = chapter_builder.compile(checkpointer=checkpointer)
plot_design_graph = plot_builder.compile(checkpointer=checkpointer)

# 中断续写
config = {"configurable": {"thread_id": "novel-1-ch86"}}
# 每步存档，断电/重启后从断点恢复
for event in chapter_graph.stream(initial_state, config):
    ...
```

#### 5.4.4 面试亮点总结

| 能力 | 技术点 | 说服力 |
|------|--------|--------|
| 人机协作 | `interrupt()` + `Command(resume=...)` | 这是面试中"降低 AI 幻觉"的实际方案 |
| 多 Agent 并行 | Fan-out → 汇合（Send API） | 实打实的并行编排，不是概念 |
| Checkpoint 恢复 | SqliteSaver 原生持久化 | 回答"鲁棒性"问题时的硬证据 |
| 定向修正 | 条件路由 + ReviseNode 粒度控制 | 比 PlotPilot 全章重试更高效 |
| 状态驱动架构 | TypedState → SQL DDL | 先定数据流再建表——DDD 落地 |

---

## 六、风险与对策

| 风险 | 等级 | 对策 |
|------|------|------|
| 同步→异步 DB 迁移导致死锁/性能问题 | 高 | PlotPilot 的 persistence_queue 单写者机制保留，aiosqlite 连接级串行化；分阶段迁移，每阶段跑性能测试 |
| CPMS 80+ 节点迁移遗漏 | 中 | 用 `prompt_package_sync.py` 的同步逻辑校验，对比节点数 |
| LangGraph State 驱动 Schema 设计复杂 | 中 | State-first：先定义 TypedState → 反推 DDL。字段按 Agent 粒度拆分，不过度嵌套 |
| 前端组件合并冲突（两套 Naive UI 用法） | 中 | 以 shuxia 前端为基线，PlotPilot 组件按需迁入，不覆盖现有样式 |
| PlotPilot 依赖 aitext.lock 无法还原环境 | 中 | 从 import 语句反推依赖，写入 pyproject.toml；aitext.lock 保留作参考 |
| 端口/数据目录冲突 | 低 | 统一 8765/5173，数据目录 `data/shuxia.db` |

---

## 七、回滚方案

每个阶段都是独立可回滚的 git commit。如果某阶段失败：

1. **阶段 1 失败**：回退到 shuxia 原始结构（subculture 代码还在原位）
2. **阶段 2-A 失败**：保留 subculture 基础设施，回退 writing.sql + Graph 代码
3. **阶段 2-B 失败**：保留 State 定义和 Checkpoint，回退剧情图
4. **阶段 2-C 失败**：保留剧情图，回退章级写作图
5. **阶段 3 失败**：后端完整可用，前端仅亚文化管理（写作视图未开发）
6. **阶段 4 失败**：功能完整但有脏逻辑，后续治理

**绝对回滚点**：每个阶段开始前打 git tag（如 `migration-stage2a-start`），可硬回退。

---

## 八、确认事项（已完成）

以下是已确认的技术决策：

1. **Python 版本**：✅ 统一到 3.13
2. **数据库访问**：✅ aiosqlite 异步，替代 PlotPilot 同步 sqlite3
3. **前端基线**：✅ shuxia 前端为基线，PlotPilot 组件按需迁入
4. **配置体系**：✅ shuxia 简化配置（环境变量 + settings 表）
5. **skill-novel-engine 落地方式**：✅ 纯文档参考，不强制接入 check.py/evaluate.py
6. **PlotPilot 去留**：✅ 废弃，shuxia 全量承接
7. **迁移粒度**：✅ 核心写作链路，排除 PlotPilot 亚文化管理/DAG/自动驾驶/编年史
8. **写作管线引擎**：✅ LangGraph 多 Agent 编排，中文模块命名
9. **亚文化创建流程**：✅ 取消无亚文化包时的 AutoBibleGenerator 自动创建，统一走亚文化导入
10. **上下文召回**：✅ 多层门控（4层），替代纯 top-k=5 语义搜索

---

> **下一步**：用户确认本文档后，进入阶段 1（后端基础设施合并）。
