# 书侠 ShuXia — 架构文档

> 亚文化世界观管理 + AI 写作引擎桌面工具  
> 版本 0.6.0 | PlotPilot 兼容 | fullstack v3.0 SDD 规范体系  
> **关联 PRD**：[specs/shu-xia/prd.md](../specs/shu-xia/prd.md) — 产品需求文档（B 类完整，55 项功能，2026-06-23）  
> **SDD Spec 体系**：26 个特性 spec（`docs/specs/*/`），索引见 [specs/product/spec.md §8](../specs/product/spec.md)  
> 本文档为技术实现视角；产品概念与业务需求以 PRD 为准。

---

## 1. 项目概述

书侠 (ShuXia) 是一个 Tauri 桌面应用，提供两大能力：

- **亚文化世界构建包管理**：导入、浏览、验证、导出 PlotPilot 兼容的 `.zip` 亚文化包
- **AI 写作引擎**：LangGraph 驱动的十步写作管线，含剧情设计、章节写作、六维审查

### 核心功能

| 模块 | 功能 |
|------|------|
| 导入 | ZIP / 文件夹导入，自动分类推断，安全解压 |
| 浏览 | 文档列表、Markdown 全文阅读、语义搜索（BGE-M3 embedding） |
| 验证 | 五维评分 + 9 组术语红线扫描 + 断裂引用检测 |
| 可视化 | ECharts 引用关系图（力导向 / 同心圆 / 树形） |
| 导出 | PlotPilot 兼容 ZIP，roundtrip 一致 |
| 写作 | 剧情设计图 + 章节写作图，支持人工审阅中断/恢复 |

---

## 2. 技术栈

| 层 | 技术 | 版本 |
|----|------|------|
| 桌面壳 | Tauri v2 (Rust) | 2.x |
| 前端 | Vue 3 + TypeScript + Vite | 3.5 / 8.x |
| UI 库 | Naive UI | 2.44 |
| 图表 | ECharts + vue-echarts | 6.x / 8.x |
| 状态管理 | Pinia | 3.x |
| Markdown | marked + highlight.js | 18.x / 11.x |
| 后端 | Python FastAPI | 0.115 |
| 数据库 | SQLite (aiosqlite) | 3.x |
| 向量库 | ChromaDB | 1.5 |
| Embedding | BGE-M3 (OpenAI 兼容) | |
| LLM | OpenAI / Anthropic / Gemini / Ark 多 Provider | |
| 编排 | LangGraph + checkpoint-sqlite | |
| 包管理 | uv (Python) + npm (Node) | |
| E2E 测试 | Playwright | 1.x |
| 单元测试 | pytest + pytest-asyncio + pytest-cov | 9.x |

---

## 3. 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                     Tauri Shell                          │
│  ┌──────────────────────┐  ┌──────────────────────────┐ │
│  │   Vue 3 Frontend     │  │   Python FastAPI         │ │
│  │   (localhost:5173)    │  │   (localhost:8765)       │ │
│  │                      │  │                          │ │
│  │  views/              │  │  interfaces/api/v1/      │ │
│  │  ├── HomeView        │──│  ├── writing.py          │ │
│  │  ├── ImportView      │  │  │   (写作引擎路由)       │ │
│  │  ├── PackageDetail   │  │  │                       │ │
│  │  ├── DocViewer       │  │  subculture/routers/     │ │
│  │  ├── GraphView       │  │  ├── packages.py         │ │
│  │  └── SettingsView    │  │  ├── import_export.py    │ │
│  │                      │  │  ├── documents.py        │ │
│  │  stores/             │  │  └── validation.py       │ │
│  │  api/client.ts       │  │                          │ │
│  └──────────────────────┘  │  engine/graph/           │ │
│                            │  ├── supervisor.py       │ │
│                            │  ├── plot_design_graph   │ │
│                            │  └── chapter_writing     │ │
│                            │                          │ │
│                            │  infrastructure/ai/      │ │
│                            │  ├── llm_client.py       │ │
│                            │  ├── cpms/               │ │
│                            │  └── providers/          │ │
│                            │                          │ │
│                            └────────┬─────────────────┘ │
│                                     │                   │
│                          ┌──────────▼──────────┐        │
│                          │  SQLite + ChromaDB   │        │
│                          │  + File Storage      │        │
│                          └─────────────────────┘        │
└─────────────────────────────────────────────────────────┘
```

**通信模式**：前端通过 HTTP (axios) 调用后端 FastAPI REST API。Tauri 模式下后端作为 sidecar 子进程启动。

---

## 4. 数据模型

### 4.1 亚文化管理 Schema（subculture.sql，7 表）

| 表 | 用途 | 关键字段 |
|----|------|---------|
| `packages` | 包元数据 | id, name, version, slug, author, description, entries_count, storage_path, import_time |
| `documents` | 文档索引 | package_id, file, title, category, description, load_triggers (JSON) |
| `categories` | 分类注册 | package_id, key, label |
| `query_chains` | 查询链 | package_id, question, chain (JSON) |
| `validations` | 验证报告缓存 | package_id, total_score, dimensions (JSON), term_violations (JSON), broken_refs (JSON), validated_at |
| `dimensions` | **v0.6 新增** 维度定义 | package_id, key, label, category, description |
| `settings` | 应用设置 | key, value |

### 4.2 写作引擎 Schema（writing.sql，15 表）

| 表 | 用途 |
|----|------|
| `novels` | 小说元数据（title, subculture_package_id, genre_pack_id） |
| `chapters` | 章节记录（number, draft, final_draft, review_score, status） |
| `beat_sheets` | 节拍规划（per-chapter beat allocation） |
| `storylines` | 故事线（arc_type, milestones JSON） |
| `foreshadows` | 伏笔注册（planted_chapter, trigger_chapter, resolved_chapter） |
| `bibles` | 设定库（角色档案/世界观规则） |
| `prompt_nodes` | CPMS 提示词节点（category, system_prompt, user_template, version） |
| `llm_configs` | LLM 配置（provider, model, temperature, max_tokens） |
| `novel_snapshots` | 小说快照（checkpoint 持久化） |
| `outlines` | **v0.6** 总纲持久化（content, volumes_data JSON） |
| `volume_skeletons` | **v0.6** 分卷骨架（theme, parts_data, chapter_sequence, hook_end） |
| `chapter_cast` | **v0.6** 章节-角色映射（character_name, role_in_chapter） |
| `character_arcs` | **v0.6** 角色弧光（arc_type, start_state, end_state, key_events JSON） |
| `character_trails` | **v0.6** 角色动线（chapter_number, location, action, emotional_state） |
| `chat_logs` | **v0.6** ChatLog 持久化（session_id, role, content） |

### 4.3 SubcultureManifest 格式（manifest.yaml）

```yaml
meta:
  name: 包名称
  version: 语义化版本
  author: 作者
  description: 描述
  compatible_genres: [修仙, 异世界]
  created_at: "2025-01-01"

docs:
  categories:
    - key: physics
      label: 核心物理法则
  entries:
    - file: docs/physics.md
      title: 灵气衰减定律
      category: physics
      description: 描述灵气的不可逆散逸
      load_triggers: [灵气, 灵压]
  query_chains:
    - question: 灵石的本质是什么
      chain: [docs/physics.md, docs/culture.md]
```

### 4.4 文件存储结构

```
DATA_DIR/
├── shuxia.db              # SQLite 数据库
├── chroma/                # ChromaDB 向量存储
├── logs/                  # 日志（sidecar.log 按天滚动）
└── packages/              # 导入的亚文化包
    └── {slug}/
        ├── manifest.yaml
        └── docs/
            ├── physics.md
            └── ...
```

---

## 5. API 设计

### 5.1 亚文化管理端点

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

### 5.2 写作引擎端点

| 方法 | 路径 | 功能 |
|------|------|------|
| `POST` | `/api/writing/novels` | 创建小说（关联亚文化包） |
| `GET` | `/api/writing/novels` | 列出所有小说 |
| `GET` | `/api/writing/novels/{id}` | 获取小说详情 |
| `POST` | `/api/writing/novels/{id}/design` | 触发剧情设计图 |
| `GET` | `/api/writing/novels/{id}/design/status` | 查询设计进度 |
| `POST` | `/api/writing/novels/{id}/design/resume` | 恢复人工审阅中断 |
| `POST` | `/api/writing/novels/{id}/chapters/write` | 触发章节写作 |
| `GET` | `/api/writing/novels/{id}/chapters/{num}` | 获取章节详情 |
| `GET` | `/api/writing/novels/{id}/chapters` | 列出所有章节 |
| `GET` | `/api/writing/novels/{id}/status` | 查询管线状态 |

### 5.3 剧情编排端点（v0.6 新增）

| 方法 | 路径 | 功能 |
|------|------|------|
| `POST` | `/api/writing/{novel_id}/outline/generate` | AI 生成总纲（SSE 流式） |
| `GET` | `/api/writing/{novel_id}/outline` | 获取总纲 |
| `PUT` | `/api/writing/{novel_id}/outline` | 保存总纲编辑 |
| `POST` | `/api/writing/{novel_id}/volume/{n}/generate` | AI 生成分卷骨架 |
| `GET` | `/api/writing/{novel_id}/volume/{n}` | 获取分卷骨架 |
| `PUT` | `/api/writing/{novel_id}/volume/{n}` | 保存分卷骨架 |
| `POST` | `/api/writing/{novel_id}/volume/{n}/cast-assign` | 章节-角色映射 |
| `POST` | `/api/writing/{novel_id}/volume/{n}/foreshadows/generate` | 分卷伏笔生成 |

### 5.4 角色管理端点（v0.6 新增）

| 方法 | 路径 | 功能 |
|------|------|------|
| `GET` | `/api/writing/{novel_id}/arcs` | 列角色弧光 |
| `POST` | `/api/writing/{novel_id}/arcs` | 创建弧光 |
| `PUT` | `/api/writing/{novel_id}/arcs/{id}` | 更新弧光 |
| `DELETE` | `/api/writing/{novel_id}/arcs/{id}` | 删除弧光 |
| `POST` | `/api/writing/{novel_id}/arcs/suggest` | AI 弧光建议 |
| `GET` | `/api/writing/{novel_id}/trails` | 列角色动线 |
| `POST` | `/api/writing/{novel_id}/trails` | 创建动线 |
| `PUT` | `/api/writing/{novel_id}/trails/{id}` | 更新动线 |
| `DELETE` | `/api/writing/{novel_id}/trails/{id}` | 删除动线 |

### 5.5 章节细化端点（v0.6 新增）

| 方法 | 路径 | 功能 |
|------|------|------|
| `GET` | `/api/writing/{novel_id}/chapter/{n}/plan` | 获取 8 维模板 |
| `PUT` | `/api/writing/{novel_id}/chapter/{n}/plan` | 保存 8 维模板 |

### 5.6 全局能力端点（v0.6 新增）

| 方法 | 路径 | 功能 |
|------|------|------|
| `GET` | `/api/writing/{novel_id}/search?q=keyword` | 全局搜索（文档+章节+规划+角色） |
| `POST` | `/api/writing/{novel_id}/consistency-check` | 跨阶段数据一致性检查 |

### 5.7 统一错误响应

所有 API 错误走统一格式：

```json
{
  "success": false,
  "message": "人类可读错误",
  "code": "IMPORT_ERROR",
  "details": { "file": "manifest.yaml", "reason": "YAML syntax error at line 5" }
}
```

禁止路由层手写 JSON 错误体。通过 `middleware/error_handler.py` 全局异常中间件收口。

**诊断反馈系统**：前端自动捕获 API/Vue/Promise 三类错误，生成结构化诊断包供用户一键复制。详见 [specs/diagnostic-feedback/spec.md](specs/diagnostic-feedback/spec.md)。

### 5.8 ZIP 导入安全加固

- ZIP > 100MB → 拒绝（400 IMPORT_ERROR）
- 解压后总大小 > 500MB → 拒绝
- 文件数 > 5000 → 拒绝
- 路径穿越（`../`、绝对路径）→ 拒绝
- 软链接/硬链接 → 跳过 + 日志 warning
- 加密 ZIP → 拒绝（不支持）
- 实现：`subculture/services/import_service.py` 中 `safe_extract()`

---

## 6. 验证系统

### 6.1 五维评分

| 维度 | Key | 满分 | 评分逻辑 |
|------|-----|------|---------|
| 核心规则 | core_rules | 20 | physics 类文档数量和质量 |
| 地理 | geography | 20 | geography 类文档覆盖度 |
| 社会 | society | 20 | society 类文档覆盖度 |
| 文化 | culture | 20 | culture 类文档覆盖度 |
| 日常 | daily_life | 20 | daily_life 类文档覆盖度 |
| **总分** | | **100** | |

- 每维基于文档数量、分类覆盖、术语合规度计算
- 术语违规最多每维扣 5 分
- 实现：`subculture/services/validation_service.py`

### 6.2 术语红线扫描

9 组废弃别名自动检测，防止现代科技词汇污染修真世界观：

| 废弃词 | 替换词 | 适用角色 |
|--------|--------|---------|
| 杀毒软件/极致的职业化 | 偏执的完美主义者/猎人 | 林岳 |
| 调取监控/逐帧筛查 | 神识追踪/灵场追踪 | 严峰 |
| 关键词扫描/算法判断/系统自动标记 | 个人审阅+直觉 | 林岳 |
| 恐惧驱动（唯一动机） | 愤怒羞耻+恐惧 | 严峰 |
| 污染面评估/非人格化清除 | 狩猎逻辑/猎人兴趣 | 林岳 |
| SOP/例行扫描/自动巡检 | 宗门规矩/执事审查 | 清洗司 |
| 标记库/数据库 | 名册/档案 | 清洗司 |
| 系统判定/算法判定 | 执事判断 | 清洗司 |
| 流程/系统（作为组织术语） | 执事/宗门规矩 | 通用 |

- 引号内（`"..."` / `「...」` / `''...''`）不计违规
- 代码块内（`` ``` `` / 4 空格缩进 / 行内 `` ` ``）不计违规
- 实现：`subculture/services/validation_service.py` 中 `TERM_REDLINES`

### 6.3 引用图与断裂检测

- 解析 Markdown 链接 `[text](file.md)` 构建文档依赖图
- 检测：正常引用 / 断裂引用（红色虚线） / 自引用（紫色环） / 循环引用（橙色高亮）
- 后端用 DFS + visited set 检测循环
- API：`GET /api/packages/{id}/graph` 返回 `{nodes, edges, stats}`
- 实现：`subculture/services/graph_service.py`

---

## 7. 写作引擎

### 7.1 LangGraph 架构

两个独立的 LangGraph 图，由 Supervisor 统一调度：

```
Supervisor (engine/graph/supervisor.py)
  ├── PlotDesignGraph (engine/graph/plot_design_graph.py)
  │   ├── 大纲规划师 → 故事线设计师 → 伏笔设计师
  │   ├── [并行] 角色关系分析师 + 世界观校验师
  │   ├── 节拍分配器
  │   └── 人工审阅 (interrupt_before)
  │
  └── ChapterWritingGraph (engine/graph/chapter_writing_graph.py)
      ├── DOC SYNC GATE（门禁）
      ├── 上下文构建器（T0-T3 洋葱模型）
      ├── Beat 规划 → 伏笔填充 → 文风适配
      ├── 正文生成
      ├── 六维审查（宪法/术语/角色/剧情/文风/结构）
      └── 修正循环（max 5 轮）
```

### 7.2 State 定义

- **PlotDesignState** (13 字段)：outline, storylines, foreshadows, cast_relations, world_check_result, beat_allocation, human_review_paused/confirmed
- **WriterState** (16 字段)：doc_gate_result, context_layers (T0-T3), beat_plan, foreshadows_to_push, voice_profile, draft, review_result, revision_count, final_draft

定义文件：`engine/graph/states.py`

### 7.3 CPMS 提示词系统

中央提示词管理系统，管理 80+ 提示词节点：

| 类别 | 节点数 | 用途 |
|------|--------|------|
| system | 5 | 系统级约束（宪法公约/文风公约） |
| design | 15 | 剧情设计（大纲/故事线/伏笔/角色关系） |
| voice | 10 | 文风适配（11 题材 × N 风格） |
| prose | 8 | 正文生成（场景/对话/描写） |
| beat | 12 | 节拍规划（节拍类型 × 叙事策略） |
| review | 30+ | 审查（宪法/术语/角色/剧情/文风/结构） |

- 支持 `{var}` 变量插值
- 版本追踪（每个节点有 version 字段）
- 实现：`infrastructure/ai/cpms/manager.py`

### 7.4 LLM 多 Provider

统一抽象层，支持热切换：

| Provider | 模型示例 |
|----------|---------|
| OpenAI | gpt-4o, gpt-5.2 |
| Anthropic | claude-sonnet-4-20250514 |
| Google Gemini | gemini-2.5-flash |
| Ark (火山引擎) | deepseek-v3 |

- 统一接口：`infrastructure/ai/providers/base.py` — `BaseProvider`
- Provider 工厂：`infrastructure/ai/providers/provider_factory.py`
- LLM Client：`infrastructure/ai/llm_client.py`（含 Mock 降级）

### 7.5 上下文构建器（洋葱模型）

```
T0 (硬约束)    → taboos / 角色锚点 / 宪法公理     ← 每章必加载
T1 (触发匹配)  → load_triggers 匹配的文档         ← 场景关键词触发
T2 (分类门控)  → 语义搜索当前分类相关文档          ← BGE-M3 + ChromaDB
T3 (动态填充)  → 前文摘要 / 未回收伏笔 / 弧光进度  ← 按章号动态计算
```

### 7.6 题材系统

通过 `config/genre_packs/` 配置题材包（玄幻/都市/言情 等），含：
- 题材专属公约（taboos + style_convention）
- 反模式指南（anti_guidelines.yaml）
- 生成配置文件（generation_profiles.yaml）

---

## 8. Tauri 集成与 Sidecar

### Sidecar 模式
- Python FastAPI 作为 Tauri sidecar 子进程启动
- 前端通过 HTTP `localhost:8765` 与后端通信
- 端口冲突时自动尝试 8766、8767（最多 3 个）

### 生命周期
- 启动：Tauri 启动 → sidecar 启动 → 健康检查轮询 → 前端就绪
- 崩溃恢复：sidecar 退出 → 自动重启（≤ 3 次/小时）→ 超限弹窗
- 优雅退出：Tauri 窗口关闭 → SIGTERM → 等 5 秒 → SIGKILL
- 实现：`src-tauri/src/main.rs`

### 窗口配置
- 默认尺寸：1200×800 / 最小：900×600
- 标题：书侠 ShuXia
- 自定义标题栏（无框架装饰）

---

## 9. 前端架构

### 9.1 ADR-100：IDE 四区域布局（v0.6）

```
┌──────────────────────────────────────────────────────────────────┐
│  TopBar: 项目选择器 + 面包屑 + 全局操作 (Ctrl+K/Ctrl+Shift+F)     │
├────────────┬─────────────────────────┬───────────────────────────┤
│ 左侧边栏    │   主内容区                │  右侧面板（可选）          │
│ (240px)    │   (flex-1)              │   (360px)                │
│            │                         │                          │
│ 📁 目录树   │   Tab 标签页              │   AI Chat /              │
│  - 总纲     │   ┌─────────────────┐   │   审查面板 /              │
│  - 分卷     │   │ 编辑器/阅读器     │   │   上下文查看器            │
│  - 角色     │   │                 │   │                          │
│  - 伏笔     │   │                 │   │                          │
│  - 章节     │   └─────────────────┘   │                          │
│  - 世界观   │                         │                          │
│  - 动线     │                         │                          │
├────────────┴─────────────────────────┴───────────────────────────┤
│  BottomBar: 输出 / 管线状态 / 日志                                 │
└──────────────────────────────────────────────────────────────────┘
```

### 9.2 ADR-101：目录树式导航（v0.6）

替代扁平路由映射，每个 Novel 在左侧边栏呈现一棵目录树：

```
📖 万古余烬
  ├── 📋 总纲
  │   ├── 世界观概览 (维度映射)
  │   ├── 宪法公理 (taboos)
  │   └── 角色池
  ├── 📕 卷一：凡人世界
  │   ├── 骨架 (章节序列)
  │   ├── 角色 (分卷角色列表 + 弧光)
  │   ├── 伏笔 (布设/触发/回收)
  │   └── 章节
  │       ├── 第1章 世界的不协调感
  │       ├── 第2章 知识库宇宙
  │       └── ...
  ├── 📕 卷二：觉醒
  │   └── ...
  └── 📕 卷三：玄黄
      └── ...
```

### 9.3 ADR-102：剧情编排分步迭代（v0.6）

替代一刀切管线，剧情编排拆为 6 步：
```
Step 1: 总纲设计 → Step 2: 分卷骨架 → Step 3: 角色分配
→ Step 4: 伏笔播种 → Step 5: 章节细化 → Step 6: 角色动线
```

### 9.4 视图清单

| 视图 | 文件 | 功能 | 状态 |
|------|------|------|------|
| HomeView | `src/views/HomeView.vue` | Novel 列表 + 统计总览 | ✅ |
| ImportView | `src/views/ImportView.vue` | ZIP/文件夹导入 | ✅ |
| PackageDetailView | `src/views/PackageDetailView.vue` | 包详情 + 维度管理 + 验证报告 | ⚠️ v0.6 加维度Tab |
| DocViewerView | `src/views/DocViewerView.vue` | Markdown 阅读器 + 编辑模式 | ⚠️ v0.6 加编辑模式 |
| GraphView | `src/views/GraphView.vue` | 引用关系图 | ✅ |
| SettingsView | `src/views/SettingsView.vue` | 设置 + 日志 | ✅ |
| NovelManage | `src/views/writing/NovelManage.vue` | 小说管理 + 创建弹窗 | ⚠️ v0.6 加映射预览 |
| WritingWorkspaceView | `src/views/writing/WritingWorkspaceView.vue` | IDE 工作台壳（ADR-100） | ⚠️ v0.6 |
| DesignOverview | `src/views/writing/DesignOverview.vue` | 总纲 + 维度映射视图 | ⚠️ v0.6 |
| PlotDesign | `src/views/writing/PlotDesign.vue` | 剧情设计分步生成 | ⚠️ v0.6 |
| VolumeDesignView | `src/views/writing/VolumeDesignView.vue` | 分卷骨架编辑 | ⚠️ v0.6 |
| CastAssignView | `src/views/writing/CastAssignView.vue` | 分卷角色分配矩阵 | ⚠️ v0.6 |
| CastView | `src/views/writing/CastView.vue` | 角色关系图 + 弧光编辑 | ⚠️ v0.6 完善弧光 |
| ForeshadowView | `src/views/writing/ForeshadowView.vue` | 伏笔追踪全览 | ⚠️ v0.6 加操作UI |
| CharacterTrailView | `src/views/writing/CharacterTrailView.vue` | 角色动线可视化 | ❌ v0.6 待开发 |
| ChapterPlanView | `src/views/writing/ChapterPlanView.vue` | 章节 8 维模板编辑 | ⚠️ v0.6 |
| ChapterWrite | `src/views/writing/ChapterWrite.vue` | 章节写作 | ✅ |
| ChapterRead | `src/views/writing/ChapterRead.vue` | 章节阅读 | ✅ |
| GlobalAuditView | `src/views/writing/GlobalAuditView.vue` | 全局审计面板 | ✅ |

### 9.5 状态管理

| Store | 文件 | 用途 |
|-------|------|------|
| packages | `src/stores/packages.ts` | 包列表和当前包 |
| writing | `src/stores/writing.ts` | **v0.6** 目录树状态 + 当前 novel/volume/chapter 上下文 |
| ui | `src/stores/ui.ts` | 全局 UI 状态 |

### HTTP 客户端

- 统一入口：`src/api/client.ts`（axios 封装）
- 错误解析：`src/api/error.ts`
- 全局反馈：`src/support/feedback.ts` + `feedbackNotifier.ts`
- **禁止前端绕过 `api/client.ts` 直接 `fetch`/`axios`**

---

## 10. 测试策略

| 层级 | 工具 | 覆盖范围 |
|------|------|---------|
| 单元测试 | pytest | models、services、database、engine |
| API 测试 | pytest + httpx | 所有路由端点 |
| E2E 测试 | Playwright | 前端页面加载 + API 连通性 |
| 覆盖率 | pytest-cov | 目标 ≥ 95% |

---

## 11. 项目结构

```
shuxia/
├── AGENTS.MD                        # Codex 最高优先级指令
├── README.md
├── specs/                           # 功能规格（fullstack v3.0 标准）
│   ├── product/
│   │   ├── spec.md                  # 产品规格（主入口）
│   │   └── PRD.md                   # 完整产品需求文档
│   ├── dimension-management/spec.md
│   ├── writing-pipeline/spec.md
│   ├── concept-registry/spec.md
│   ├── tool-ecosystem/spec.md
│   ├── graph-rendering/spec.md
│   ├── import-export-roundtrip/spec.md
│   ├── sidecar-lifecycle/spec.md
│   ├── term-redline-accuracy/spec.md
│   └── validation-algorithm/spec.md
├── docs/
│   ├── ARCHITECTURE.md               # 本文件（唯一架构真相源）
│   ├── DECISIONS.md                  # ADR 记录
│   ├── plan-v0.6-full-workflow.md   # v0.6 当前迭代计划
│   ├── modules/                      # 模块文档
│   │   ├── subculture.md            # 亚文化管理模块
│   │   └── engine.md                # 写作引擎模块
│   ├── CODEMAPS/                     # 架构地图
│   ├── archive/                      # 归档文档
│   │   ├── MIGRATION_ARCHITECTURE.md
│   │   ├── plans/                   # 过期计划
│   │   └── report/
│   └── refs/                         # 参考研究
│       ├── research/                # R1-R10 研究文档
│       └── skill-novel-engine/      # 创作引擎方法论参考
├── prompts/
│   └── README.md                    # Codex 启动 prompt 模板
├── backend/
│   ├── main.py                      # FastAPI 入口
│   ├── database.py                  # SQLite 初始化（按模块加载 schema）
│   ├── pyproject.toml
│   │
│   ├── subculture/                  # 亚文化管理（DDD 子域）
│   │   ├── models/                  # Pydantic 模型 + schemas
│   │   ├── routers/                 # API 路由（packages/import_export/documents/validation）
│   │   └── services/               # 业务服务（import/export/package/document/validation/graph/embedding/chroma）
│   │
│   ├── engine/                      # 写作引擎内核
│   │   ├── graph/                   # LangGraph 管线
│   │   │   ├── states.py            # WriterState + PlotDesignState
│   │   │   ├── supervisor.py        # 多图调度器
│   │   │   ├── checkpoint.py        # AsyncSqliteSaver 适配
│   │   │   ├── subculture_importer.py  # 亚文化世界导入器
│   │   │   ├── plot_design_graph.py    # 剧情设计图编译
│   │   │   ├── plot_design_nodes.py    # 7 个 Agent Node
│   │   │   ├── chapter_writing_graph.py  # 章节写作图编译
│   │   │   └── chapter_writing_nodes.py  # 10 个 Agent Node
│   │   └── context/                 # 上下文构建引擎（T0-T3 洋葱模型）
│   │
│   ├── infrastructure/              # 基础设施层
│   │   ├── ai/
│   │   │   ├── llm_client.py        # LLM Client（含 Mock 降级）
│   │   │   ├── cpms/manager.py      # CPMS 提示词管理系统
│   │   │   └── providers/           # LLM Provider 多实现
│   │   │       ├── base.py          # 抽象基类
│   │   │       ├── openai_provider.py
│   │   │       └── provider_factory.py
│   │   └── persistence/
│   │       └── schema/
│   │           ├── subculture.sql   # 亚文化管理 6 表
│   │           └── writing.sql      # 写作引擎 9 表
│   │
│   ├── interfaces/                  # 接口层
│   │   └── api/v1/
│   │       └── writing.py           # 写作引擎 API 路由
│   │
│   ├── config/                      # 配置
│   │   ├── genre_packs/             # 题材配置（玄幻/都市/言情）
│   │   └── generation_profiles.yaml # 生成配置
│   │
│   ├── exceptions/                  # 领域异常
│   │   ├── __init__.py
│   │   └── domain.py
│   │
│   ├── middleware/                  # FastAPI 中间件
│   │   └── error_handler.py         # 全局异常处理
│   │
│   ├── responses/                   # 统一响应模型
│   │   ├── __init__.py
│   │   └── api.py
│   │
│   ├── domain/                      # 领域层（预留扩展）
│   └── application/                 # 应用服务层（预留扩展）
│
├── frontend/                        # Vue 3 + Tauri 前端
│   ├── src/
│   │   ├── App.vue
│   │   ├── main.ts
│   │   ├── api/                     # HTTP 客户端
│   │   │   ├── client.ts
│   │   │   └── error.ts
│   │   ├── support/                 # 全局支撑
│   │   │   ├── feedback.ts
│   │   │   └── feedbackNotifier.ts
│   │   ├── stores/                  # Pinia 状态管理
│   │   │   ├── packages.ts
│   │   │   └── ui.ts
│   │   └── views/                   # 6 个页面视图
│   │       ├── HomeView.vue
│   │       ├── ImportView.vue
│   │       ├── PackageDetailView.vue
│   │       ├── DocViewerView.vue
│   │       ├── GraphView.vue
│   │       └── SettingsView.vue
│   └── src-tauri/                   # Tauri 配置
│       ├── Cargo.toml
│       ├── tauri.conf.json
│       └── src/
│           ├── main.rs
│           └── lib.rs
│
├── bin/                             # 构建产物
├── data/                            # 运行时数据
├── debug/                           # 调试工具
└── scripts/debug/                   # 调试脚本
```

---

## 12. 设计决策

1. **SQLite + 文件系统**：离线优先，无外部依赖。数据库存索引和元数据，Markdown 文档存文件系统便于直接编辑。

2. **manifest.yaml 驱动**：导入的 ZIP 含 `manifest.yaml` + `docs/`。manifest 定义文档分类、触发词和查询链。

3. **五维验证**：core_rules / geography / society / culture / daily_life，每维 0-20，总分 100。

4. **术语红线**：9 组废弃别名自动检测，防止现代科技词汇污染修真世界观。

5. **引用图**：解析 Markdown 链接构建文档依赖图，检测断裂/自/循环引用。

6. **PlotPilot 兼容**：导出格式 = README.md + manifest.yaml + docs/，ZIP 结构稳定。

7. **统一异常处理**：后端全局异常中间件 + 前端 axios 拦截器，禁止静默吞异常。

8. **DDD 分层**：subculture（亚文化子域）/ engine（写作内核）/ infrastructure（基础设施）/ interfaces（接口层）。

9. **State-First 设计**：先定义 LangGraph State，再根据字段反推 SQL DDL，确保数据流一致。

10. **题材包可配置**：genre_packs YAML 驱动，不对题材逻辑硬编码。

11. **ADR-100 IDE 四区域布局**（v0.6）：TopBar + 左侧目录树 + 主内容区 + 右侧面板 + BottomBar，替代当前扁平布局。

12. **ADR-101 目录树导航**（v0.6）：每个 Novel 一棵目录树（总纲→分卷→角色→伏笔→章节→世界观→动线），路由与树节点一一对应。

13. **ADR-102 分步迭代编排**（v0.6）：剧情编排从一键生成改为 6 步可回溯迭代，每步有人工审阅节点。

14. **ADR-103 维度化亚文化管理**（v0.6）：亚文化包新增维度层（physics/faction/geography/culture/items/rules/economy/characters/storyline/background），world_info 按维度分组。

---

## 13. 与 PRD 的架构映射

> 本章对照 [specs/shu-xia/prd.md §5（技术架构·产品视角）](../specs/shu-xia/prd.md) 做技术选型一一对应。PRD 用产品语言描述"需要什么架构能力"，本文档给出"用什么技术实现"。

| PRD §5 分层 | 产品语言 | 本架构对应 | 技术选型 |
|-------------|----------|-----------|---------|
| 桌面壳层 | 自定义标题栏 · 窗口管理 · 三平台适配 | §8 Tauri 集成与 Sidecar | Tauri v2 (Rust) |
| 前端界面层 | IDE 四区域布局 · 目录树 · 编辑器 · 可视化图表 | §9 前端架构 | Vue 3 + TypeScript + Naive UI + ECharts + Pinia |
| API 网关层 | 路由分组 · 请求拦截 · 错误统一处理 · 流式传输 | §5 API 设计 + middleware | FastAPI + axios 拦截器 |
| 业务服务层 | 写作引擎 · 世界观管理 · 审查审计 · 角色伏笔 | §4 数据模型 + §7 写作引擎 + §6 验证系统 | DDD 四层（subculture/engine/infrastructure/interfaces） |
| AI 编排层 | 多提供商路由 · 提示词模板引擎 · 上下文构建器 | §7.3 CPMS + §7.4 LLM Providers + §7.5 上下文构建器 | LangGraph + CPMS + ProviderFactory |
| 数据存储层 | 结构化数据 · 文档存储 · 语义向量索引 · 文件管理 | §4 数据模型 + §4.4 文件存储结构 | SQLite + ChromaDB + 文件系统 |

### 关键架构决策的技术实现

| PRD §5.2 决策点 | PRD 产品理由 | 技术实现 |
|----------------|-------------|---------|
| 离线优先架构 | 数据主权和离线可用性是核心价值主张 | SQLite 单文件 + ChromaDB 嵌入式 + 文件系统，无外部依赖 |
| AI 服务接入层 | 用户需灵活选择 AI 服务且需故障降级 | ProviderFactory 抽象层（OpenAI/Anthropic/Gemini/Ark）+ Mock 降级 |
| 提示词管理 | 提示词是产品核心资产需统一管理与版本控制 | CPMS 中央提示词管理系统，80+ 节点，变量插值 + version 追踪 |
| 上下文构建 | 平衡 AI 上下文窗口限制与世界观覆盖度 | T0-T3 洋葱模型（硬约束→触发→分类门控→动态填充）+ BGE-M3 embedding |
| 亚文化包格式 | 可交换性、可验证性、版本可追踪 | manifest.yaml + Markdown 文档 + PlotPilot 兼容 ZIP roundtrip |
| 桌面壳方案 | 兼顾原生体验与跨平台效率 | Tauri v2 sidecar 协议 + 自定义标题栏 + Win/Mac/Linux |

### 22 张数据表与 PRD 领域的对照

| PRD §3.6.1 领域 | 表数量 | 本架构对应 Schema |
|-----------------|--------|------------------|
| 世界观管理 (8) | packages, documents, categories, query_chains, validations, dimensions, settings + concepts(规划中) | `infrastructure/persistence/schema/subculture.sql` |
| 小说创作 (7) | novels, chapters, beat_sheets, storylines, bibles, outlines, volume_skeletons | `infrastructure/persistence/schema/writing.sql` |
| 角色与伏笔 (4) | foreshadows, chapter_cast, character_arcs, character_trails | `infrastructure/persistence/schema/writing.sql` |
| 系统支撑 (3) | prompt_nodes, llm_configs, novel_snapshots, chat_logs | `infrastructure/persistence/schema/writing.sql` |

---

## 14. 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | 0.6.0 | 新增 §13 与 PRD 的架构映射（对照 `specs/shu-xia/prd.md §5` 做 6 层+6 决策+22 表的技术选型一一对应） |
| 2026-06-23 | 0.6.0 | v0.6 升级：新增 4 个 ADR（IDE布局/目录树/分步编排/维度化）、新增 6 个数据表（dimensions/outlines/volume_skeletons/chapter_cast/character_arcs/character_trails/chat_logs）、新增 20+ API 端点、新增 8 个前端视图、SDD 产品文档体系齐备 |
| 2026-06-20 | 0.2.0 | 重写架构文档：同步 DDD 迁移结构、新增写作引擎/LangGraph/CPMS/LLM Providers 章节、对齐所有交叉引用 |
| 2026-06-19 | 0.2.0 | DDD 迁移完成：subculture 子域拆分、写作引擎集成（PlotDesignGraph + ChapterWritingGraph） |
| 2026-06-19 | 0.2.0 | 新增统一异常处理与前端反馈机制 |
