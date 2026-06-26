# 架构总览 (architecture)

> 版本: v0.9 | 日期: 2026-06-26
> 覆盖: 前端架构 / 后端 DDD 分层 / 跨层数据流
> 关联变更: `docs/specs/changes/06-26-subculture-ux-refactor/`（D1-D9 决策）

---

## 1. 后端 DDD 分层（已有，本节仅索引）

详细分层与依赖关系见 [`docs/CODEMAPS/backend-overview.md`](CODEMAPS/backend-overview.md)：

```
backend/
├── interfaces/api/v1/        ← 接口层（路由 + 协议转换，不写业务）
├── subculture/routers/       ← 亚文化域路由（领域内聚）
├── subculture/services/      ← 领域服务（业务逻辑）
├── engine/graph/             ← LangGraph 写作引擎
├── infrastructure/ai/        ← LLM Provider + CPMS
└── infrastructure/persistence/ ← SQLite DDL + 迁移
```

DDD 铁律：接口层只做协议转换，不写业务；领域服务不依赖接口层；基础设施层不反向依赖上层。

## 2. 前端架构（已有）

详细组件树、路由表、Pinia Store 见 [`docs/CODEMAPS/frontend-overview.md`](CODEMAPS/frontend-overview.md)。

## 3. 亚文化库三栏架构（v0.9 NEW）

> 来源：`docs/specs/changes/06-26-subculture-ux-refactor/design.md` D4/D5/D7/D8/D9
> 实现 Phase：P3-P6 已完成

亚文化库从旧的 5-Tab 切换形态重构为 Swiss Modernism 网格三栏同屏，全链路携带 `source_doc_file` 实现条目 ↔ 原文双向回溯，reparse 同步事务保证无孤儿，import 串行触发 extract 消除四步割裂。

### 3.1 CSS Grid Swiss 三栏布局（D4）

**视图**：`frontend/src/views/subculture/SubcultureLibrary.vue`

**布局规范**：原生 CSS Grid `grid-template-columns: 2fr 6fr 4fr`，对应 Swiss 12 列网格的 2+6+4 分配。

```css
.swiss-layout {
  display: grid;
  grid-template-columns: 2fr 6fr 4fr;
  grid-template-rows: 60px 1fr;
  grid-template-areas:
    "header header header"
    "left   center right";
  gap: 1px;
  background: var(--shuxia-border);  /* 1px 分隔线 */
  height: calc(100vh - 60px);
}
```

| 区域 | grid-area | 占比 | 内容 |
|------|-----------|------|------|
| 顶栏 | header | 全宽 60px | SHUXIA / 亚文化工作区 + 包选择器 + 导入新包 CTA |
| 左栏 | left | 2fr | 包/分类树（包节点 → 5 类型分类子节点，每节点带计数）|
| 中栏 | center | 6fr | entry 列表 + 实时搜索 + 多选复选框 + D6 浮动批量栏 |
| 右栏 | right | 4fr | entry 详情 + 嵌入 ParseDiffPanel + 编辑/查看原文/删除按钮组 |

**主题变量**：紫色 `#7C3AED` 主调 + 橙 `#F97316` CTA + Fira Code 等宽字体。

**为什么选 CSS Grid 而非 Flex/n-grid**：原生 CSS Grid 性能最优、控制最精确（gap:1px + 背景 border 形成 1px 分隔线），Naive UI `n-grid` 抽象层控制粒度不够。

**D6 浮动批量栏**：固定在 `.swiss-center` 底部（`position: sticky; bottom: 0;`），`selectedIds.length > 0` 时滑入（`translateY(0)`，transition 200ms ease-out），隐藏时 `translateY(100%)`。操作含删除（n-popconfirm）/ 导出（下载 JSON）/ 移动分类（n-select 下拉）。列表保持滚动位置不跳动。

### 3.2 ParseDiffPanel 左右分栏架构（D5）

**组件**：`frontend/src/views/subculture/components/ParseDiffPanel.vue`（NEW，487 行）

**复用点**：
- `PackageDetailView.vue` 解析对比 Tab（spec parse-diff-view）
- `SubcultureLibrary.vue` 右栏详情子面板（spec subculture-library-browse scenario 7）

**分栏**：左右各占 1fr，左标题"原文 (Raw Markdown)"，右标题"解析后字段"。

**API 双轨制**：
- 切换文档（`n-select`）→ 重新拉两侧
- 左侧：`GET /api/v1/subculture/entries/{entry_id}/source` → `raw_markdown`
- 右侧：`GET /api/v1/subculture/entries/{entry_id}/diff` → `parsed` + `referenced_count`

**watch entryId**：父组件切换 entry 时，ParseDiffPanel 自动重新拉取两侧数据。

**双向跳转**：
- entry → file：emit `navigate-to-file`，父组件 `window.open` 新 tab 打开 `DocViewer`
- file → entry：右侧 `referenced_count > 0` 时显示"该文档已贡献到 N 个库条目 →"链接，点击跳 `/subculture-library?source_doc_file={file}`

**空态**：原文空 → "该文档无 raw markdown 内容"；字段空 → "未解析" 灰色占位。

### 3.3 URL query 状态管理（D8）

**store**：`frontend/src/stores/subcultureLibrary.ts`（NEW，composable 形式）

**机制**：用 `useRoute` + `useRouter` 双向同步 URL query，`router.replace` 避免污染 history。

```
URL: /subculture-library?package=pkg-001&entry=item-abc&tab=list&source_doc_file=glossary.md
       ↑               ↑             ↑           ↑          ↑
       selectedPackageId  selectedEntryId  selectedTab  sourceDocFileFilter
```

| 状态 | URL query 键 | 设置器 |
|------|------------|--------|
| 当前包 ID | `package` | `setPackage(pkgId)` |
| 当前条目 ID | `entry` | `setEntry(entryId)` |
| 当前 Tab | `tab`（默认 `list`） | `setTab(tab)` |
| 原文文件筛选 | `source_doc_file` | `setSourceDocFile(file)` |

**为什么选 query string 而非 Pinia 持久化**：URL 可分享、可刷新恢复、无需 localStorage 层；spec L1-050 scenario 6 和 L4-201 scenario 11 明确要求 URL 反映状态。

**反向跳转入口**：`DocViewer` 中"已被 N 个条目引用"徽标 → `?source_doc_file={file}` 预筛选该 file 对应条目。

### 3.4 n-drawer 移动端降级（D9）

**断点**：`@media (max-width: 1023px)`（与 spec 一致；非 768px）

**降级策略**：中栏（列表）始终全屏显示，左/右栏改由 n-drawer 承载，优先级 列表 > 详情 > 树。

```css
@media (max-width: 1023px) {
  .swiss-layout {
    grid-template-columns: 1fr;
    grid-template-areas:
      "header"
      "center";
  }
  .swiss-left  { display: none; }  /* 改由 n-drawer 承载 */
  .swiss-right { display: none; }
  .menu-button { display: inline-flex; }  /* 顶栏汉堡按钮显示 */
}
```

**触发**：
- 顶栏汉堡按钮 → 左 drawer（包/分类树）
- 中栏点击条目 → 右 drawer（entry 详情）

**为什么选 n-drawer 而非响应式 grid**：三栏在 768px 下挤压严重，中栏列表不可用；n-drawer 保留三栏能力，Naive UI 内置。

### 3.5 导入串行流程（D7）

**视图**：`frontend/src/views/ImportView.vue::doImport` / `doFolderImport`

**串行三步**：

```
1. POST /api/packages/import/zip → 拿到 pkgId
2. extractFromPackage({ package_id: pkgId })  ← 前端串行 await
3. router.push('/subculture-library?package=' + pkgId)
```

**为什么前端串行而非后端合并**：后端 import 接口自动调 extract 会让 import 接口职责模糊，extract 失败导致 import 回滚难。前端串行职责清晰，extract 失败可回退到 `/packages/{id}`。

**失败回退矩阵**（spec import-extract-merge scenario 4-6）：

| 失败点 | 行为 |
|--------|------|
| import 失败 | 不调 extract，显示错误详情（n-collapse）+ 重试按钮 |
| extract 5xx/超时 | `router.push('/packages/' + pkgId)` + toast.warning |
| extract `created_count=0`（幂等） | 仍跳库 + toast "库中已有该包的条目" |

**PackageDetailView 兜底**（spec scenario 7-9）：顶部"提取到库"按钮调用 `extractToLibrary`，兼容老包与重试场景。

### 3.6 Reparse 同步事务（D3）

**handler**：`subculture/routers/packages.py::api_reparse_package`

**事务边界**：

```
async with get_db() as db:
    await db.execute("BEGIN")
    try:
        # 1. UPDATE documents.category（计数 updated_docs）
        # 2. sync_library_on_reparse(db, package_id):
        #    - DELETE FROM subculture_library WHERE source_package_id=? AND source_doc_file IS NOT NULL
        #      （仅删 extract 产生条目，保留手工条目 source_doc_file IS NULL）
        #    - 调 extract_library_inner 重建
        #    - 返回 {deleted_items, created_items}
        await db.execute("COMMIT")
    except Exception:
        await db.execute("ROLLBACK")
        raise HTTPException(500, "reparse 同步事务失败")
```

**为什么全删全建而非软删 + 增量 diff**：spec L1-051 Open Question 已确认全删全建；用 `source_doc_file IS NOT NULL`（D1 新增字段）作为 extract 条目标记比 name 模式匹配更可靠（手工条目不会有 source_doc_file）。

**三计数响应**：`updated_docs` / `deleted_items` / `created_items`，原 `reclassified` / `total` 保留以兼容旧前端。

**事务外操作**（非关键路径）：manifest.yaml 更新 + ChromaDB add_documents。

### 3.7 数据流总览

```
[ImportView.vue]
   │ POST /api/packages/import/zip
   ↓
[packages router] → SQLite: packages + documents
   │
   │ POST /api/v1/subculture/extract/{pkgId}  ← 前端串行（D7）
   ↓
[extract_library_by_path]
   │ → library_sync_service.extract_library_inner(db, pkg_id)
   │     ├─ 读 documents（含 file 字段）
   │     ├─ 按分类聚合 → 双层存储（D2）：
   │     │    表级 source_doc_file = docs[0].file
   │     │    entry 级 entries[].source_doc_file = 各 doc.file
   │     └─ INSERT subculture_library
   ↓
[router.push('/subculture-library?package=pkg-001')]
   │
   ↓
[SubcultureLibrary.vue 三栏]
   │ 左栏树 → 中栏列表 → 右栏详情
   │
   │ 用户点击"查看原文" → 新 tab: /packages/{id}/docs/{file}
   ↓
[DocViewer.vue] ← 显示原文 + "已被 N 个条目引用"徽标
   │
   │ 用户点击徽标 → /subculture-library?source_doc_file={file}
   ↓
[SubcultureLibrary.vue] ← 预筛选该 file 对应条目（D8）

[api_reparse_package 同步事务 D3]
   │ BEGIN
   │ UPDATE documents.category
   │ DELETE subculture_library WHERE source_doc_file IS NOT NULL
   │ library_sync_service.extract_library_inner(...)
   │ COMMIT / ROLLBACK
   ↓
返回 {updated_docs, deleted_items, created_items}
```

## 4. 跨层依赖约束

| 层 | 可依赖 | 不可依赖 |
|----|--------|---------|
| interfaces/api/v1 | subculture/services, subculture/routers, database | engine, infrastructure/ai |
| subculture/routers | subculture/services, database | interfaces/api/v1, engine |
| subculture/services | database, infrastructure/persistence | interfaces/api/v1, subculture/routers |
| engine | subculture/services（只读） | interfaces/api/v1 |

**v0.9 新增模块依赖**：
- `interfaces/api/v1/subculture.py` → `subculture/services/library_sync_service.py`（D3 重构，避免路由层承担业务）
- `subculture/routers/packages.py` → `subculture/services/library_sync_service.py`（D3 同步事务）
- 单向依赖：`library_sync_service` 不依赖 routers，避免循环 import

## 5. 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-26 | v0.9 | 初始创建：新增"亚文化库三栏架构"小节，覆盖 D4 CSS Grid 2fr/6fr/4fr 布局、D5 ParseDiffPanel 左右分栏、D8 URL query 状态管理、D9 n-drawer 移动端降级、D7 导入串行流程、D3 reparse 同步事务、跨层数据流总览 |
