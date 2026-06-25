# 书侠 ShuXia v0.6 全流程贯通计划

> 版本: 1.0 | 日期: 2026-06-23 | 状态: 计划阶段（无操作）
> 基于 plan-fullstack-workflow-merged.md v1.0 细化，严格对齐 skill-novel-engine/SKILL.md §2 螺旋门禁模型

---

## O · 目标总览

贯通"亚文化包导入 → 维度管理 → 小说创建(知识映射) → 总纲设计 → 分卷骨架 → 角色分配 → 角色弧光 → 章节细化 → 角色动线 → 上下文写作"全链路。每一步可独立操作、可回溯修正，且门禁不可跳过。

---

## 一 · 当前状态诊断（v0.5 → v0.6 差距）

### 1.1 已就绪 ✅

| 模块 | 当前能力 |
|------|---------|
| 亚文化导入 | ZIP/文件夹导入 + manifest.yaml 解析 + Chroma 向量化 |
| 亚文化 CRUD | packages.py 路由：list/get/create/delete + reparse |
| 维度 CRUD 后端 | dimensions.py 路由：GET/POST/PUT/DELETE |
| 文档查看器 | DocViewerView 只读渲染 |
| 小说创建 | 3 步表单 + SubcultureWorldImporter (taboos/style/chars/world_info/foreshadows/review_rules) |
| 剧情设计管线 | PlotDesignGraph 7 Agent SSE 流式生成 |
| 章节写作 | ChapterWritingGraph 10 Agent + SSE |
| 角色关系图 | CastView ECharts 关系图 + 冲突网络 + 卡片 |
| 弧光后端 | cast_arcs 表 + DDL (start_state/end_state/key_events/arc_type) |
| 伏笔追踪 | foreshadows 表 + 审计 API |
| 章节规划 API | GET/PUT /api/writing/{novel_id}/chapter/{n}/plan (8维模板) |
| 审计面板 | GlobalAuditView 五大审计 API |

### 1.2 待补齐 ⚠️ / ❌

| 模块 | 当前缺陷 | 严重度 |
|------|---------|--------|
| 维度前端 | 后端已有 CRUD，前端 PackageDetailView 无维度管理 Tab | ⚠️ 高 |
| 文档编辑 | 后端无 PATCH 端点，前端 DocViewerView 无编辑模式 | ⚠️ 高 |
| 映射预览 | 创建 Novel 时选择了亚文化包，但无预览展开 | ⚠️ 高 |
| 亚文化→小说映射 | world_info 未按维度分组（rules/items/geography/culture/background） | ⚠️ 高 |
| 大纲持久化 | PlotDesignGraph 流式完成后不落库，无法回溯编辑 | ❌ 致命 |
| 分卷骨架 | 无独立 API，无 VolumeDesign 联动 | ❌ 致命 |
| 角色分配 | 无 cast-assign 功能，角色不绑定到章节 | ❌ 致命 |
| 角色弧光 | 后端 DDL 有表，但前端 CastView 弧光视图欠完善 | ⚠️ 中 |
| 角色动线 | CharacterTrailView 存在骨架但无数据源 | ❌ 致命 |
| 章节细化 | ChapterPlanView 存在但 8 维模板联动不完整 | ⚠️ 中 |
| 各模块按钮响应 | 多个视图存在 v-if/v-else-if 断裂 / 边界状态未处理 | ⚠️ 中 |
| 目录树导航 | 无 SidebarTree，路由独立不联动 | ⚠️ 低 |

---

## 二 · 实施阶段（按 skill-novel-engine 螺旋门禁模型对齐）

### Phase 0 — 底座修复（门禁前置）

**目标**: 所有已有按钮正常响应，无运行时错误阻断。

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| F0.1 | CastView.vue v-if/else-if 链修复 | frontend/src/views/writing/CastView.vue | 当前链结构正确（line 40→46→56→62→68→132），但 Vite HMR 报错；重启 Vite 验证 |
| F0.2 | CastAssignView.vue 边界态 | frontend/src/views/writing/CastAssignView.vue | 空角色列表 / 空章节列表 / loading 态 |
| F0.3 | VolumeDesignView.vue 按钮校验 | frontend/src/views/writing/VolumeDesignView.vue | generate/save 按钮需有 loading + disabled 联动 |
| F0.4 | CharacterTrailView.vue 空态 | frontend/src/views/writing/CharacterTrailView.vue | 无数据时友好提示 + 引导跳转 |
| F0.5 | ChapterPlanView.vue 保存反馈 | frontend/src/views/writing/ChapterPlanView.vue | PUT 成功/失败 toast |
| F0.6 | DocViewerView.vue loading/error | frontend/src/views/DocViewerView.vue | 文档不存在时的 404 友好页 |
| F0.7 | DesignOverview.vue 数据映射 | frontend/src/views/writing/DesignOverview.vue | 确认从 store/API 获取维度映射数据而非硬编码 |
| F0.8 | 全局 toast 统一 | frontend/src/composables/ | 所有 API 调用失败统一接入 useToast().error() |
| F0.9 | 路由守卫 | frontend/src/router/index.ts | 不存在的 novelId 重定向到 / 并提示 |

**门禁**: npm run dev 零 Vue 编译错误 · 每个视图至少 visited once 无 console error

---

### Phase 1 — 亚文化维度全生命周期（P0 沙盒定义层）

**目标**: 亚文化的各个维度（规则/道具/地理/文化/背景故事底色）可独立增删改查。

#### 1.1 维度 CRUD 前端

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| D1.1 | PackageDetailView 增加维度管理 Tab | frontend/src/views/PackageDetailView.vue | 三 Tab：文档列表 / 维度管理 / 依赖图 |
| D1.2 | 维度列表面板 | frontend/src/components/package/DimensionPanel.vue | 表格展示：key / label / category / description；操作列：编辑 / 删除 |
| D1.3 | 维度创建/编辑对话框 | 同上 | 表单字段：key(创建后不可改) / label / category(下拉) / description |
| D1.4 | API 层对接 | frontend/src/api/packages.ts | listDimensions / createDimension / updateDimension / deleteDimension |
| D1.5 | 维度 key 约束 | 前端 + 后端 | key 创建后不可修改；唯一性校验 409 提示 |

#### 1.2 文档编辑

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| D1.6 | 文档 PATCH 端点 | backend/subculture/routers/documents.py | PATCH /api/packages/{id}/docs/{file_name} — content/category/load_triggers |
| D1.7 | DocViewerView 编辑模式 | frontend/src/views/DocViewerView.vue | 顶栏切换按钮 阅读/编辑；编辑模式 Markdown textarea + 保存 |
| D1.8 | 分类/触发词编辑 | 同上 | 编辑模式下 category 下拉 + load_triggers 标签输入 |

#### 1.3 映射预览

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| D1.9 | 映射预览 API 增强 | backend/subculture/routers/packages.py | 现有 GET /api/packages/{id}/preview 确保六类提取完整 |
| D1.10 | 创建 Novel 弹窗预览 | frontend/src/views/writing/NovelManage.vue | 选择亚文化包后展开预览面板（角色/剧情/维度/禁忌/风格） |

#### 1.4 亚文化→小说知识映射

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| D1.11 | world_info 维度化分组 | backend/engine/graph/subculture_importer.py | world_info 按维度 key 分组：rules/items/geography/culture/background |
| D1.12 | 角色解析增强 | 同上 | 从亚文化包提取角色附带 allowed_methods/forbidden_methods/traits |
| D1.13 | 剧情种子解析 | 同上 | 从 plot category 文档提取 storyline 骨架 + 关键事件 |
| D1.14 | DesignOverview 维度映射视图 | frontend/src/views/writing/DesignOverview.vue | 按维度卡片分组展示映射结果 |

**门禁**: 维度 CRUD 全生命周期测试通过 · 映射预览可展开 · world_info 有 5 个维度分组

---

### Phase 2 — 剧情编排：总纲→分卷→分章（P1 骨架搭建 + P2 剧情编织）

> 严格按照 skill-novel-engine/SKILL.md §2 螺旋门禁模型：P1 骨架搭建 → P2 剧情编织

#### 2.1 总纲设计

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| P2.1 | 大纲 CRUD API | backend/interfaces/api/v1/writing.py | POST .../outline/generate | GET .../outline | PUT .../outline |
| P2.2 | 大纲持久化 | 同上 | PlotDesignGraph SSE 流式完成后自动落库到 outlines 表 |
| P2.3 | DesignOverview 总纲视图 | frontend/src/views/writing/DesignOverview.vue | 总纲概要（卷数/部数/主线/支线）；支持编辑模式 |
| P2.4 | PlotDesign 分步生成 | frontend/src/views/writing/PlotDesign.vue | Step1: 生成总纲→审核→Step2: 生成分卷→... |

#### 2.2 分卷骨架

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| P2.5 | 分卷骨架生成 API | backend/interfaces/api/v1/writing.py | POST .../volume/{n}/generate — AI 生成分卷骨架 |
| P2.6 | 分卷骨架获取/保存 API | 同上 | GET/PUT .../volume/{n} |
| P2.7 | VolumeDesign 视图 | frontend/src/views/writing/VolumeDesignView.vue | 卷主题 / 部列表 / 章序列（可拖拽排序/增删/编辑） |
| P2.8 | 卷间主题演进校验 | 前端 + 后端 | 每卷必须有独立主题句 + 结尾钩子；参照 P1 Step 1 模板 |

#### 2.3 分卷角色分配

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| P2.9 | 章节-角色映射 API | backend/interfaces/api/v1/writing.py | POST .../volume/{n}/cast-assign — AI 根据骨架指派角色到章节 |
| P2.10 | 映射持久化表 | database.py DDL | chapter_cast 表 (chapter_id, character_id, role_in_chapter, notes) |
| P2.11 | CastAssignView | frontend/src/views/writing/CastAssignView.vue | 分卷角色列表 + 每章角色分配矩阵 |

#### 2.4 分卷伏笔播种

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| P2.12 | 分卷伏笔生成 API | backend/interfaces/api/v1/writing.py | POST .../volume/{n}/foreshadows/generate |
| P2.13 | 伏笔分配验证 | 同上 | 参照 P1 Step 4：卷一中 40% / 卷二 20% / 卷三 20% / 卷四 15% / 卷五 5% |

**门禁**: 总纲可编辑持久化 · 分卷骨架可拖拽排序 · 角色成功分配到章节 · 伏笔分布符合比例

---

### Phase 3 — 角色弧光 + 章节细化（P2 剧情编织深化）

#### 3.1 角色弧光

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| A3.1 | 弧光 CRUD 确认 | backend | 确认 GET/POST/PUT/DELETE /api/writing/{novel_id}/arcs 端点完整可用 |
| A3.2 | 弧光数据落表 | database.py DDL | character_arcs 表：id/novel_id/character_id/character_name/volume/arc_type/start_state/end_state/key_events |
| A3.3 | CastView 弧光编辑 Tab 完善 | frontend/src/views/writing/CastView.vue | 已有弧光视图骨架 (line 68-130)，确认 API 对接 + 抽屉保存逻辑完整 |
| A3.4 | 弧光 AI 建议 | backend | 基于角色起点状态 + 分卷骨架 → AI 生成弧光建议（起点/终点/关键事件） |

#### 3.2 章节细化（8 维模板）

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| A3.5 | ChapterPlan 8 维模板完善 | frontend/src/views/writing/ChapterPlanView.vue | 逐项编辑：1.定位 2.时空 3.人物 4.世界观依赖 5.剧情 6.场景 7.衔接 8.科技树节点 |
| A3.6 | 伏笔操作标记 | 同上 | 每章标注：埋设★ / 推进→ / 回收✓ |
| A3.7 | 可能性枚举视图 | frontend/src/views/writing/ChapterPlanView.vue | 章结尾展示"下一章可能方向"候选人列表 |

**门禁**: 角色弧光可创建/编辑/删除 · 8 维模板每章可独立编辑保存 · 伏笔覆盖度 ≥70%

---

### Phase 4 — 角色动线 + 全局联动（P3 细节降噪前置）

#### 4.1 角色动线

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| T4.1 | 动线 CRUD API | backend/interfaces/api/v1/writing.py | GET/POST/PUT/DELETE /api/writing/{novel_id}/trails |
| T4.2 | 动线数据模型 | database.py DDL | character_trails 表：id/novel_id/character_name/chapter_number/location/action/emotional_state/notes |
| T4.3 | 动线自动生成 | backend | 基于分卷骨架 + 角色分配 + 章节场景描述 → AI 生成角色每章动线 |
| T4.4 | CharacterTrailView 可视化 | frontend/src/views/writing/CharacterTrailView.vue | ECharts 时间轴：角色在章节轴上的位置变化 + 情绪状态曲线 |
| T4.5 | 动线与章节联动 | 同上 | 点击动线节点 → 跳转到对应章节编辑 |

#### 4.2 全局联动

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| T4.6 | 全局搜索 API | backend | GET /api/writing/{novel_id}/search?q=keyword → 文档+章节+规划+角色 |
| T4.7 | 命令面板 | frontend/src/components/workbench/CommandPalette.vue | Ctrl+K 弹出：跳转章节/角色/设定 + 执行操作 |
| T4.8 | 一致性检查 API | backend | POST /api/writing/{novel_id}/consistency-check → 跨阶段数据一致性报告 |

**门禁**: 角色动线可视化 · 搜索可用 · 一致性检查输出可操作建议

---

### Phase 5 — 收尾 + 写作上下文（P3 细节降噪 + P4 全局润色）

| ID | 任务 | 文件 | 要点 |
|----|------|------|------|
| C5.1 | 写作上下文组装 | backend/engine/context/ | ChapterWrite 启动时自动加载：本章 8 维模板 + 出场角色档案 + 伏笔清单 + 世界观规则 + 前章结尾情绪 |
| C5.2 | ChatLog 持久化 | database.py DDL + 后端 | chat_logs 表 + 写入/增量读取 |
| C5.3 | 旧 UI 清理 | 全局 | 移除不再使用的 stats-bar 重复组件、旧路由残留引用 |
| C5.4 | 后端测试覆盖 | backend/tests/ | dimensions_crud / arcs_crud / trails_crud / document_patch / mapping_preview / outline / volume / chapter_plan |
| C5.5 | 前端冒烟测试 | Playwright | 全流程 E2E：创建 Novel → 总纲 → 分卷骨架 → 角色分配 → 弧光 → 章节细化 → 动线 → 写作 |
| C5.6 | TypeScript 类型检查 | npm run typecheck | 零错误 |

---

## 三 · skill-novel-engine 指导对齐矩阵

| 引擎阶段 | 技能要求 | ShuXia 实现 |
|---------|---------|------------|
| **P0 沙盒定义** | 宪法公理 + 物理常量 + 势力版图 + 角色种子 | Phase 1：亚文化维度 CRUD + 知识映射 + DesignOverview |
| **P1 骨架搭建** | 全卷骨架 + 角色弧 + 冲突网络 + 伏笔种子 | Phase 2：总纲设计 + 分卷骨架 + 角色分配 + 伏笔播种 |
| **P2 剧情编织** | 章级规划(8维) + 可能性枚举 + 赢面验证 + 伏笔覆盖 | Phase 3：ChapterPlan 8 维 + 弧光 + 可能性枚举 |
| **P3 细节降噪** | 写作上下文 + DOC FIRST 门禁 | Phase 5：写作上下文组装 + Phase 4：动线联动 |
| **P4 全局润色** | 节奏热力图 + 伏笔回收报告 | Phase 5：一致性检查 + GlobalAudit |
| **门禁三级制** | 每个阶段门禁 PASS 才能进入下一阶段 | 每个 Phase 末尾设门禁清单 |

### P1 骨架搭建工作流对齐（详细）

| P1 Step | 技能要求 | ShuXia 功能点 | 数据表 |
|---------|---------|-------------|--------|
| Step 1: 卷结构定义 | 卷号/主题/主角阶段/章数/开篇钩子/结尾钩子 | Phase 2.2 分卷骨架生成 | volume_skeletons |
| Step 2: 角色弧设计 | 起点→事件→...→终点，每卷状态转变 | Phase 3.1 弧光 CRUD + AI 建议 | character_arcs |
| Step 3: 冲突网络 | 主冲突力量对比 + 副冲突交叉章号 | Phase 2 总纲中体现 + VolumeDesign 视图 | outlines.volumes_data |
| Step 4: 伏笔播种 | 20-40 伏笔，人物30%/事件30%/世界观25%/情感15% | Phase 2.4 分卷伏笔生成 | foreshadows |
| Step 5: 涟漪检查 | ripple.py --full-project | Phase 4.2 一致性检查 API | — |
| Step 6: 门禁提交 | Consistency Auditor 弧线完整性审查 | Phase 末尾门禁清单 | — |

### P2 剧情编织工作流对齐（详细）

| P2 Step | 技能要求 | ShuXia 功能点 |
|---------|---------|-------------|
| Step 1: 章级规划 | 8 维模板逐章填写 | Phase 3.2 ChapterPlan 8 维编辑 |
| Step 2: 可能性枚举 | enumerate.py --chapter N --count 5 | Phase 3.2 章结尾候选列表 |
| Step 3: 赢面验证 | 关键冲突章赢面公式 | Phase 4.2 一致性检查中集成 |
| Step 4: 伏笔覆盖 | 逐章检查埋设/推进/回收 | Phase 3.2 伏笔操作标记 |

---

## 四 · API 端点总表

### 4.1 亚文化维度（已有）

```
GET    /api/packages/{pkg_id}/dimensions       — 列表
POST   /api/packages/{pkg_id}/dimensions       — 创建
PUT    /api/packages/{pkg_id}/dimensions/{id}  — 更新
DELETE /api/packages/{pkg_id}/dimensions/{id}  — 删除
```

### 4.2 文档编辑（需新增）

```
PATCH  /api/packages/{pkg_id}/docs/{file}      — 编辑文档内容/分类/触发词
```

### 4.3 映射预览（需增强）

```
GET    /api/packages/{pkg_id}/preview           — 亚文化映射预览（展示将映射到novel的taboos/chars/world_info等）
```

### 4.4 总纲（需新增）

```
POST   /api/writing/{novel_id}/outline/generate — AI 生成总纲
GET    /api/writing/{novel_id}/outline          — 获取总纲
PUT    /api/writing/{novel_id}/outline          — 保存编辑
```

### 4.5 分卷骨架（需新增）

```
POST   /api/writing/{novel_id}/volume/{n}/generate     — AI 生成分卷骨架
GET    /api/writing/{novel_id}/volume/{n}              — 获取
PUT    /api/writing/{novel_id}/volume/{n}              — 保存
POST   /api/writing/{novel_id}/volume/{n}/cast-assign  — 章节-角色映射
POST   /api/writing/{novel_id}/volume/{n}/foreshadows/generate — 伏笔生成
```

### 4.6 角色弧光（需确认）

```
GET    /api/writing/{novel_id}/arcs             — 列表
POST   /api/writing/{novel_id}/arcs             — 创建
PUT    /api/writing/{novel_id}/arcs/{id}        — 更新
DELETE /api/writing/{novel_id}/arcs/{id}        — 删除
```

### 4.7 角色动线（需新增）

```
GET    /api/writing/{novel_id}/trails           — 列表（可按卷/角色过滤）
POST   /api/writing/{novel_id}/trails           — 创建
PUT    /api/writing/{novel_id}/trails/{id}      — 更新
DELETE /api/writing/{novel_id}/trails/{id}      — 删除
```

### 4.8 章节细化（已有）

```
GET    /api/writing/{novel_id}/chapter/{n}/plan — 获取 8 维模板
PUT    /api/writing/{novel_id}/chapter/{n}/plan — 保存 8 维模板
```

### 4.9 审计（已有）

```
POST   /api/writing/{novel_id}/audit/foreshadows
POST   /api/writing/{novel_id}/audit/rhythm
POST   /api/writing/{novel_id}/audit/ripple
POST   /api/writing/{novel_id}/audit/constitution
POST   /api/writing/{novel_id}/audit/creative
```

### 4.10 新增端点

```
GET    /api/writing/{novel_id}/search?q=keyword       — 全局搜索（文档+章节+规划+角色）
POST   /api/writing/{novel_id}/consistency-check       — 跨阶段数据一致性检查
```

---

## 五 · 前端页面清单

| 页面 | 路由 | 当前状态 | Phase |
|------|------|---------|-------|
| HomeView | / | 已有 | F0 微调 |
| ImportView | /import | 已有 | — |
| PackageDetailView | /packages/:id | 需加维度 Tab | D1.1 |
| DocViewerView | /packages/:id/docs/:docId | 需加编辑模式 | D1.7 |
| GraphView | /packages/:id/graph | 已有 | — |
| SettingsView | /settings | 已有 | — |
| NovelManage | /writing/novels | 需加映射预览 | D1.10 |
| WritingWorkspaceView | /writing/:novelId | 骨架占位 | ADR-100 |
| DesignOverview | /writing/:novelId/overview | 需维度映射 | D1.14/P2.3 |
| PlotDesign | /writing/design/:novelId | 需分步生成 | P2.4 |
| VolumeDesignView | /writing/:novelId/volume/:n | 需对接 API | P2.7 |
| CastAssignView | /writing/:novelId/volume/:n/cast | 空壳 | P2.11 |
| CastView | /writing/:novelId/cast | 弧光欠完善 | A3.3 |
| ForeshadowView | /writing/:novelId/foreshadows | 需操作 UI | P2.13 |
| CharacterTrailView | /writing/:novelId/trails | 空壳 | T4.4 |
| ChapterPlanView | /writing/:novelId/chapter/:n/plan | 8 维欠完整 | A3.5 |
| ChapterWrite | /writing/chapter/:novelId | 已有 | C5.1 |
| ChapterRead | /writing/:novelId/chapter/:n | 已有 | — |
| GlobalAuditView | /writing/:novelId/audit | 已有 | — |

---

## 六 · 数据库新增表 DDL

```sql
-- 大纲持久化
CREATE TABLE IF NOT EXISTS outlines (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL UNIQUE,
    content TEXT NOT NULL DEFAULT '',
    volumes_data TEXT NOT NULL DEFAULT '[]',
    created_at TEXT,
    updated_at TEXT,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- 分卷骨架
CREATE TABLE IF NOT EXISTS volume_skeletons (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    volume_number INTEGER NOT NULL,
    theme TEXT NOT NULL DEFAULT '',
    parts_data TEXT NOT NULL DEFAULT '[]',
    chapter_sequence TEXT NOT NULL DEFAULT '[]',
    hook_end TEXT NOT NULL DEFAULT '',
    created_at TEXT,
    updated_at TEXT,
    UNIQUE (novel_id, volume_number),
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- 章节-角色映射
CREATE TABLE IF NOT EXISTS chapter_cast (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    chapter_number INTEGER NOT NULL,
    character_name TEXT NOT NULL,
    role_in_chapter TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- 角色动线
CREATE TABLE IF NOT EXISTS character_trails (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    character_name TEXT NOT NULL,
    chapter_number INTEGER NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    action TEXT NOT NULL DEFAULT '',
    emotional_state TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- 聊天日志
CREATE TABLE IF NOT EXISTS chat_logs (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);
```

---

## 七 · DOC FIRST 落地规则

> 对齐 AGENTS.md 零 DOC FIRST 铁律

### 7.1 每个 Phase 开始前

- [ ] 本 Phase 涉及的设定文档已确认最新？
- [ ] 本 Phase 涉及的 API schema 已文档化？
- [ ] 本 Phase 涉及的角色 allowed_methods/forbidden_methods 已确认？

### 7.2 每个 Phase 完成后

- [ ] 变更已同步到设计文档？
- [ ] 新增端点已更新 API 文档？
- [ ] 新增表已记录在 database schema 文档？

### 7.3 反模式

| 借口 | 反驳 |
|------|------|
| "先写完代码再补文档" | NO — DOC SYNC GATE 不过不能声称完成 |
| "这个 Phase 很简单不需要文档" | 简单 = 偷渡矛盾最多的地方 |
| "数据表就几个字段，不用写文档" | 没落盘的 schema 不存在 |

---

## 八 · 最终门禁检查清单

### 亚文化维度
- [ ] 亚文化维度可增删改查
- [ ] world_info 按维度分组 (规则/道具/地理/文化/背景)
- [ ] 角色解析含 allowed_methods/forbidden_methods
- [ ] 剧情种子正确解析到 storyline
- [ ] 映射预览可展开

### 按钮响应
- [ ] 每个模块每个按钮正常响应
- [ ] 零 Vue 编译错误
- [ ] 每个视图至少 visited once 无 console error

### 剧情编排
- [ ] 总纲可生成/查看/编辑/持久化
- [ ] 分卷骨架可生成/查看/编辑 (拖拽排序)
- [ ] 分卷角色分配矩阵可操作
- [ ] 分卷伏笔分布符合比例 (卷一40% 卷二20% 卷三20% 卷四15% 卷五5%)
- [ ] 角色弧光可创建/编辑/删除
- [ ] 章节 8 维模板完整可编辑
- [ ] 伏笔覆盖度 >= 70%

### 角色动线
- [ ] 角色动线可视化 (时间轴/动线地图)
- [ ] 动线与章节可联动跳转

### 全局能力
- [ ] 全局搜索可用
- [ ] 一致性检查输出可操作建议
- [ ] ChatLog 持久化
- [ ] 命令面板 Ctrl+K 可用

### 质量
- [ ] 旧 UI 无残留引用
- [ ] npm run typecheck 通过
- [ ] 后端测试覆盖新增端点
- [ ] 全流程 E2E 冒烟通过

---

## 九 · 执行顺序与依赖

```
Phase 0 (底座修复)
    |
Phase 1 (亚文化维度+映射)
    |
Phase 2 (总纲->分卷->角色分配)
    |
Phase 3 (弧光+章节细化)
    |
Phase 4 (动线+全局联动)
    |
Phase 5 (收尾+写作上下文)
```

每个 Phase 末尾设门禁，PASS 才能进入下一 Phase。严禁跳过门禁。

---

## 十 · 风险与规则

1. **DOC FIRST** — 功能变更前先更新设计文档
2. **改动要小** — 每个变更聚焦单一任务，方便审查
3. **不做直接数据库操作** — 所有数据变更通过 API -> Service -> DB
4. **验证门禁** — 每个 Phase 完成后跑 pytest + 冒烟测试
5. **维度 key 不可变** — 创建后只可改 label/description
6. **ChatLog 增量加载** — 长会话需分页
7. **不胡编路径和配置** — 所有路径以实际文件系统为准
8. **门禁不可跳过** — 每个阶段的门禁必须 PASS 才能进入下一阶段

---

> 本计划为纯设计文档，未经用户确认不执行任何操作。
> 实施时严格遵循：改动要小 · 方便审查 · 门禁不可跳过 · DOC FIRST。
> 对齐 skill-novel-engine 螺旋门禁模型 P0->P1->P2->P3->P4 五阶段。
