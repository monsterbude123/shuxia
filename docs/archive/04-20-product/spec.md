# Spec: 书侠 ShuXia 产品规格

> **版本**: 1.1.0
> **状态**: approved
> **作者**: 产品团队
> **创建**: 2026-06-23
> **最后更新**: 2026-06-23

---

## 1. 背景与目标

### 1.1 背景

书侠 ShuXia 是一款**离线优先的 Tauri 桌面应用**，定位为"亚文化世界观管理 + AI 写作引擎"。项目吸收 PlotPilot 全部功能并基于 skill-novel-engine v2.0 螺旋门禁模型重新设计。当前处于 v0.6 阶段，全流程正在贯通。

### 1.2 目标

- **v0.6**: 全流程贯通 — 亚文化→映射→总纲→分卷→角色→弧光→章节→动线→写作
- **v1.0**: 生产可用 — E2E 全流程 + 测试覆盖 > 80% + 零 Vue 编译错误

### 1.3 非目标 (Non-Goals)

- 不做全自动一口气生成（AI 辅助，作者决策）
- 不做 DAG 编排引擎（PlotPilot 遗留的 36 节点）
- 不做移动端（定位桌面应用）
- 不做导出为 EPUB/PDF（v0.7+）

---

## 2. 范围定义

### 2.1 In Scope

- 亚文化世界观管理：导入/导出/验证/引用图/维度CRUD/文档编辑
- AI 写作引擎：小说创建/剧情编排管线/LangGraph写作管线/角色管理
- 引擎工具生态：一致性扫描/涟漪传播/可能性枚举/六维评估/武戏文戏/主题检查
- 概念注册表：概念CRUD + 术语红线三层数据源
- 基础支撑：多LLM Provider/CPMS/SQLite/ChromaDB/LangGraph Checkpoint

### 2.2 Out of Scope

| 功能 | 原因 |
|------|------|
| DAG 编排引擎（36节点） | PlotPilot 遗留，与 LangGraph 管线并行路径，非必需 |
| 自动驾驶守护（daemon） | 全托管自动写作模式，与"作者决策"设计哲学冲突 |
| 编年史（codex）/ 演化系统 | 辅助增强功能，非写作核心链路 |
| 读者模拟（reader） | 实验性功能，尚未成熟 |
| 分支/平行故事线 | 留待 v0.8+ |
| 角色动线地图（地理维度） | v0.6 只做时间轴 |
| 导出为 EPUB/PDF | v0.7+ |
| 移动端 | 当前定位桌面应用 |

---

## 3. 用户故事

### 3.1 角色: 网文作者

- 作为网文作者，我希望导入社区分享的修仙世界观包，以便在新作中直接使用成熟的世界设定
- 作为网文作者，我希望在创建小说时看到亚文化包的映射预览，以便确认设定是否正确
- 作为网文作者，我希望先生成总纲审阅后再生成分卷骨架，以便逐步控制创作方向
- 作为网文作者，我希望在章节写作时系统自动加载相关上下文，以便不需要手动翻阅世界观文档
- 作为网文作者，当章节写完时，我希望运行一致性检查，以便在发布前发现并修复矛盾

### 3.2 角色: 世界观构建者

- 作为世界观构建者，我希望为亚文化包添加自定义维度，以便更精细地组织世界观知识
- 作为世界观构建者，我想导出设计好的亚文化包，以便分享给社区或其他作者使用
- 作为世界观构建者，我想修改某个设定后看到涟漪传播的范围，以便评估修改的影响面

### 3.3 角色: 剧情策划

- 作为剧情策划，我想在分卷骨架中为每卷定义独立主题和章节序列，以便保持卷间独立性和叙事连贯
- 作为剧情策划，我想看到角色的弧光轨迹，以便验证角色成长是否符合设定
- 作为剧情策划，我想看到章节结尾的可能性枚举，以便在卡文时有灵感参考

---

## 4. 业务规则

| 编号 | 规则 | 优先级 | 来源 |
|------|------|--------|------|
| BR-001 | manifest.yaml 是导入导出的契约，格式不可变 | P0 | 产品 |
| BR-002 | 五维验证维度名 core_rules/geography/society/culture/daily_life 禁止改 | P0 | 产品 |
| BR-003 | 9 组术语红线规则改动需先立项讨论 | P0 | 产品 |
| BR-004 | SQLite 单文件，不允许多 DB 文件 | P0 | 技术 |
| BR-005 | DDD 四层：subculture/engine/infrastructure/interfaces，不允许跨层依赖 | P0 | 技术 |
| BR-006 | 所有 HTTP 调用必须走 api/client.ts，禁止绕过 | P0 | 技术 |
| BR-007 | P0→P4 螺旋门禁模型，每阶段门禁 PASS 才进入下一阶段 | P1 | 产品 |
| BR-008 | 亚文化包导出→导入→再导出 roundtrip 一致 | P1 | 产品 |
| BR-009 | 5 轮自动修正超限 → 人工接管，不再自动重试 | P1 | 技术 |
| BR-010 | 概念注册表的 author_seed 类型概念不可被 AI 修改 | P1 | 产品 |

---

## 5. 数据模型

### 5.1 核心实体关系

```
packages 1 ── N documents
packages 1 ── N dimensions
packages 1 ── N validations
packages 1 ── N concepts

novels 1 ── 1 outlines
novels 1 ── N volume_skeletons
novels 1 ── N chapters
novels 1 ── N character_arcs
novels 1 ── N character_trails
novels 1 ── N foreshadows
novels 1 ── N chat_logs

volume_skeletons 1 ── N chapter_cast
```

### 5.2 详细数据模型

详见各子 spec：
- `specs/dimension-management/spec.md` — dimensions 表
- `specs/writing-pipeline/spec.md` — outlines/volume_skeletons/chapter_cast/character_arcs 表
- `specs/concept-registry/spec.md` — 概念注册表 YAML Schema
- `docs/ARCHITECTURE.md` §4 — 完整 SQL DDL

---

## 6. 产品身份

| 属性 | 值 |
|------|-----|
| **名称** | 书侠 ShuXia |
| **类型** | Tauri 桌面应用 (Vue3 + Python FastAPI sidecar) |
| **定位** | 亚文化世界观管理 + AI 写作引擎 |
| **对标** | PlotPilot（已废弃，shuxia 全量承接） |
| **版本** | 0.6.0 |
| **兼容性** | PlotPilot 兼容 .zip 亚文化包 |

---

## 7. 架构约束（不改的决策）

1. **manifest.yaml 是契约** — 导入导出格式不可变
2. **五维验证** — 维度名禁止改
3. **9 组术语红线** — 规则改动需先立项
4. **SQLite 单文件** — 不允许多 DB 文件
5. **DDD 分层** — 四层不允许跨层依赖
6. **State-First** — 先定义 LangGraph State，再反推 SQL DDL
7. **前端统一客户端** — 所有 HTTP 走 api/client.ts，禁止绕过

---

## 8. 文档索引（SDD 规范体系）

### 8.1 产品级文档

| 文档 | 路径 | 用途 |
|------|------|------|
| 产品 Spec | `specs/shu-xia/spec.md` | 产品身份/用户/范围/业务规则 — approved |
| 完整 PRD | `specs/shu-xia/prd.md` | 9 章完品需求文档（产品语言，零技术栈名） |
| 任务全景 | `specs/shu-xia/tasks.md` | 55 项功能 5 版本迭代任务 |
| 验收清单 | `specs/shu-xia/checklist.md` | 55 项功能逐条验收 + 门禁检查 |

### 8.2 特性 Spec（26 个）

| # | Spec | 路径 | 领域 | 状态 |
|---|------|------|------|------|
| 1 | concept-registry | `specs/concept-registry/spec.md` | 概念注册表 — 三层数据源 + author_seed 保护 | 规划中 |
| 2 | dimension-management | `specs/dimension-management/spec.md` | 维度管理 — 10 预置维度 CRUD + key 不可改 | 待实现 |
| 3 | graph-rendering | `specs/graph-rendering/spec.md` | 引用图渲染 — 力导向/同心圆/树形 + 断裂检测 | 部分实现 |
| 4 | import-export-roundtrip | `specs/import-export-roundtrip/spec.md` | 导入导出 — safe_extract + roundtrip 一致 | 部分实现 |
| 5 | sidecar-lifecycle | `specs/sidecar-lifecycle/spec.md` | 桌面壳生命周期 — 启动/健康/崩溃恢复 | 部分实现 |
| 6 | term-redline-accuracy | `specs/term-redline-accuracy/spec.md` | 术语红线 — 9 组废弃别名扫描 | 部分实现 |
| 7 | tool-ecosystem | `specs/tool-ecosystem/spec.md` | 工具生态 — 七工具链统一 API | 设计阶段 |
| 8 | validation-algorithm | `specs/validation-algorithm/spec.md` | 五维验证 — 每维 0-20 评分算法 | 部分实现 |
| 9 | novel-management | `specs/novel-management/spec.md` | 小说管理 — CRUD + 3步创建 + 映射预览 | 待实现 |
| 10 | outline-design | `specs/outline-design/spec.md` | 总纲设计 — 7步 AI 管线 + 人工审阅门禁 | 待实现 |
| 11 | volume-skeleton | `specs/volume-skeleton/spec.md` | 分卷骨架 — AI 生成 + 拖拽排序 + 角色分配 | 待实现 |
| 12 | foreshadow-system | `specs/foreshadow-system/spec.md` | 伏笔系统 — 按比例播种 + 状态追踪 | 待实现 |
| 13 | character-arc | `specs/character-arc/spec.md` | 角色弧光 — CRUD + AI 建议 + 可视化 | 待实现 |
| 14 | chapter-plan | `specs/chapter-plan/spec.md` | 章节规划 — 8维模板 + 可能性枚举 | 待实现 |
| 15 | chapter-writing | `specs/chapter-writing/spec.md` | 章节写作 — 10步管线 + 6维审查 + 断点续写 | 待实现 |
| 16 | context-engine | `specs/context-engine/spec.md` | 上下文引擎 — T0-T3 洋葱模型 | 待实现 |
| 17 | review-system | `specs/review-system/spec.md` | 审查系统 — 6维审查 + 5轮修正 + 人工接管 | 待实现 |
| 18 | audit-system | `specs/audit-system/spec.md` | 全局审计 — 5类审计 + 一致性校验 | 待实现 |
| 19 | cpms | `specs/cpms/spec.md` | 提示词管理 — 80+节点 + 变量模板 | 待实现 |
| 20 | llm-provider | `specs/llm-provider/spec.md` | LLM 提供商 — 4 提供商 + 热切换 + Mock 降级 | 待实现 |
| 21 | genre-packs | `specs/genre-packs/spec.md` | 题材包 — YAML 配置 + 4 预置 + 市集工作流 | 待实现 |
| 22 | ide-workspace | `specs/ide-workspace/spec.md` | IDE 工作台 — 四区域布局 + 目录树 + 命令面板 | 待实现 |
| 23 | character-trail | `specs/character-trail/spec.md` | 角色动线 — ECharts 时间轴 + 情绪曲线 | 待实现 |
| 24 | chat-system | `specs/chat-system/spec.md` | 对话系统 — 会话持久化 + 分页加载 | 待实现 |

### 8.3 编排索引 Spec

| Spec | 路径 | 用途 |
|------|------|------|
| writing-pipeline (索引) | `specs/writing-pipeline/spec.md` | 剧情编排管线总入口 — 链接 #9-#18 子 spec + 门禁链 |
| product (索引) | `specs/product/spec.md` | 本文档 — 链接全部 26 个 spec + 架构 + 模块 + 参考 |

### 8.4 架构与模块文档

| 层级 | 文档 | 路径 | 用途 |
|------|------|------|------|
| **架构** | 架构总览 | `docs/architecture.md` | 技术架构唯一真相源 |
| **架构** | 设计决策 | `docs/DECISIONS.md` | ADR 记录 |
| **架构** | 后端 Codemap | `docs/CODEMAPS/backend-overview.md` | DDD 四层 + 模块依赖地图 |
| **架构** | 前端 Codemap | `docs/CODEMAPS/frontend-overview.md` | 组件树 + 路由 + 数据流 |
| **模块** | 亚文化模块 | `docs/modules/subculture.md` | subculture 域 |
| **模块** | 写作引擎模块 | `docs/modules/engine.md` | engine 域 |
| **模块** | 基础设施模块 | `docs/modules/infrastructure.md` | AI/LLM/CPMS/存储 |
| **模块** | 接口层模块 | `docs/modules/interfaces.md` | 65+ API 端点全览 |
| **参考** | 研究文献 | `docs/refs/research/` | R1-R10 对标分析 |
| **参考** | 创作引擎 | `docs/refs/skill-novel-engine/` | 权威方法论参考 |

---

## 9. 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | 1.2.0 | SDD 拆分：10 → 26 spec（新增 16 个），writing-pipeline 改为索引入口 |
| 2026-06-23 | 1.1.0 | 按 fullstack v3.0 标准重组：合并 product-overview + PRD → 根级 product spec |
| 2026-06-23 | 1.0.0 | 初始创建 (product-overview.md) |
