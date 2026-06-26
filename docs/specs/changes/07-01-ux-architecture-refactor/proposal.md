# Proposal: UX 架构重构 — 6 大分组 + 真实缺口补全 + 引擎能力聚合

> **变更编号**: 07-01-ux-architecture-refactor
> **创建日期**: 2026-06-26
> **修订日期**: 2026-06-26（基于 gitnexus 真实代码状态重写）
> **状态**: 待 approved
> **关联**: shuxia-novel-engine references + 当前 UI 现状调研（已用 gitnexus 验证）
> **变更类型**: 前端集成 + 导航/分组架构 + 1 项后端补全（章节删除 API）
> **核心原则**: 复用现有后端，不重写 API；前端缺失 ≠ 后端缺失

---

## Why

当前 UI 是"提了啥堆砌啥"的产物，缺乏**整体导航架构**与**模块逻辑分组**。但 shuxia-novel-engine 已定义的核心能力（5 阶段 + 5 大 Agent + 5 级门禁 + 6 大引擎能力 + 7 个 W_ workflow）**后端基本完整**，UI 缺失主要是**前端集成**问题而非**后端 API 缺口**。

### 真实"堆砌"证据（已用 gitnexus + Grep 验证）

**1. 侧栏与路由表扁平无 group（真实）**

- 侧栏 [App.vue:265-271](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue#L265-L271) 仅 5 项扁平菜单，无任何分组语义
- 路由表 [router/index.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/router/index.ts) 25 条路由全部扁平，无 `meta.group` 标记
- 6 大模块（首页/亚文化库/写作模块/工作台/书目管理/设置）边界模糊

**2. 导航硬编码与 dead code（真实）**

- [App.vue:282-321](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue#L282-L321) `navigate` 函数有 **17 个 MAP 硬编码**（`/writing/overview/world`、`/writing/design/main`、`/writing/plan/enum` 等），全部对应已移除的子菜单，是 dead code
- [App.vue:323-350](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue#L323-L350) `onBookPicked` 函数**重复了同一份 17 项 MAP**（典型 DRY 违反）

**3. CRUD 范式真实缺口（已逐项验证）**

| 模块 | 当前状态 | 缺口 |
|------|---------|------|
| 概念注册表 | [ConceptRegistryView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/ConceptRegistryView.vue) 完整 CRUD（list/search/create/update/delete） | ❌ 无 |
| 角色 | [CastView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/CastView.vue) 路由仍有效 `/writing/:novelId/cast` | ⚠️ CRUD 完整度待审查 |
| ModelSettings | 路由 `/settings/models` 已存在（[router/index.ts:15](file:///d:/workspace/ai-dev/shuxia/frontend/src/router/index.ts#L15)） | ⚠️ 仅侧栏未暴露子菜单 |
| 卷宗列表 | [NovelManage.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/NovelManage.vue) grep `volume/dossier` 0 命中 | ✅ 缺失 |
| 章节删除 | [ChapterWrite.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue) grep `删除/delete` 0 命中；后端 [writing_structure.py:371](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_structure.py#L371) 仅删 chapter_cast 关系，无章节删除 API | ✅ 缺失（**需补后端 API**） |
| 世界构建已构建列表 | [WorldBuilderView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/world-builder/WorldBuilderView.vue) grep `list/已构建/history` 0 命中 | ✅ 缺失 |
| 书目编辑 | 后端 [writing_novel.py:116-135](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_novel.py#L116-L135) `api_update_novel` 已存在；前端未接 | ✅ 缺失（仅前端接 API） |

**4. 死代码清单（gitnexus 验证：7 个非 8 个）**

| 文件 | 状态 |
|------|------|
| [WorkbenchTraeEditorArea.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/workbench/WorkbenchTraeEditorArea.vue) | 死代码（0 import） |
| [WorkbenchTraeBottomPanel.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/workbench/WorkbenchTraeBottomPanel.vue) | 死代码（0 import） |
| [ChatLog.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/components/ChatLog.vue) | 死代码 |
| [SkillList.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/settings/SkillList.vue) | 死代码（被 SkillManager 替代） |
| [BottomBar.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/layout/BottomBar.vue) | 死代码 |
| [StatsTopBar.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/stats/StatsTopBar.vue) | 死代码 |
| [BreadcrumbNav.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/BreadcrumbNav.vue) | 死代码 |

**5. P0-P4 阶段入口"有意精简"非"未补回"（修正前 proposal 错误归因）**

- [App.vue:263-264](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue#L263-L264) 注释明确写"R1 移除侧栏创作流水线 — P0-P4 5 项移出（仅便利模式操作台存在）"
- 这是 06-27-fix 中**有意的精简决策**，非遗漏
- 本变更需要**重新评估**该决策（详见 C4）

**6. 引擎能力后端完整，UI 分散（修正前 proposal 严重低估）**

| 引擎能力 | 后端 | 前端 | 状态 |
|---------|------|------|------|
| 六维评估 | ✅ `evaluate_service.score_dimensions` ([scoring.py:34-63](file:///d:/workspace/ai-dev/shuxia/backend/subculture/services/scoring.py#L34-L63)) | ✅ [GlobalAuditView.vue:268](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/GlobalAuditView.vue#L268) 雷达图 | 完整 |
| 涟漪传播 | ✅ `api_audit_ripple` ([writing_audit.py:163-205](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_audit.py#L163-L205)) | ✅ [GlobalAuditView.vue:303](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/GlobalAuditView.vue#L303) `rippleGraphOption` | 完整 |
| 主题密度 | ✅ `api_audit_creative` ([writing_audit.py:262-302](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_audit.py#L262-L302)) | ✅ [GlobalAuditView.vue:209-217](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/GlobalAuditView.vue#L209-L217) heatmap | 完整 |
| 武戏四维 | ✅ `evaluate_service.combat_score` ([evaluate_service.py:183-233](file:///d:/workspace/ai-dev/shuxia/backend/subculture/services/evaluate_service.py#L183-L233)) | ⚠️ [ChapterWrite.vue:325-343](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue#L325-L343) 已调 `combatScore`，**无独立面板** | 后端完整，UI 需独立化 |
| 文戏温度 | ✅ `evaluate_service.drama_score` ([evaluate_service.py:247-289](file:///d:/workspace/ai-dev/shuxia/backend/subculture/services/evaluate_service.py#L247-L289)) | ⚠️ [ChapterWrite.vue:327-343](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue#L327-L343) 已调 `dramaScore`，**无独立面板** | 后端完整，UI 需独立化 |
| 枚举候选矩阵 | ❌ backend 0 实现（gitnexus query 0 命中）；仅 [docs/references/shuxia-novel-engine/scripts/enumerate.py](file:///d:/workspace/ai-dev/shuxia/docs/references/shuxia-novel-engine/scripts/enumerate.py) 参考脚本 | ❌ 无 | **需补后端 + UI** |

**7. 文档脚本与产品代码的"双套实现"风险**

[docs/references/shuxia-novel-engine/scripts/](file:///d:/workspace/ai-dev/shuxia/docs/references/shuxia-novel-engine/scripts) 下 12 个参考脚本（含 `evaluate.py`/`ripple.py`/`theme_check.py`/`enumerate.py`/`combat_narrative.py`/`drama_narrative.py`）与 [backend/subculture/services/evaluate_service.py](file:///d:/workspace/ai-dev/shuxia/backend/subculture/services/evaluate_service.py) 产品代码存在重复逻辑。
- **决策点**：明确"以 backend 为准，docs/scripts 仅作参考/归档"，不引入同步维护负担

## What

**变更总览**：6 大模块分组 + 真实 CRUD 缺口补全 + 引擎能力聚合 + 死代码清理 + navigate 硬编码清理

1. **6 大模块分组**：侧栏 5 项扁平 → 6 大 group（首页/亚文化库/写作模块/工作台/书目管理/设置），路由表加 `meta.group`
2. **navigate 函数重构**：删除 17 个 MAP dead code + 抽出 `routeResolver` composable（DRY）
3. **真实 CRUD 缺口补全**：卷宗列表 + 章节删除（**需新增 1 个后端 API**）+ 世界构建已构建列表 + 书目编辑（前端接 `api_update_novel`）
4. **引擎能力聚合**：GlobalAuditView 现有能力（六维/涟漪/主题）保留；武戏/文戏从 ChapterWrite 抽出到独立面板；枚举候选矩阵（**需新增 1 个后端 API**）
5. **P0-P4 阶段入口重评**：基于真实使用频率决定是否恢复（详见 C4 决策点）
6. **7 死代码清理**（修正前 "8 死代码" 是错的）
7. **首页精简（剩余部分）**：U03/U04/U07 已在 [06-27-fix tasks.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/06-27-04-23-fixes/tasks.md) 修复；本变更处理剩余职责剥离

## Capabilities

### C1: 6 大模块分组与导航重构

- **侧栏重写**（[App.vue:265-271](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue#L265-L271)）
  - 引入 `n-menu` group 机制（`type="group"`）
  - 6 大 group：首页/亚文化库/写作模块/工作台/书目管理/设置
  - 每个 group 含子菜单（折叠/展开）
- **路由表 `meta.group` 标记**（[router/index.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/router/index.ts)）
  - 25 路由逐个加 `meta.group` + `meta.order`
  - 侧栏 group 自动从 `meta.group` 派生（避免双源）
- **`routeResolver` composable 新建**
  - 抽离 [App.vue:289-307](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue#L289-L307) 的 17 个 MAP 硬编码
  - 替换为 `router.resolve({ name: 'cast', params: { novelId } })` 风格
  - 同步重构 `onBookPicked` 移除重复 MAP

### C2: 真实 CRUD 缺口补全（修正前 proposal 多项误判已删除）

| 缺口 | 实现 | 后端需求 |
|------|------|---------|
| **卷宗列表** | NovelManage.vue 加 volume tab，列表显示卷宗 + 跳 `/writing/:novelId/volume/:n` | ❌ 无（路由已存在） |
| **章节删除** | ChapterWrite.vue 加"删除章节"按钮（带二次确认） | ✅ **需新增** `DELETE /api/v1/writing/{novel_id}/chapter/{chapter_num}` |
| **世界构建已构建列表** | WorldBuilderView.vue 加"已构建世界"侧栏（按 created_at 倒序） | ❌ 无（复用现有 list API） |
| **书目编辑** | NovelManage.vue 加"编辑"按钮，弹 Drawer 接 `api_update_novel` | ❌ 无（后端已有） |

### C3: ParseDiffPanel 模式扩展到正文（重新定位）

- **修正前 proposal 错误**：把"重解析/解析对比/原文对比"当作"通用化后台接续任务"
- **正确理解**：[ParseDiffPanel](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/subculture/components/ParseDiffPanel.vue) 是 06-26-subculture-ux-redesign 中已实现的亚文化库 split-view（72 tests GREEN）
- **本变更工作**：
  - 定义通用接口契约 `SplitViewPanel<T>`：`{ source: Ref<T>, parsed: Ref<T>, diff: Ref<DiffLine[]> }`
  - 在 ChapterWrite.vue 加"原文 vs 正文"split-view（输入：原始大纲 + 实际章节内容）
  - 后续扩展：包结构 vs 提取物（已实现）、设计总纲 vs 实际章节（本变更）

### C4: P0-P4 阶段流水线可视化（**删除原 R3 后端 API 缺口风险**）

- **真实后端状态**：`build_plot_design_graph` 已被 **7 个 API** 调用（gitnexus impact）：
  - `api_write_chapter` / `api_write_chapter_stream`（[writing_chapter.py](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_chapter.py)）
  - `api_design_stream` / `api_confirm_design` / `api_trigger_design`（[writing_novel.py](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_novel.py)）
  - `api_pipeline_state`（[writing_chapter.py](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_chapter.py)）
  - `handle_request`（[supervisor.py:69-202](file:///d:/workspace/ai-dev/shuxia/backend/engine/graph/supervisor.py#L69-L202) `WritingSupervisor` 状态机）
- **本变更 UI 工作**（无后端改动）：
  - 阶段入口：`StageProgress` 组件展示 5 阶段（P0 沙盒/P1 骨架/P2 大纲/P3 章节/P4 审计）当前状态
  - 螺旋门禁状态：复用 `api_pipeline_state` 返回的 `gates` 字段
  - 子任务进度：复用 `task_history` 表的进度
  - Agent 交接：展示 5 大 Agent 协作链（plot_orchestrator/scene_composer 等）
- **决策点**（需用户确认）：
  - 选项 A：恢复 [App.vue:263-264](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue#L263-L264) 移除的 P0-P4 侧栏入口
  - 选项 B：仅在工作台内放入口（不破坏当前扁平精简）
  - 倾向 B（保守），由用户决策

### C5: 引擎能力统一面板（聚合 + 独立化 + 新建）

**5.1 聚合 GlobalAuditView 现有能力**（**修正前 proposal 误判为缺失**）

- GlobalAuditView.vue 现有 3 个 tab（六维/涟漪/主题）**保留**
- 新增"引擎能力"统一入口 `/writing/:novelId/engines`（路由新增），聚合六维/涟漪/主题/武戏/文戏/枚举 6 大能力

**5.2 武戏/文戏从 ChapterWrite 抽出**

- [ChapterWrite.vue:325-343](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue#L325-L343) `combatScore`/`dramaScore` 调用逻辑**抽出**到 `useEnginePanel` composable
- 新增 `EnginePanel.vue` 组件，武戏/文戏独立展示（雷达图 + 维度细项）
- ChapterWrite.vue 改为"在右侧面板调 EnginePanel"（非内联）

**5.3 枚举候选矩阵（**需新增后端**）**

- 后端：参考 [docs/references/shuxia-novel-engine/scripts/enumerate.py](file:///d:/workspace/ai-dev/shuxia/docs/references/shuxia-novel-engine/scripts/enumerate.py) 实现 `POST /api/v1/writing/{novel_id}/enumerate` 端点
- 前端：矩阵展示（候选 × 评分），可点击应用

### C6: 死代码清理（修正前 "8 死代码 3 deprecated" 是错的）

**6.1 7 死代码删除**（gitnexus 验证）

- 7 个文件直接 `DeleteFile`（在 `frontend/src/components/workbench/` + `frontend/src/components/layout/` + `frontend/src/components/stats/` 等）
- 删除前用 `Grep` 全仓验证 import 数 = 0

**6.2 1-2 deprecated 审查**

- `GraphView.vue`：路由 `/packages/:id/graph` 仍有效，**非 deprecated**，需评估
- `RuleManager.vue`：路由 `/settings/rules` 仍有效，**非 deprecated**
- `ModeTabs.vue`：已被 06-27-fix W01 删除（[06-27 tasks.md:99](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/06-27-04-23-fixes/tasks.md#L99) 确认）
- **结论**：无 deprecated 残留，仅清理 7 死代码

**6.3 工作台命名统一**

- 3 个工作台布局文件保留现有命名（`WorkbenchLayoutUnified.vue` / `DynamicWorkbenchRouter.vue` / `ExpertModeDirect.vue`），已符合规范

### C7: 首页精简（剩余职责剥离）

- **已修复**（[06-27-fix tasks.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/06-27-04-23-fixes/tasks.md)）：U03（删 4 重复入口）/ U04（删顶栏 KPI 重复）/ U07（删首页 P0-P4 流水线）
- **本变更处理**：HomeView.vue 剩余职责剥离
  - 移除"创建作品"表单（与 NovelManage 重复）
  - 移除"导入包"卡片（与 ImportView 重复）
  - 保留：欢迎语 + 快捷入口（去重后）+ 侧栏 3 KPI

## Non-Goals

- 不重写后端 API（仅新增 2 个端点：章节删除 + 枚举候选，详见 C2/C5）
- 不引入新 UI 框架（继续用 Naive UI 2.44 + Vue 3）
- 不实现 W_INIT/W_BRAINSTORM/W_OUTLINE/W_PLOT/W_CHAPTER/W_REVIEW/W_AUDIT 的后端 graph（gitnexus 验证 backend 0 命中，**修正前 proposal 误判为"仅 UI 缺失"**）和 UI
- 不实现 S00-S60 状态文档 UI 入口
- 不实现 Schema 四层表结构的 ER 图可视化
- 不实现配置体系 UI（双层配置 + 场景权重矩阵）
- 不实现 useWorkbenchMode toggleMode 改造（当前实现已稳定，保留）
- 不重写 navigate 函数为 Vue Router `router.resolve` 风格（C1 用 `routeResolver` composable 局部替换，不全局重构）

## 影响范围

- **涉及模块**：首页（HomeView）、亚文化库（SubcultureLibrary/WorldBuilder/ConceptRegistry/PackageStructure）、写作模块（13 个 `/writing/*` 视图）、书目管理（NovelManage）、工作台（3 文件）、设置（SettingsView/ModelSettings/RuleManager/SkillManager）、侧栏菜单、路由表
- **涉及文件数估计**：约 35-40 个
- **新增后端 API**：3 个（章节删除 DELETE + 枚举候选 POST + 写作模块 group 路由标签）
- **删除文件**：7 个（死代码）
- **是否破坏现有功能**：是 — 路由表加 `meta.group`、侧栏分组化、navigate 函数重构（17 MAP 移除）、C5 EnginePanel 替换 ChapterWrite 内联、C5.3 枚举端点新建
- **数据迁移**：无（仅前端架构调整 + 新增 API，不改数据模型）

## Risks

- **R1: 路由表 `meta.group` 改造可能影响现有书签/深链** — 加 `meta` 字段不破坏路径，但需要在改造前 `gitnexus impact` 验证所有路由引用
- **R2: 死代码删除需 0 import 验证** — 删除前 `Grep "from.*WorkbenchTraeEditorArea"` + `Grep "import.*WorkbenchTraeEditorArea"` 全仓确认 0 命中
- **R3: ~~P0-P4 阶段流水线后端 API 缺口~~** — **已删除**（gitnexus impact 证明 `build_plot_design_graph` 已被 7 API 调用）
- **R4: 武戏/文戏从 ChapterWrite 抽出可能丢失上下文** — `useEnginePanel` composable 必须保留原 `editorContent`/`combatScoreLoading` 等所有依赖
- **R5: navigate 函数 `routeResolver` 重构可能影响其他模块** — 需 `gitnexus impact` 验证 `navigate` 函数的所有调用方（grep `navigate(`）
- **R6: 文档脚本与 backend 双套实现维护负担** — 明确"以 backend 为准，docs/scripts 仅作参考/归档"，本变更不引入同步机制
- **R7（新增）: 6 大 group 划分与用户心智模型偏差** — 用户在 [memory 2026-06-26 21:38:53](file:///c:/Users/septe/.trae-cn/memory/projects/-d-workspace-ai-dev-shuxia/20260626/topics.md) 已给出明确分组："首页-亚文化库（含世界构建属于亚文化的一个阶段）→ 书目管理 → 工作台 → 设置"——本变更 6 大 group 与用户口径**不一致**（用户 5 组不把"写作模块"独立）——**决策点**：采用用户 5 组 vs 本变更 6 组？

## 决策点（需用户确认）

| 编号 | 决策 | 倾向 | 影响 |
|------|------|------|------|
| D1 | P0-P4 阶段入口恢复 vs 仅工作台内 | **B（仅工作台内）** ✅ 已确认 | 不破坏当前扁平精简 |
| D2 | 6 大 group vs 用户口径 5 大 group | **6 大 group** ✅ 已确认 | C1 写作模块独立 group |
| D3 | 章节删除后端 API 走 FastAPI 标准 vs 复用 writing_structure | **FastAPI 标准** ✅ 已确认 | C2 新增 `@router.delete` |
| D4 | 枚举候选矩阵是否在本变更内实现 | **本 spec 内实现** ✅ 已确认 | C5.3 范围扩大 |

**附加约束（用户 2026-06-26）**：
- 任务太多时需显式分出**可并发开发的子任务**
- 本轮只排计划（spec.md / design.md / tasks.md），不执行 TDD
- 用户审核 plan 后再启动实施阶段

---

## 评审报告（本次重写的依据）

本次重写基于 gitnexus + Grep + Read 验证的 7 项关键发现：

1. `execute_instruction` 统一入口已存在（[orchestrator.py:160-256](file:///d:/workspace/ai-dev/shuxia/backend/engine/orchestrator.py#L160-L256)），被 5 个 API 依赖
2. `build_plot_design_graph` P1 流水线已实现，被 7 个 API 依赖
3. `api_update_novel` 书目编辑 API 已存在
4. 6 大引擎能力中 4 个（涟漪/六维/主题/武戏/文戏）后端+前端 API 完整
5. 死代码 7 个非 8 个、ModeTabs 已被删除
6. navigate 函数 17 个 MAP 是 dead code
7. docs/scripts 与 backend 双套实现需明确"以 backend 为准"

详细评审报告见 proposal §Why §What §Capabilities §Risks 各节内嵌的 gitnexus/Read 验证引用。

---

**执行人**: 主上下文（用户明确要求"自己评估和分析"，不委派子代理）
**审批门禁**: 决策点 D1-D4 全部确认 → 进入 spec 阶段
