# 全栈开发工作流计划 v1.0

> 目标：打通 shuxia 从"亚文化包管理→小说创建→剧情编排→章节写作"的完整链路
> 核心原则：IDE 风格 UI（参考 Trae/Codex）+ skill-novel-engine P0-P4 螺旋门禁指导
> 预计工期：6-8 轮迭代

---

## 一、当前状态诊断

基于 6 个 agent 的深度代码分析：

| 模块 | 当前状态 | 致命缺陷 |
|------|---------|---------|
| 亚文化导入 | ✅ 支持 ZIP/文件夹导入 + 自动分类 | ❌ 导入后文档完全只读，不能编辑内容/分类/触发词 |
| 小说创建 | ✅ HomeView 3 步表单 + SubcultureWorldImporter 自动提取 | ❌ 创建表单埋在页面底部；❌ 选择亚文化后无预览映射结果 |
| 亚文化→小说映射 | ✅ SubcultureWorldImporter 提取 taboos/style/chars/world/foreshadows | ❌ 映射结果对用户完全不透明（黑箱操作） |
| 剧情编排 | ✅ PlotDesignGraph 7 节点 SSE 流式生成 | ❌ 管线是"一键生成"，无法逐步迭代；❌ 产出完全只读 |
| 大纲/故事线/伏笔 | ✅ AI 生成 + DB 存储 | ❌ 不能增删改、不能手动调整顺序 |
| 角色管理 | ✅ CastView 关系图+卡片 | ⚠️ 已有基础编辑模式，但数据未与骨架联动 |
| 章节写作 | ✅ ChapterWritingGraph 10 节点 | ✅ 相对完整 |
| UI 设计 | ✅ Naive UI 组件 | ❌ 非 IDE 风格；统计重复；导航体验差；多视图功能重叠 |

---

## 二、架构决策

### ADR-100：IDE 风格主布局

采用 Trae/Codex 经典 IDE 四区域布局：

```
┌──────────────────────────────────────────────────────┐
│  TopBar: 项目选择器 + 面包屑 + 全局操作                │
├──────────┬───────────────────┬───────────────────────┤
│ 左侧边栏  │   主内容区         │  右侧面板（可选）       │
│ (240px)  │   (flex-1)       │   (360px)             │
│          │                   │                       │
│ 📁 目录树 │   Tab 标签页       │   AI Chat /           │
│  - 大纲   │   ┌───────────┐   │   审查面板 /           │
│  - 角色   │   │ 编辑器/    │   │   上下文查看器         │
│  - 伏笔   │   │ 阅读器     │   │                       │
│  - 章节   │   │           │   │                       │
│  - 世界观 │   └───────────┘   │                       │
│          │                   │                       │
├──────────┴───────────────────┴───────────────────────┤
│  BottomBar: 输出 / 终端 / 管线状态                     │
└──────────────────────────────────────────────────────┘
```

**理由**：当前左栏（220px）+ 内容区的布局是 IDE 风格的基础，但缺少统一的 TopBar（导致每个视图重复写 stats-bar）、缺少 BottomBar（管线状态散落在各页面）、缺少右侧 AI 面板（ChatLog 只出现在 PlotDesign 页面）。

### ADR-101：目录树式导航（替代当前扁平菜单）

```
左侧边栏目录树（一个 Novel 一棵树）：
  📖 万古余烬
    ├── 📋 总纲
    │   ├── 世界观概览
    │   ├── 宪法公理
    │   └── 角色池
    ├── 📕 卷一：凡人世界
    │   ├── 骨架
    │   ├── 角色 (12人)
    │   ├── 伏笔 (8个)
    │   └── 章节 (28章)
    │       ├── 第1章 世界的不协调感
    │       ├── 第2章 知识库宇宙
    │       └── ...
    ├── 📗 卷二：觉醒
    │   └── ...
    └── 📘 卷三：玄黄
        └── ...
```

**理由**：当前菜单是 URL 路由的扁平映射（`/writing/novels`、`/writing/cast/`等），与创作者的"小说→卷→章→角色"心理模型不匹配。目录树式导航让用户始终知道自己在哪个位置。

### ADR-102：剧情编排改为分步迭代（替代一刀切管线）

当前 PlotDesignGraph 7 个节点一次跑完。改为按 skill-novel-engine P1→P2 指导的分步模式：

```
Step 1: 总纲设计（用户主导 + AI 辅助）
  → 定义卷数/卷标题/卷概要
  → AI 生成候选 → 用户审核/编辑/确认
  
Step 2: 分卷骨架（逐卷操作）
  → 选择目标卷 → AI 生成该卷的部/章骨架
  → 用户调整章节顺序/增删章节/编辑概要
  
Step 3: 角色分配（基于分卷骨架）
  → AI 分析该卷出场角色 → 生成角色列表
  → 用户增删角色/调整角色关系/编辑角色弧光
  
Step 4: 伏笔播种（基于角色+骨架）
  → AI 分析该卷冲突 → 生成伏笔矩阵
  → 用户调整布设/触发/回收节点

Step 5: 章节细化（逐章或批量）
  → 选择章节 → AI 生成 8 维模板
  → 用户编辑每维内容 / 确认
```

**理由**：创作是迭代过程，不是"一键生成"。分步模式让用户在每一步都能干预、修正、确认。

### ADR-103：亚文化映射透明化

创建小说时增加"映射预览"步骤：

```
选择亚文化包
  ↓
解析预览（新步骤）：
  ├── 宪法公理: 7条（点击展开详情）
  ├── 角色: 15人（姓名/身份/标签）
  ├── 物理规则: 12 文档
  ├── 地理信息: 5 文档
  ├── 文化设定: 8 文档
  └── 伏笔种子: 3个
  ↓
确认 → 写入 Novel 表
```

**理由**：当前 `SubcultureWorldImporter.import_to_novel()` 是黑箱操作，用户不知道映射了什么。透明化让用户可以在创建前确认/调整映射内容。

---

## 三、任务拆解

### 第一轮：IDE 风格主布局重构

#### Task 1：统一 TopBar 组件 (25 min)
- **文件**：`frontend/src/components/topbar/TopBar.vue`（新建）
- **内容**：
  - 左侧：项目选择器（`n-select`，默认"万古余烬"）+ 面包屑
  - 中间：当前视图标题
  - 右侧：全局操作（导出/设置/主题）+ 后端状态指示灯
- **改动**：`App.vue` 移除侧边栏的统计区+书籍切换+健康状态指示，改为 TopBar 承载
- **验证**：所有页面统一 TopBar，无需各视图手写 stats-bar

#### Task 2：目录树侧边栏 (30 min)
- **文件**：`frontend/src/components/sidebar/NovelTree.vue`（新建）
- **内容**：基于当前 Novel 数据动态生成目录树
  - 根节点：Novel 名称
  - 一级：总纲 / 卷（按 outline 数据）
  - 二级：骨架 / 角色(计数) / 伏笔(计数) / 章节
  - 三级：章节列表（章号 + 标题）
- **交互**：点击节点 → 跳转对应视图 + 路由参数自动填充 novelId
- **改动**：`App.vue` 侧边栏菜单替换为 NovelTree
- **验证**：目录树节点可展开/折叠，点击跳转正确

#### Task 3：BottomBar 状态栏 (15 min)
- **文件**：`frontend/src/components/bottombar/BottomBar.vue`（新建）
- **内容**：
  - 左侧：管线状态摘要（当前运行节点 / 待处理 / 已完成）
  - 中间：最近一条 AI 消息预览
  - 右侧：字数统计 / 自动保存状态
- **改动**：`App.vue` 底部新增 BottomBar 区域
- **验证**：管线运行时 BottomBar 实时更新

#### Task 4：清理重复 UI 组件 (15 min)
- **操作**：
  - 移除 `StatsTopBar.vue`（被 TopBar 替代）
  - 合并 HomeView 统计卡片到 TopBar
  - 合并 CastView / ForeshadowView / DesignOverview / ChapterWrite 手写的 stats-bar 到 TopBar
- **验证**：无遗漏引用，`npm run typecheck` 通过

#### Task 5：路由重构 — 统一 novelId 获取 (20 min)
- **文件**：`frontend/src/router/index.ts` + `App.vue`
- **内容**：
  - 所有写作相关路由统一加 `/writing/:novelId/` 前缀
  - `navigate()` 函数简化为统一的路由组装
  - 无 novelId 时子菜单灰显
- **验证**：点击菜单不再需要"先选书"心智负担

---

### 第二轮：亚文化维度 CRUD

#### Task 6：亚文化包文档编辑器 (25 min)
- **文件**：`frontend/src/views/writing/PackageStructure.vue`（改造）
- **交互**：
  - 文档分类列表 → 点击分类展开文档列表
  - 点击文档 → 中间区域显示 Markdown 渲染（marked + highlight.js）
  - 双击渲染区 → 切换为 Monaco-lite 或 textarea 编辑模式
  - 保存 → PATCH `backend/interfaces/api/v1/documents.py`（新增更新端点）
- **后端**：新增 `PATCH /api/packages/:id/docs/:docId` 端点
- **验证**：编辑后刷新不丢失；重新验证结果更新

#### Task 7：文档元数据编辑（分类 + 触发词） (15 min)
- **文件**：同上 `PackageStructure.vue`
- **交互**：
  - 每个文档右侧显示分类选择器（9 分类下拉）
  - 触发词标签编辑器（添加/删除标签）
  - 修改后实时保存
- **后端**：`PATCH /api/packages/:id/docs/:docId` 承载分类和触发词更新
- **验证**：修改分类后重新验证 → 该维分数更新

#### Task 8：亚文化包验证结果可操作化 (15 min)
- **文件**：`frontend/src/views/PackageDetailView.vue`
- **交互**：
  - 验证报告中的断裂引用 → 点击跳转到引用源文档
  - 术语违规 → 点击弹出修复对话框（一键替换为 canonical）
  - 低分维度 → 点击展开提示文档列表
- **验证**：验证结果可交互，而非纯展示

---

### 第三轮：小说创建 + 亚文化映射透明化

#### Task 9：HomeView 创建表单提升到顶部 (10 min)
- **文件**：`frontend/src/views/HomeView.vue`
- **改动**：将 3 步创建表单移到欢迎引导之后、统计卡片之前（第一屏可见）
- **验证**：未创建任何 Novel 时表单立即可见

#### Task 10：亚文化映射预览步骤 (25 min)
- **文件**：`frontend/src/views/HomeView.vue`（新增 Step 2.5）
- **交互**：
  - 选择亚文化包后 → Step 2 改为"映射预览"
  - 6 个折叠面板：宪法公理(数量)/角色(列表)/物理规则(文档数)/地理信息(文档数)/文化设定(文档数)/伏笔种子(列表)
  - 每个面板可展开查看详情
- **后端**：新增 `GET /api/packages/:id/preview` 端点（返回 SubcultureWorldImporter 提取的预览数据）
- **验证**：预览数据与实际导入结果一致

#### Task 11：创建后可调整亚文化绑定 (15 min)
- **文件**：`frontend/src/views/SettingsView.vue` 或 `NovelManage.vue`
- **交互**：已创建的 Novel 可"重新导入"亚文化包（已有 reimport 端点）
  - 操作按钮：差分显示（新增/移除/修改的映射项）
  - 确认后执行 reimport
- **验证**：reimport 后 Novel 字段更新

---

### 第四轮：剧情编排 — 总纲设计

#### Task 12：总纲设计视图 (30 min)
- **文件**：`frontend/src/views/writing/OutlineDesign.vue`（新建）
- **路由**：`/writing/:novelId/outline`
- **交互**：
  - 卷列表（可拖拽排序）+ 每卷：标题/概要/章节数
  - "AI 生成总纲"按钮 → 调用 PlotDesignGraph 的 outline_node 单独运行
  - 左侧目录树切换到"总纲"节点
- **后端**：新增 `POST /api/writing/:novelId/outline/generate`（单独运行 outline_node）
- **验证**：卷 CRUD + 排序 + AI 生成

#### Task 13：PlotDesignGraph 节点解耦 (25 min)
- **文件**：`backend/engine/graph/plot_design_graph.py` + `plot_design_nodes.py`
- **改动**：为每个节点增加独立入口函数，支持单独调用
  - `run_outline_only(state)` → 只跑大纲节点
  - `run_outline_to_storyline(state)` → 大纲→故事线
  - `run_storyline_to_foreshadow(state)` → 故事线→伏笔
  - 等等
- **验证**：独立调用节点产出与完整管线一致

---

### 第五轮：剧情编排 — 分卷骨架 + 角色分配

#### Task 14：分卷骨架编辑器 (25 min)
- **文件**：`frontend/src/views/writing/VolumeDesign.vue`（新建）
- **路由**：`/writing/:novelId/volume/:volNum`
- **交互**：
  - 顶部：卷标题 + 卷概要（可编辑）
  - 中部：部/章树形结构（可拖拽、增删）
  - 每章：章号/标题/概要（InlineEditor）
  - "AI 生成本卷骨架"按钮 → 调用 outline_node 指定卷
- **验证**：卷内章节 CRUD + 排序

#### Task 15：基于分卷骨架的角色分配 (25 min)
- **文件**：`frontend/src/views/writing/CastAssign.vue`（新建，或在 CastView 内新 Tab）
- **交互**：
  - 左侧：该卷的章节列表（只读）
  - 中间：角色池（从亚文化包导入的角色 + 手动添加的角色）
  - 拖拽角色到章节 → 标记该角色在本章出场
  - 角色弧光编辑器：定义该角色在本卷的起点→转变→终点
- **后端**：新增 `POST /api/writing/:novelId/volume/:volNum/cast-assign` 存储章节-角色映射
- **验证**：拖拽分配 + 弧光编辑保存

#### Task 16：伏笔播种器 (20 min)
- **文件**：`frontend/src/views/writing/ForeshadowDesign.vue`（新建，或在 ForeshadowView 内新 Tab）
- **交互**：
  - 基于选定卷的骨架 → AI 生成伏笔候选
  - 伏笔卡片：描述/布设章/触发章/回收章/类型
  - 用户审核/修改/确认/删除
  - 确认后伏笔关联到具体章节
- **后端**：`POST /api/writing/:novelId/volume/:volNum/foreshadows/generate`
- **验证**：伏笔 CRUD + 章节关联

---

### 第六轮：章节细化 + 动线规划

#### Task 17：章节 8 维模板编辑器 (25 min)
- **文件**：`frontend/src/views/writing/ChapterPlan.vue`（新建）
- **路由**：`/writing/:novelId/chapter/:chapNum/plan`
- **交互**：8 维表单（章标题/场景描述/本章定位/出场角色/关键事件/伏笔推进/世界观要点/节奏标记）
  - 每维有独立编辑区 + AI 建议按钮
  - 出场角色从分卷角色分配中预填
  - 伏笔推进从伏笔矩阵中预填
- **验证**：8 维编辑 + 保存

#### Task 18：角色在地图上的动线梳理 (25 min)
- **文件**：`frontend/src/views/writing/MovementMap.vue`（新建）
- **路由**：`/writing/:novelId/map`
- **交互**：
  - 左上：地图缩略图（从亚文化包 geography 文档加载，或占位图）
  - 左下：时间轴滑块（章号范围）
  - 右侧：选中角色的动线轨迹
  - 每章一个节点，节点大小=角色重要性，连线=移动方向
  - 可手动拖拽节点位置
- **数据**：从章节规划的"出场角色"和"场景描述"提取位置信息
- **验证**：动线可视化 + 节点可拖拽

#### Task 19：动线数据提取后端 (15 min)
- **文件**：`backend/subculture/services/character_trace_service.py`（新建）
- **功能**：
  - 读取所有章节的 characters_in_scene + scene_description
  - 提取位置关键词（从 geography 文档加载地名列表）
  - 生成角色-章节-位置三元组
- **端点**：`GET /api/writing/:novelId/character-trace`
- **验证**：返回数据与前端的动线图一致

---

### 第七轮：全局审计视图 + 快捷操作

#### Task 20：快捷键 + 命令面板 (20 min)
- **文件**：`frontend/src/composables/useCommandPalette.ts`（新建）
- **交互**：`Ctrl+K` 打开命令面板（Naive UI modal）
  - 搜索命令：跳转视图/执行操作/打开设置
  - 类似 VS Code Command Palette
- **验证**：Ctrl+K → 搜索 → 跳转

#### Task 21：全局搜索（跨文档 + 跨章节） (20 min)
- **文件**：`frontend/src/components/search/GlobalSearch.vue`（新建）
- **交互**：`Ctrl+Shift+F` 打开全局搜索面板
  - 搜索范围：亚文化包文档 + 章节正文 + 章节规划
  - 结果分组展示 + 点击跳转
- **后端**：`GET /api/writing/:novelId/search?q=keyword`（已有搜索端点，需扩展）
- **验证**：搜索结果可点击跳转

#### Task 22：导航和路由收尾 (10 min)
- **操作**：
  - 检查所有新增路由正确注册
  - 检查目录树节点与路由的一一对应
  - 检查 `Ctrl+S` 保存快捷键全局可用
- **验证**：`npm run typecheck` + 手动走通所有路由

---

### 第八轮：数据一致性 + 端到端验证

#### Task 23：跨阶段数据一致性检查 (15 min)
- **内容**：序列化所有阶段产物，检查一致性
  - 总纲卷数 = 目录树卷节点数
  - 每卷章节数 = 骨架定义数
  - 角色出场章节 ⊆ 该角色分配到的章节
  - 伏笔布设/触发/回收章号有效
- **后端**：新增 `POST /api/writing/:novelId/consistency-check`
- **验证**：数据一致性 PASS

#### Task 24：端到端流程测试 (20 min)
- **场景**：从零创建 Novel → 选择亚文化包 → 映射预览 → 确认创建
  → 设计总纲（3 卷）→ 逐卷设计骨架 → 分卷分配角色 → 设定角色弧光
  → 播种伏笔 → 逐章细化 8 维 → 章节写作
- **验证**：全流程无报错，各阶段数据在下一阶段可见

#### Task 25：清理不合理的旧 UI/UX (15 min)
- **操作**：
  - 删除 `HomeView.vue` 中重复的"最近作品"区域（已在 NovelManage 有完整列表）
  - 删除侧边栏统计区（TopBar 承载）
  - 删除各视图手写的 stats-bar（TopBar 承载）
  - 简化 `NovelManage.vue` 为纯列表视图
  - 移除 `PackageStructure.vue` 的 `/writing/` 路由前缀
- **验证**：`npm run typecheck` + 无残留引用

---

## 四、路由表重构

### 新路由体系

```
/                              → HomeView（创建 Novel + 统计总览）
/writing/:novelId              → 写作工作台（默认跳转总纲）
/writing/:novelId/outline      → OutlineDesign（总纲设计）
/writing/:novelId/volume/:n    → VolumeDesign（分卷骨架）
/writing/:novelId/volume/:n/cast → CastAssign（角色分配）
/writing/:novelId/volume/:n/foreshadows → ForeshadowDesign（伏笔播种）
/writing/:novelId/cast         → CastView（角色关系全览）
/writing/:novelId/foreshadows  → ForeshadowView（伏笔追踪全览）
/writing/:novelId/chapter/:n   → ChapterWrite（章节写作）
/writing/:novelId/chapter/:n/plan → ChapterPlan（章节规划 8 维）
/writing/:novelId/map          → MovementMap（角色动线）
/writing/:novelId/audit        → GlobalAuditView（全局审计）
/packages/:id                  → PackageDetailView（亚文化包详情+编辑）
/packages/:id/docs/:docId      → DocViewerView（文档阅读+编辑）
/packages/:id/graph            → GraphView（依赖图）
/import                        → ImportView
/settings                      → SettingsView
```

### 移除的旧路由

- `/writing/novels` → 功能合并到 HomeView 或目录树
- `/writing/design/:novelId` → 功能拆分到 OutlineDesign + VolumeDesign
- `/writing/chapter/:novelId` → 改为 `/writing/:novelId/chapter/:n`
- `/writing/pipeline` → 功能合并到 BottomBar
- `/writing/packages` → 合并到 `/packages/:id`（去掉 `/writing/` 前缀）
- `/writing/:novelId/overview` → 被目录树替代

---

## 五、新增后端端点清单

| 端点 | 用途 | 轮次 |
|------|------|------|
| `PATCH /api/packages/:id/docs/:docId` | 更新文档内容/分类/触发词 | Round 2 |
| `GET /api/packages/:id/preview` | 亚文化映射预览 | Round 3 |
| `POST /api/writing/:novelId/outline/generate` | 单独运行 outline_node | Round 4 |
| `POST /api/writing/:novelId/volume/:n/generate` | 分卷骨架 AI 生成 | Round 5 |
| `POST /api/writing/:novelId/volume/:n/cast-assign` | 存储章节-角色映射 | Round 5 |
| `POST /api/writing/:novelId/volume/:n/foreshadows/generate` | 分卷伏笔 AI 生成 | Round 5 |
| `POST /api/writing/:novelId/chapter/:n/plan` | 存储 8 维模板 | Round 6 |
| `GET /api/writing/:novelId/character-trace` | 角色动线数据 | Round 6 |
| `POST /api/writing/:novelId/consistency-check` | 跨阶段数据一致性检查 | Round 8 |

---

## 六、门禁检查清单

- [ ] TopBar 在所有页面统一显示
- [ ] 目录树节点与路由一一对应
- [ ] 亚文化包文档可编辑并持久化
- [ ] 创建 Novel 时映射预览可展开
- [ ] 总纲→分卷→分章→角色→伏笔→细化 六步可逐步操作
- [ ] 角色可拖拽分配到章节
- [ ] 伏笔可布设/触发/回收
- [ ] 8 维模板可编辑
- [ ] 角色动线可视化
- [ ] `Ctrl+K` 命令面板可用
- [ ] `Ctrl+Shift+F` 全局搜索可用
- [ ] 旧 UI 无残留引用
- [ ] `npm run typecheck` 通过
- [ ] 后端新增端点有测试
