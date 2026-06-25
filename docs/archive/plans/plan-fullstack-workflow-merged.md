# 书侠 ShuXia v0.3 全栈工作流总计划

> 整合自：`plan-fullstack-workflow-v1.md` + `v0.3-full-workflow-plan.md`
> 版本: 1.0 | 日期: 2026-06-22 | 目标: 全流程贯通

---

## 一 · 当前状态诊断

| 模块 | 状态 | 致命缺陷 |
|------|------|---------|
| 亚文化导入 | ✅ ZIP/文件夹导入 + 自动分类 | ❌ 导入后文档只读，不能编辑内容/分类/触发词 |
| 亚文化维度 | ⚠️ 隐含在文档分类中 | ❌ 无显式维度 CRUD API + 前端面板 |
| 小说创建 | ✅ 3 步表单 + SubcultureWorldImporter | ❌ 创建表单埋底部；选择亚文化后无预览映射结果 |
| 亚文化→小说映射 | ✅ 六类提取(taboos/style/chars/world/foreshadows/review_rules) | ❌ 黑箱操作；world_info 未按维度分组 |
| 剧情编排 | ✅ PlotDesignGraph 7 Agent SSE 流式 | ❌ 一键生成，无法分步迭代；产出只读 |
| 大纲/故事线/伏笔 | ✅ AI 生成 + DB 存储 | ❌ 不能增删改、手动调整顺序；未持久化到业务表 |
| 角色管理 | ✅ CastView 关系图+卡片 | ⚠️ 基础编辑模式；无弧光线；未与骨架联动 |
| 角色动线 | ❌ 不存在 | 无数据结构 + 无视图 |
| 章节写作 | ✅ ChapterWritingGraph 10 Agent | ✅ 相对完整 |
| UI 布局 | ⚠️ Naive UI 组件 | ❌ 无统一 TopBar/BottomBar；统计重复；导航扁平 |

---

## 二 · 架构决策 (ADR)

### ADR-100：IDE 四区域布局

```
┌──────────────────────────────────────────────────────────┐
│  TopBar: 项目选择器 + 面包屑 + 全局操作 (Ctrl+K/Ctrl+Shift+F) │
├──────────┬───────────────────────┬───────────────────────┤
│ 左侧边栏  │   主内容区              │  右侧面板（可选）       │
│ (240px)  │   (flex-1)            │   (360px)             │
│          │                       │                       │
│ 📁 目录树 │   Tab 标签页            │   AI Chat /           │
│  - 大纲   │   ┌───────────────┐   │   审查面板 /           │
│  - 角色   │   │ 编辑器/阅读器   │   │   上下文查看器         │
│  - 伏笔   │   │               │   │                       │
│  - 章节   │   │               │   │                       │
│  - 世界观 │   └───────────────┘   │                       │
│  - 动线   │                       │                       │
├──────────┴───────────────────────┴───────────────────────┤
│  BottomBar: 输出 / 管线状态 / 日志                         │
└──────────────────────────────────────────────────────────┘
```

### ADR-101：目录树式导航（替代扁平路由映射）

```
左侧边栏目录树（一个 Novel 一棵树）:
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

### ADR-102：剧情编排分步迭代（替代一刀切管线）

```
Step 1: 总纲设计 → AI 生成候选 → 用户审核/编辑/确认
Step 2: 分卷骨架 → 逐卷 AI 生成部/章骨架 → 用户调整顺序/增删
Step 3: 角色分配 → 基于分卷骨架指派角色 + 设定弧光
Step 4: 伏笔播种 → 分卷伏笔 AI 生成 → 用户标注埋设/触发/回收章号
Step 5: 章节细化 → 逐章 8 维模板编辑
Step 6: 角色动线 → 根据骨架自动生成 → 用户调整
```

### ADR-103：维度化亚文化管理

亚文化包不再只有扁平文档列表，增加维度层：

| 维度 Key | 显示名 | 对应文档 Category |
|----------|--------|-------------------|
| `physics` | 物理法则 | physics |
| `faction` | 势力版图 | faction |
| `geography` | 地理设定 | geography |
| `culture` | 文化禁忌 | culture |
| `items` | 道具装备 | technique |
| `rules` | 规则体系 | meta |
| `economy` | 经济体系 | economy |
| `characters` | 角色种子 | character |
| `storyline` | 剧情种子 | plot |
| `background` | 背景故事底色 | meta |

---

## 三 · 数据模型

### 3.1 DDL 新增

```sql
-- 维度表（subculture.sql 新增）
CREATE TABLE IF NOT EXISTS dimensions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id TEXT NOT NULL,
    key TEXT NOT NULL,
    label TEXT NOT NULL,
    category TEXT DEFAULT '',
    description TEXT DEFAULT '',
    FOREIGN KEY (package_id) REFERENCES packages(id) ON DELETE CASCADE,
    UNIQUE(package_id, key)
);

-- 角色弧光表（writing.sql 新增）
CREATE TABLE IF NOT EXISTS character_arcs (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    character_name TEXT NOT NULL,
    volume INTEGER NOT NULL,
    start_state TEXT NOT NULL,
    end_state TEXT NOT NULL,
    key_events TEXT NOT NULL DEFAULT ''[]'',  -- JSON [{chapter, event}]
    arc_type TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
    UNIQUE(novel_id, character_name, volume)
);

-- 角色动线表（writing.sql 新增）
CREATE TABLE IF NOT EXISTS character_trails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    novel_id TEXT NOT NULL,
    character_name TEXT NOT NULL,
    volume INTEGER NOT NULL,
    chapter INTEGER NOT NULL,
    location TEXT NOT NULL,
    location_key TEXT DEFAULT '',
    event_summary TEXT DEFAULT '',
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- ChatLog 持久化表（writing.sql 新增）
CREATE TABLE IF NOT EXISTS chat_logs (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    agent TEXT NOT NULL,
    type TEXT NOT NULL,
    content TEXT NOT NULL,
    detail TEXT DEFAULT '',
    timestamp INTEGER NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);

-- 章节-角色映射表（writing.sql 新增）
CREATE TABLE IF NOT EXISTS chapter_cast (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    novel_id TEXT NOT NULL,
    volume INTEGER NOT NULL,
    chapter INTEGER NOT NULL,
    character_name TEXT NOT NULL,
    role TEXT DEFAULT '',
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
    UNIQUE(novel_id, volume, chapter, character_name)
);
```

### 3.2 world_info JSON 结构（修改后维度化）

当前 `novels.world_info` 字段改为按维度分组：

```json
{
  "physics":    [{"title": "...", "summary": "...", "keywords": ["..."]}],
  "faction":    [{"title": "...", "summary": "...", "keywords": ["..."]}],
  "geography":  [{"title": "...", "summary": "...", "keywords": ["..."]}],
  "culture":    [{"title": "...", "summary": "...", "keywords": ["..."]}],
  "items":      [{"title": "...", "summary": "...", "keywords": ["..."]}],
  "rules":      [{"title": "...", "summary": "...", "keywords": ["..."]}],
  "economy":    [{"title": "...", "summary": "...", "keywords": ["..."]}],
  "background": [{"title": "...", "summary": "...", "keywords": ["..."]}]
}
```

---

## 四 · API 端点清单

### 4.1 亚文化维度 CRUD

```
POST   /api/packages/{package_id}/dimensions           — 创建维度
PUT    /api/packages/{package_id}/dimensions/{dim_id}   — 更新维度
DELETE /api/packages/{package_id}/dimensions/{dim_id}   — 删除维度
GET    /api/packages/{package_id}/dimensions            — 列维度
```

### 4.2 文档编辑（补齐当前只读缺）

```
PATCH  /api/packages/{id}/docs/{doc_id}                — 更新文档内容/分类/触发词
```

### 4.3 映射预览

```
GET    /api/packages/{id}/preview                       — 亚文化映射预览（展示将映射到novel的taboos/chars/world_info/etc）
```

### 4.4 大纲

```
POST   /api/writing/{novel_id}/outline/generate         — 单独生成大纲
GET    /api/writing/{novel_id}/outline                  — 获取大纲
PUT    /api/writing/{novel_id}/outline                  — 保存/更新大纲
```

### 4.5 分卷骨架

```
POST   /api/writing/{novel_id}/volume/{vol_num}/generate  — 分卷骨架 AI 生成
GET    /api/writing/{novel_id}/volume/{vol_num}            — 获取分卷骨架
PUT    /api/writing/{novel_id}/volume/{vol_num}            — 保存分卷骨架
POST   /api/writing/{novel_id}/volume/{vol_num}/cast-assign — 章节-角色映射
POST   /api/writing/{novel_id}/volume/{vol_num}/foreshadows/generate — 分卷伏笔 AI 生成
```

### 4.6 角色弧光

```
GET    /api/writing/{novel_id}/arcs                     — 列弧光
POST   /api/writing/{novel_id}/arcs                     — 创建弧光
PUT    /api/writing/{novel_id}/arcs/{arc_id}            — 更新弧光
DELETE /api/writing/{novel_id}/arcs/{arc_id}            — 删除弧光
```

### 4.7 角色动线

```
GET    /api/writing/{novel_id}/trails                   — 列动线（可按卷/角色过滤）
POST   /api/writing/{novel_id}/trails                   — 创建动线
PUT    /api/writing/{novel_id}/trails/{trail_id}        — 更新动线
DELETE /api/writing/{novel_id}/trails/{trail_id}        — 删除动线
```

### 4.8 章节细化

```
POST   /api/writing/{novel_id}/chapter/{ch_num}/plan    — 存储 8 维模板
GET    /api/writing/{novel_id}/chapter/{ch_num}/plan    — 获取 8 维模板
```

### 4.9 全局搜索

```
GET    /api/writing/{novel_id}/search?q=keyword          — 全文搜索（文档+章节+规划）
```

### 4.10 一致性检查

```
POST   /api/writing/{novel_id}/consistency-check         — 跨阶段数据一致性检查
```

---

## 五 · 路由重构

### 5.1 新路由体系

```
/                              → HomeView（创建 Novel + 统计总览）
/import                        → ImportView
/settings                      → SettingsView
/packages/:id                  → PackageDetailView（含维度管理 Tab）
/packages/:id/docs/:docId      → DocViewerView（含编辑模式）
/packages/:id/graph            → GraphView

/writing/:novelId              → 写作工作台（默认跳转总纲）
/writing/:novelId/outline      → OutlineDesign（总纲设计，替代旧 PlotDesign 单页）
/writing/:novelId/overview     → DesignOverview（世界观维度映射 + 公理 + 角色池）
/writing/:novelId/volume/:n    → VolumeDesign（分卷骨架 + 故事线 + 伏笔）
/writing/:novelId/volume/:n/cast → CastAssign（角色分配）
/writing/:novelId/cast         → CastView（角色关系全览 + 弧光编辑）
/writing/:novelId/foreshadows  → ForeshadowView（伏笔追踪全览）
/writing/:novelId/trails       → CharacterTrailView（角色动线）
/writing/:novelId/chapter/:n   → ChapterWrite（章节写作）
/writing/:novelId/chapter/:n/plan → ChapterPlan（章节细化 8 维）
/writing/:novelId/audit        → GlobalAuditView（全局审计）
```

### 5.2 移除的旧路由

| 旧路由 | 处理 |
|--------|------|
| `/writing/novels` | 功能合并到 HomeView |
| `/writing/design/:novelId` | 拆分到 OutlineDesign + VolumeDesign |
| `/writing/chapter/:novelId` | 改为 `/writing/:novelId/chapter/:n` |
| `/writing/pipeline` | 合并到 BottomBar |
| `/writing/packages` | 合并到 `/packages/:id`（去 `/writing/` 前缀） |
| `/writing/:novelId/chapter/:chapterNum` | 保留但作为阅读模式 / 重定向 |

---

## 六 · 文件变更清单

### 6.1 新增文件

| 文件 | 用途 |
|------|------|
| `shuxia/backend/subculture/routers/dimensions.py` | 维度 CRUD 路由 |
| `shuxia/backend/engine/graph/persistence.py` | 大纲/故事线/伏笔/角色关系持久化函数 |
| `shuxia/frontend/src/layouts/WorkbenchLayout.vue` | IDE 四区域布局壳（TopBar+Sidebar+Main+BottomBar） |
| `shuxia/frontend/src/components/layout/TopBar.vue` | 统一顶栏（项目选择器+面包屑+搜索+命令面板） |
| `shuxia/frontend/src/components/layout/SidebarTree.vue` | 目录树导航 |
| `shuxia/frontend/src/components/layout/BottomBar.vue` | 底栏（管线状态+日志终端） |
| `shuxia/frontend/src/views/writing/OutlineDesign.vue` | 总纲设计视图 |
| `shuxia/frontend/src/views/writing/VolumeDesign.vue` | 分卷骨架视图 |
| `shuxia/frontend/src/views/writing/CastAssign.vue` | 分卷角色分配视图 |
| `shuxia/frontend/src/views/writing/ChapterPlan.vue` | 章节 8 维细化视图 |
| `shuxia/frontend/src/views/writing/CharacterTrailView.vue` | 角色动线视图 |
| `shuxia/frontend/src/components/writing/ArcEditor.vue` | 弧光编辑器组件 |
| `shuxia/frontend/src/components/writing/TrailTimeline.vue` | 动线时间轴组件 |
| `shuxia/frontend/src/components/writing/OutlineTree.vue` | 大纲可编辑树组件 |

### 6.2 修改文件

| 文件 | 变更 |
|------|------|
| `backend/main.py` | 引入 dimensions_router + 预览/搜索路由 |
| `backend/infrastructure/persistence/schema/subculture.sql` | 新增 dimensions 表 |
| `backend/infrastructure/persistence/schema/writing.sql` | 新增 arcs/trails/chat_logs/chapter_cast 表 |
| `backend/subculture/models/schemas.py` | 新增 DimensionCreate/Update |
| `backend/subculture/routers/packages.py` | 引入 dimensions_router |
| `backend/subculture/routers/documents.py` | 新增 PATCH 编辑端点 |
| `backend/engine/graph/subculture_importer.py` | `_extract_world_info` 维度化分组；角色解析增强 |
| `backend/engine/graph/plot_design_graph.py` | stream 完成后持久化到 DB；分步 API 支持 |
| `backend/interfaces/api/v1/writing.py` | 新增大纲/弧光/动线/搜索/一致性检查路由 |
| `frontend/src/router/index.ts` | 路由重构（新增+移除旧路由） |
| `frontend/src/api/writing.ts` | 新增 API 调用函数 |
| `frontend/src/api/client.ts` | 确认 API base path |
| `frontend/src/App.vue` | 引入 WorkbenchLayout |
| `frontend/src/views/HomeView.vue` | 重做：NovelManage 列表合并入；侧边栏统计移入 TopBar |
| `frontend/src/views/ImportView.vue` | 保持，微调 |
| `frontend/src/views/PackageDetailView.vue` | 增加维度管理 Tab |
| `frontend/src/views/DocViewerView.vue` | 增加编辑模式 |
| `frontend/src/views/writing/NovelManage.vue` | 创建弹窗 + 亚文化选择 + 映射预览 |
| `frontend/src/views/writing/CastView.vue` | 增加弧光编辑 Tab + 关系图 |
| `frontend/src/views/writing/ForeshadowView.vue` | 增加布设/触发/回收操作 |
| `frontend/src/views/writing/DesignOverview.vue` | 增加维度映射 Tab |
| `frontend/src/views/writing/PlotDesign.vue` | 保留作为总纲自动生成入口 |
| `frontend/src/views/writing/ChapterWrite.vue` | 保持，微调路由参数 |
| `frontend/src/views/writing/GlobalAuditView.vue` | 保持 |
| `frontend/src/views/writing/PipelineStatus.vue` | 合并到 BottomBar |
| `frontend/src/views/writing/PackageStructure.vue` | 移动路由前缀 |
| `frontend/src/components/workbench/ChatLog.vue` | DB 读取 + 增量加载 |
| `frontend/src/components/shared/InlineEditor.vue` | 增强（Markdown 编辑支持） |
| `frontend/src/stores/writing.ts` | 增加目录树状态 + 当前 novel/volume/chapter 上下文 |

---

## 七 · 实施 Phase

### Phase 1 — 底座（数据模型 + 布局壳）

```
□ 1.1 DDL 新增：dimensions / character_arcs / character_trails / chat_logs / chapter_cast
□ 1.2 维度 CRUD 后端（dimensions.py + models/schemas.py）
□ 1.3 文档编辑 PATCH 端点（documents.py）
□ 1.4 映射预览 API（packages.py）
□ 1.5 WorkbenchLayout + TopBar + SidebarTree + BottomBar 壳
□ 1.6 路由重构（新增+移除旧路由）
□ 1.7 HomeView 重做：NovelManage 合并入
□ 1.8 全模块按钮响应排查修复
```

### Phase 2 — 亚文化→小说映射链路

```
□ 2.1 subculture_importer world_info 维度化分组
□ 2.2 角色解析增强（allowed_methods / forbidden_methods）
□ 2.3 小说创建弹窗：亚文化选择 + 映射预览
□ 2.4 PackageDetailView 维度管理 Tab
□ 2.5 DocViewerView 编辑模式
□ 2.6 DesignOverview 维度映射 Tab
```

### Phase 3 — 剧情编排

```
□ 3.1 大纲生成/获取/保存 API（outline CRUD）
□ 3.2 分卷骨架生成 API（volume/generate）
□ 3.3 章节-角色映射 API（cast-assign）
□ 3.4 分卷伏笔生成 API（foreshadows/generate）
□ 3.5 大纲持久化（plot_design_graph stream 完成后落库）
□ 3.6 OutlineDesign 视图（总纲设计）
□ 3.7 VolumeDesign 视图（分卷骨架 + 故事线 + 伏笔）
□ 3.8 CastAssign 视图（分卷角色分配）
```

### Phase 4 — 角色弧光 + 动线

```
□ 4.1 弧光 CRUD 后端（arcs API）
□ 4.2 动线 CRUD 后端（trails API）
□ 4.3 CastView 弧光编辑 Tab
□ 4.4 CharacterTrailView（动线可视化）
□ 4.5 ArcEditor + TrailTimeline 组件
□ 4.6 ChatLog 持久化（chat_logs 表 + 写入/读取）
```

### Phase 5 — 收尾

```
□ 5.1 章节 8 维细化 API + ChapterPlan 视图
□ 5.2 全局搜索 API + 前端
□ 5.3 一致性检查 API
□ 5.4 命令面板 (Ctrl+K)
□ 5.5 旧 UI 清理（移除重复 stats-bar / 侧边栏冗余 / 旧路由残留）
□ 5.6 错误反馈统一接入 recordIncident()
□ 5.7 后端测试 + 前端 E2E
□ 5.8 typecheck / lint 通过
```

---

## 八 · 测试计划

### 8.1 后端测试

- `test_dimensions_crud.py`：维度增删改查全生命周期
- `test_character_arcs_crud.py`：弧光 CRUD
- `test_character_trails_crud.py`：动线 CRUD
- `test_document_patch.py`：文档编辑
- `test_mapping_preview.py`：映射预览
- `test_subculture_importer_dimensions.py`：world_info 维度化分组
- `test_plot_design_persistence.py`：stream 完成后数据落库
- `test_consistency_check.py`：跨阶段一致性检查

### 8.2 前端 E2E

- 从零创建 Novel → 预览映射 → 确认 → 总纲设计 → 分卷骨架 → 角色分配 → 弧光设定 → 伏笔播种 → 章节细化 → 写作 全流程
- 各视图按钮点击响应测试（Playwright 遍历）

---

## 九 · 门禁检查清单

- [ ] TopBar 在所有页面统一显示
- [ ] 目录树节点与路由一一对应
- [ ] 亚文化维度可增删改查
- [ ] 亚文化包文档可编辑并持久化
- [ ] 创建 Novel 时映射预览可展开
- [ ] 总纲→分卷→分章→角色→弧光→伏笔→动线 七步可逐步操作
- [ ] 角色可指派到章节
- [ ] 伏笔可布设/触发/回收
- [ ] 章节 8 维模板可编辑
- [ ] 角色动线可视化
- [ ] ChatLog 持久化 + 可回看
- [ ] Ctrl+K 命令面板可用
- [ ] Ctrl+Shift+F 全局搜索可用
- [ ] 旧 UI 无残留引用
- [ ] `npm run typecheck` 通过
- [ ] 后端新增端点有测试覆盖

---

## 十 · 风险与规则

1. **DOC FIRST** — 功能变更前先更新设计文档
2. **改动要小** — 每个 PR 聚焦一个 Phase 的子任务
3. **不做直接数据库操作** — 所有数据变更通过 API → Service → DB
4. **验证门禁** — 每个 Phase 完成后跑 pytest + 冒烟测试
5. **维度 key 不可变** — 创建后只可改 label
6. **ChatLog 增量加载** — 长会话需分页
7. **不胡编路径和配置** — 所有路径以实际文件系统为准
