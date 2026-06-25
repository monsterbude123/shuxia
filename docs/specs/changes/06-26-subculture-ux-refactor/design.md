# Design: 06-26-subculture-ux-refactor

> 创建日期: 2026-06-26
> 状态: draft → review → approved
> 来源 Proposal: proposal.md（已 approved）
> 来源 Specs:
> - L1-050 subculture-source-tracing (NEW, 6 scenarios)
> - L4-200 parse-diff-view (NEW, 7 scenarios)
> - L1-051 reparse-library-sync (MODIFIED, 7 scenarios)
> - L4-201 subculture-library-browse (MODIFIED, 11 scenarios)
> - L3-150 import-extract-merge (MODIFIED, 9 scenarios)

## 0. 设计目标

将亚文化库从"上传 → 包详情 → 库"三页割裂、解析黑盒、孤儿条目累积的旧形态，重构为 **Swiss Modernism 网格三栏同屏**：左栏包/分类树 / 中栏条目列表 / 右栏详情与解析对比，全链路携带 `source_doc_file` 实现条目 ↔ 原文双向回溯，reparse 同步事务保证无孤儿，import 串行触发 extract 消除四步割裂。

设计决策覆盖：schema 演进、双层存储、reparse 同步事务、CSS Grid 三栏、ParseDiffPanel 复用组件、批量操作浮动栏、导入串行流程、URL 状态、移动端降级共 9 项。

---

## 1. 编号决策（D1–D9）

### D1. subculture_library 增加 source_doc_file 字段

**问题**：当前 `subculture_library` 表（schema 行 80-90）只有 `source_package_id`，无 `source_doc_file`，无法回溯原文（spec L1-050 scenario 1）。

**方案对比**：

| 方案 | 描述 | 优点 | 缺点 | 评估 |
|------|------|------|------|------|
| A | 新建 `subculture_entry_source(entry_id, file)` 关联表 | 3NF 规范化；支持一 entry 多 file | 每次查询需 JOIN；entry 与 file 实际是 1:1（按分类聚合后首文件） | ✗ 过度规范化 |
| **B** | **ALTER TABLE ADD COLUMN source_doc_file TEXT** | **简洁；参照 `_migrate_chapters_plan_data` 范式；与现有 source_package_id 同列** | **不能存多 file** | **✓ 选中** |
| C | 新增 `source_meta TEXT` JSON 字段存所有元数据 | 灵活可扩展 | 查询难；与现有 `content JSON` 形成两层 JSON 难维护 | ✗ 反模式 |

**决策**：方案 B。理由：(1) 与现有 `source_package_id` 同列设计一致；(2) spec L1-050 Open Question 已确认"按分类聚合后取首文件"足够覆盖双向跳转场景；(3) 参照 `backend/database.py::_migrate_chapters_plan_data`（PRAGMA table_info → ALTER TABLE ADD COLUMN）的幂等范式，迁移成本最低。

**历史条目处理**：留 NULL，不回填。spec L1-050 scenario 2 明确要求 NULL 容忍，前端隐藏"查看原文"按钮即可。

**迁移函数签名**：

```python
async def _migrate_subculture_library_source_doc(db):
    """为 subculture_library 添加 source_doc_file 列（D1）。
    历史条目保持 NULL，不回填。"""
    cursor = await db.execute("PRAGMA table_info(subculture_library)")
    cols = {row[1] for row in await cursor.fetchall()}
    if "source_doc_file" not in cols:
        await db.execute(
            "ALTER TABLE subculture_library ADD COLUMN source_doc_file TEXT"
        )
```

挂载点：`backend/database.py::init_db` 中，紧跟 `_migrate_chapters_plan_data(db)` 之后调用。

---

### D2. 双层存储策略（表级 + entry 级）

**问题**：spec L1-050 scenario 1 要求 `content.entries[]` 每项含 `source_doc_file`；spec L1-050 scenario 4 又要求条目级"查看原文"跳转。一层存储无法同时满足"列表展示用首文件"与"entry 级跳转到具体文件"两个场景。

**方案对比**：

| 方案 | 描述 | 优点 | 缺点 | 评估 |
|------|------|------|------|------|
| A | 仅表级 source_doc_file | 一字段一意；列表展示简单 | entry 级无法跳转到具体文件（spec L1-050 scenario 1 FAIL） | ✗ 不满足 spec |
| **B** | **双层：表级 source_doc_file（首文件） + entry 级 `entries[].source_doc_file`（具体文件）** | **列表展示用首文件；解析对比 Tab 跳转用 entry 级 file** | **存储冗余（同一文件名可能多处出现）** | **✓ 选中** |
| C | 仅 entry 级 source_doc_file | 严格规范化 | 列表展示需 GROUP BY/聚合，性能差；表级字段缺失 | ✗ 性能差 |

**决策**：方案 B。表级 `source_doc_file` = 该亚文化条目解析时的"首文件"（按 `documents.file` 字典序第一个），用于库列表"查看原文"快速入口；entry 级 `source_doc_file` = 每条 entry 来自的具体文件，用于解析对比 Tab 的双向跳转（spec parse-diff-view scenario 5）。

**实现要点**（修改 `extract_library`，subculture.py:278-285）：

```python
# 当前 entry 仅 {key, value, tags, examples} — 丢弃了 file
entry: dict[str, Any] = {
    "key": d["title"],
    "value": d["description"] or d["content"][:200],
    "tags": d["load_triggers"],
    "examples": [],
    "source_doc_file": d["file"],  # 新增
}
```

表级 `source_doc_file` 取 `docs[0]["file"]`（已 ORDER BY file）。

---

### D3. reparse 同步事务 + 全删全建

**问题**：`backend/subculture/routers/packages.py:147-212` 的 `api_reparse_package` 只 UPDATE `documents.category` + manifest + ChromaDB，**完全不碰 subculture_library**。reparse 后旧条目（name 含旧 category）成孤儿，新条目并存（spec L1-051 scenario 1）。

**方案对比**：

| 方案 | 描述 | 优点 | 缺点 | 评估 |
|------|------|------|------|------|
| A | 软删 + 增量 diff 重建（只删变化 category 对应条目） | 保留用户对自动条目的手动编辑 | 复杂；需 `last_extracted_at` 或 hash 字段；spec L1-051 Open Question 已确认"全删全建" | ✗ 过度复杂 |
| **B** | **同步事务 + 全删全建**（仅删 `source_doc_file IS NOT NULL` 的 extract 产生条目，保留手工条目） | **简单；幂等；spec L1-051 scenario 3 直接满足** | **丢失用户对自动条目的手动编辑** | **✓ 选中** |
| C | 异步队列（Celery/RQ） | 不阻塞请求 | 用户等待体验差；引入新依赖；违反"不造轮子" | ✗ 违反规则 |

**决策**：方案 B。spec L1-051 scenario 6 明确"仅由 extract 流程产生的条目参与重建，用户手动新建条目（source_package_id 为空）保留"——用 `source_doc_file IS NOT NULL`（D1 新增字段）作为 extract 条目的标记，比 name 模式匹配更可靠（手工条目不会有 source_doc_file）。

**事务边界**（修改 api_reparse_package）：

```python
async with get_db() as db:
    await db.execute("BEGIN")
    try:
        # 1. UPDATE documents.category（原逻辑）
        for fname, cat in doc_upserts:
            cursor = await db.execute(
                "UPDATE documents SET category = ? WHERE package_id = ? AND file = ?",
                (cat, package_id, fname))
            if cursor.rowcount > 0:
                updated_docs += 1

        # 2. 删除该包 extract 产生的旧条目
        cursor = await db.execute(
            "DELETE FROM subculture_library "
            "WHERE source_package_id = ? AND source_doc_file IS NOT NULL",
            (package_id,))
        deleted_items = cursor.rowcount

        # 3. 重跑 extract_library 内核（提取为内部函数 _extract_library_inner）
        created_items = await _extract_library_inner(db, package_id)

        await db.execute("COMMIT")
    except Exception:
        await db.execute("ROLLBACK")
        raise
```

**三计数响应**（spec L1-051 scenario 5）：`updated_docs` / `deleted_items` / `created_items`，原 `reclassified` / `total` 保留以兼容旧前端。

**重构**：将 `extract_library` 的内核逻辑下沉为 `library_sync_service.extract_library_inner(db, package_id)`，供 `extract_library` 路由与 `api_reparse_package` 复用。spec L1-051 Open Question 2 已提议此下沉。

---

### D4. CSS Grid Swiss 三栏布局

**问题**：spec L4-201 scenario 1 要求三栏同屏（左:包/分类树 / 中:条目列表 / 右:详情对比），且紫色 #7C3AED 主调 + 橙 #F97316 CTA + Fira Code 字体。当前 `SubcultureLibrary.vue` 是 `n-tabs` 5-Tab 切换，无法同屏。

**方案对比**：

| 方案 | 描述 | 优点 | 缺点 | 评估 |
|------|------|------|------|------|
| A | Flexbox（display: flex） | 浏览器兼容性好 | 三栏等高需 `align-items: stretch` hack；网格严格对齐难 | ✗ 对齐难 |
| **B** | **CSS Grid `grid-template-columns: 2fr 6fr 4fr`** | **网格严格；符合 Swiss Modernism 12 列数学；gap:1px + 背景 border 形成 1px 分隔线** | **IE11 不支持（项目目标浏览器不含）** | **✓ 选中** |
| C | Naive UI `n-grid` | 与现有组件库一致 | 抽象层；控制粒度不够（无法精确控制 1px 分隔线）；响应式断点难调 | ✗ 控制弱 |

**决策**：方案 B。原生 CSS Grid 性能最优、控制最精确。spec L4-201 scenario 1 的 12 列 Swiss 网格 = 2+6+4。

**布局规范**：

```css
.subculture-library {
  display: grid;
  grid-template-columns: 2fr 6fr 4fr;
  grid-template-rows: 60px 1fr;
  grid-template-areas:
    "header header header"
    "left   center right";
  gap: 1px;
  background: var(--shuxia-border);  /* 1px 分隔线 */
  height: calc(100vh - 60px);         /* 占满除顶栏外视口 */
}

.subculture-library__header { grid-area: header; background: var(--shuxia-bg); }
.subculture-library__left   { grid-area: left;   background: var(--shuxia-bg); overflow-y: auto; }
.subculture-library__center { grid-area: center; background: var(--shuxia-bg); overflow-y: auto; }
.subculture-library__right  { grid-area: right;  background: var(--shuxia-bg); overflow-y: auto; }
```

**主题变量**（沿用 `frontend/src/styles/`）：

```css
:root {
  --shuxia-primary: #7C3AED;   /* 紫 — 主调 */
  --shuxia-cta: #F97316;       /* 橙 — CTA 强调 */
  --shuxia-border: #E5E7EB;
  --shuxia-bg: #FFFFFF;
  --shuxia-font-mono: "Fira Code", monospace;
}
```

---

### D5. ParseDiffPanel.vue 可复用组件

**问题**：spec L4-200（解析对比 Tab）与 spec L4-201 scenario 7（右栏详情含解析对比子面板）都需要 raw ↔ 解析后字段对比视图。内联两处会重复代码。

**方案对比**：

| 方案 | 描述 | 优点 | 缺点 | 评估 |
|------|------|------|------|------|
| A | 内联在 SubcultureLibrary.vue 与 PackageDetailView.vue | 无组件传递 | 重复代码；测试难 | ✗ 重复 |
| **B** | **新建独立组件 `frontend/src/views/subculture/components/ParseDiffPanel.vue`** | **可复用；可单测；Props/Emits 契约清晰** | **多一层组件** | **✓ 选中** |
| C | n-tabs 内置对比（两个 n-tab-pane） | 内置组件 | 不支持左右分栏（spec L4-200 scenario 1 要求左右分栏） | ✗ 不满足 spec |

**决策**：方案 B。

**Props/Emits 契约**：

```typescript
// ParseDiffPanel.vue
interface Props {
  entryId: string | null         // 当前条目 ID（null 时不加载）
  sourceFile: string | null      // entry 级 source_doc_file
  parsedContent: ParsedContent | null  // 已解析字段对象
}

interface ParsedContent {
  title?: string
  category?: string
  description?: string
  load_triggers?: string[]
}

interface Emits {
  (e: 'close'): void
  (e: 'navigate-to-file', file: string): void  // 双向跳转：entry → file
  (e: 'reparse-doc', file: string): void       // 内联重新解析
}
```

**使用点**：
- `PackageDetailView.vue` 解析对比 Tab：`<ParseDiffPanel :entry-id="null" :source-file="selectedFile" :parsed-content="..." />`
- `SubcultureLibrary.vue` 右栏详情子面板：`<ParseDiffPanel :entry-id="selectedEntryId" :source-file="..." :parsed-content="..." @navigate-to-file="openDocViewer" />`

---

### D6. 批量操作浮动栏

**问题**：spec L4-201 scenario 9 要求多选触发批量栏（删除/导出/移动分类）。当前无批量能力。

**方案对比**：

| 方案 | 描述 | 优点 | 缺点 | 评估 |
|------|------|------|------|------|
| A | 顶部工具栏（始终显示） | 始终可见 | 占用顶部空间；无选中时按钮禁用浪费 | ✗ 占空间 |
| **B** | **底部浮动栏（选中时滑入）** | **符合现代 UX；不占静态空间；选中状态明确** | **需 transition 动画** | **✓ 选中** |
| C | 右键菜单 | 不占空间 | 发现性差；移动端不支持右键 | ✗ 发现差 |

**决策**：方案 B。spec L4-201 scenario 9 明确"底部出现批量操作栏"，与方案 B 完全一致。

**交互规范**：
- 触发：`selectedIds.length > 0` 时滑入（`transform: translateY(0)`，transition 200ms ease-out）
- 隐藏：`selectedIds.length === 0` 时滑出（`translateY(100%)`）
- 操作：删除（带 n-popconfirm）、导出（下载 JSON）、移动分类（n-select 下拉）
- 列表保持滚动位置不跳动（spec L4-201 scenario 9）

**位置**：固定在 `.subculture-library__center` 底部，`position: sticky; bottom: 0;`。

---

### D7. 导入 → extract → 跳库 串行流程

**问题**：`frontend/src/views/ImportView.vue:169` 当前 `setTimeout(() => router.push('/packages/' + pkgId), 1000)`，跳到包详情，用户需手动去库点"从亚文化包提取"。spec L3-150 scenario 1 要求导入成功后自动 extract 并跳库。

**方案对比**：

| 方案 | 描述 | 优点 | 缺点 | 评估 |
|------|------|------|------|------|
| A | 后端 import 接口自动调 extract | 一次请求 | import 接口职责模糊；extract 失败导致 import 回滚难 | ✗ 职责混 |
| **B** | **前端串行：import → extract → router.push('/subculture-library?package=' + pkgId)** | **职责清晰；extract 失败可回退到 /import 或 /packages/{id}** | **两次请求** | **✓ 选中** |
| C | 异步任务 + 通知中心 | 解耦 | 用户等待体验差；引入任务系统依赖 | ✗ 过度工程 |

**决策**：方案 B。两次请求总耗时 < 2s，用户感知可接受。失败回退策略见 spec L3-150 scenario 4-6。

**ImportView.vue 改造**（替换 169/188 行）：

```typescript
// 旧：setTimeout(() => router.push('/packages/' + pkgId), 1000)
// 新：
try {
  const extractRes = await api.post('/api/v1/subculture-library/extract', { package_id: pkgId })
  const created = extractRes.data?.created_count ?? 0
  toast.success(created > 0
    ? `导入成功，已提取 ${created} 个条目`
    : '导入成功，库中已有该包的条目')
  router.push(`/subculture-library?package=${pkgId}`)
} catch (extractErr) {
  toast.warning('导入成功但提取失败，可手动在包详情页触发')
  router.push(`/packages/${pkgId}`)  // 回退到包详情（spec scenario 4）
}
```

移除 `setTimeout`，extract 完成后立即跳转。文件夹导入（doFolderImport）走相同流程（spec L3-150 scenario 2）。

---

### D8. URL 状态管理

**问题**：spec L4-201 scenario 11 要求筛选/选中状态反映到 URL query，支持分享定位。当前 SubcultureLibrary.vue 全部状态在组件 ref 中，刷新即丢失。

**方案对比**：

| 方案 | 描述 | 优点 | 缺点 | 评估 |
|------|------|------|------|------|
| A | Pinia store 持久化 | 跨页面共享 | URL 不可分享；刷新需 localStorage | ✗ 不可分享 |
| **B** | **纯 query string（`?package=&entry=&tab=&source_doc_file=`）** | **可分享；可刷新；无需持久化层** | **URL 长度限制（实际不触达）** | **✓ 选中** |
| C | 路由参数 `/subculture-library/:packageId/:entryId` | 路由清晰 | 嵌套深时路径丑；缺失参数难处理 | ✗ 路径丑 |

**决策**：方案 B。spec L1-050 scenario 6 (`?source_doc_file=glossary.md`)、L4-201 scenario 11 (`?package=pkg-001&item=item-abc`) 均用 query string，统一一致。

**实现**：新建 `frontend/src/stores/subcultureLibrary.ts`（沿用 stores/ 目录范式），用 `useRoute` + `useRouter` 双向同步：

```typescript
export function useSubcultureLibrary() {
  const route = useRoute()
  const router = useRouter()

  const selectedPackageId = computed(() => route.query.package as string | null)
  const selectedEntryId = computed(() => route.query.entry as string | null)
  const selectedTab = computed(() => (route.query.tab as string) || 'list')
  const sourceDocFileFilter = computed(() => route.query.source_doc_file as string | null)

  function setPackage(pkgId: string | null) {
    router.replace({ query: { ...route.query, package: pkgId ?? undefined } })
  }
  function setEntry(entryId: string | null) {
    router.replace({ query: { ...route.query, entry: entryId ?? undefined } })
  }
  // ... setTab / setSourceDocFile

  return { selectedPackageId, selectedEntryId, selectedTab, sourceDocFileFilter,
           setPackage, setEntry, setTab, setSourceDocFile }
}
```

用 `router.replace` 避免污染 history（每次筛选不产生新历史项）。

---

### D9. 移动端降级

**问题**：spec L4-201 scenario 10 要求视口 < 1024px 时折叠为单栏 + 抽屉式切换。三栏在小屏挤压不可用。

**方案对比**：

| 方案 | 描述 | 优点 | 缺点 | 评估 |
|------|------|------|------|------|
| A | 完全响应式（grid-template-columns 自适应） | 一套样式 | 三栏在 768px 下挤压严重；中栏列表不可用 | ✗ 挤压 |
| **B** | **n-drawer 抽屉式降级**（左栏 drawer + 中栏全屏 + 右栏 drawer） | **保留三栏能力；Naive UI 内置** | **需两套交互逻辑** | **✓ 选中** |
| C | 单栏切换（n-tabs） | 简单 | 失去对比能力；退化回旧体验 | ✗ 退化 |

**决策**：方案 B。spec L4-201 scenario 10 明确"折叠为单栏 + 抽屉式切换（优先级：列表 > 详情 > 树）"。

**断点**：`@media (max-width: 1023px)`（与 spec 一致；非 768px）。

**实现**：
- 中栏（列表）始终全屏显示
- 左栏（树）改为 `<n-drawer placement="left" :show="leftDrawerOpen">`，顶部汉堡按钮触发
- 右栏（详情）改为 `<n-drawer placement="right" :show="rightDrawerOpen">`，点击列表条目触发

```css
@media (max-width: 1023px) {
  .subculture-library {
    grid-template-columns: 1fr;
    grid-template-areas:
      "header"
      "center";
  }
  .subculture-library__left,
  .subculture-library__right {
    display: none;  /* 改由 n-drawer 承载 */
  }
}
```

---

## 2. 文档影响清单

| 文档 | 章节 | 变更类型 | 内容 |
|------|------|---------|------|
| `docs/modules/subculture.md` | "Schema" 小节 | 新增 | `source_doc_file` 字段说明 + 迁移函数引用 |
| `docs/modules/subculture.md` | "前端组件" 小节 | 新增 | ParseDiffPanel.vue 章节与 Props/Emits 契约 |
| `docs/modules/subculture.md` | "Extract 流程" 小节 | 修改 | 双层存储（表级 + entry 级）说明 |
| `docs/modules/subculture.md` | "Reparse 流程" 小节 | 修改 | 同步事务 + 三计数响应 |
| `docs/modules/interfaces.md` | "Subculture API" 小节 | 新增 | 5 个 API 端点签名（见 §3 接口契约） |
| `docs/architecture.md` | "前端架构" 小节 | 新增 | "亚文化库三栏架构" 子小节（D4/D8/D9） |
| `docs/CODEMAPS/subculture.md` | 组件依赖图 | 新增 | SubcultureLibrary → ParseDiffPanel → DocViewer 依赖图 |

---

## 3. 架构设计

### 3.1 包/模块结构（backend）

```
backend/
├── database.py                          # 修改：新增 _migrate_subculture_library_source_doc
├── infrastructure/persistence/schema/
│   └── subculture.sql                   # 修改：CREATE TABLE 加 source_doc_file TEXT
├── interfaces/api/v1/
│   └── subculture.py                    # 修改：extract_library 写入双层 source_doc_file
│                                         #       新增 5 个 API 端点（见 §3.3）
└── subculture/
    ├── routers/packages.py              # 修改：api_reparse_package 同步事务（D3）
    └── services/
        └── library_sync_service.py      # 新增：extract_library_inner 内核（D3 重构）
```

**新增模块**：`library_sync_service.py` 承载 extract 内核，供 `extract_library` 路由与 `api_reparse_package` 复用，避免 `packages.py` 路由层承担业务逻辑（spec L1-051 Open Question 2 已提议）。

### 3.2 数据流图

```
[ImportView.vue]
   │ POST /packages/import/zip
   ↓
[packages router] → SQLite: packages + documents
   │
   │ POST /api/v1/subculture-library/extract   ← 前端串行（D7）
   ↓
[subculture.py::extract_library]
   │ → library_sync_service.extract_library_inner(db, pkg_id)
   │     │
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
[SubcultureLibrary.vue] ← 预筛选该 file 对应条目

[api_reparse_package 同步事务 D3]
   │ BEGIN
   │ UPDATE documents.category
   │ DELETE subculture_library WHERE source_doc_file IS NOT NULL
   │ library_sync_service.extract_library_inner(...)
   │ COMMIT / ROLLBACK
   ↓
返回 {updated_docs, deleted_items, created_items}
```

### 3.3 接口契约（5 个新 API 端点）

#### 3.3.1 POST /api/v1/subculture/extract/{package_id}

> 触发 extract（spec L3-150 scenario 1）
> 注：当前已有 `POST /api/v1/subculture-library/extract`，本端点为路径别名（含 package_id 路径参数），与 spec URL 一致。

**Request**：路径参数 `package_id: str`

**Response 200**：
```json
{
  "package_id": "pkg-001",
  "extracted": [{"type": "style", "name": "赛博朋克2077 · style", "entries": 3, "skipped": false}],
  "created_count": 1
}
```

**Errors**：404 Package not found

#### 3.3.2 GET /api/v1/subculture/entries/{entry_id}/source

> 获取 entry 原文（spec L1-050 scenario 4）

**Request**：路径参数 `entry_id: str`

**Response 200**：
```json
{
  "entry_id": "item-abc",
  "source_doc_file": "yiuti.md",
  "source_package_id": "pkg-001",
  "content": "# 义体改造\n赛博精神病...",
  "exists": true
}
```

**Response 200（原文已删除）**：
```json
{"entry_id": "item-abc", "source_doc_file": "gone.md", "exists": false}
```

**Errors**：404 Entry not found

#### 3.3.3 GET /api/v1/subculture/entries/{entry_id}/diff

> 获取解析对比数据（spec L4-200 scenario 1-3）

**Request**：路径参数 `entry_id: str`

**Response 200**：
```json
{
  "entry_id": "item-abc",
  "source_doc_file": "yiuti.md",
  "raw_markdown": "# 义体改造\n赛博精神病...",
  "parsed": {
    "title": "义体改造",
    "category": "style",
    "description": "赛博精神病...",
    "load_triggers": ["义体", "精神病"]
  },
  "referenced_count": 2
}
```

#### 3.3.4 POST /api/v1/subculture/packages/{package_id}/reparse

> 重解析（含库同步，spec L1-051 scenario 5）

**Request**：路径参数 `package_id: str`

**Response 200**：
```json
{
  "success": true,
  "reclassified": 3,        // 兼容旧前端
  "total": 5,               // 兼容旧前端
  "updated_docs": 3,
  "deleted_items": 1,
  "created_items": 1
}
```

**Errors**：404 Package not found；500 Embedding timeout（事务回滚）

#### 3.3.5 GET /api/v1/subculture/library?package_id=

> 库列表（含 source_doc_file，spec L4-201 scenario 1）

**Request**：query `package_id: str`（可选）、`source_doc_file: str`（可选，spec L1-050 scenario 6 反向跳转用）

**Response 200**：
```json
{
  "items": [
    {
      "id": "item-abc",
      "type": "style",
      "name": "赛博朋克2077 · style",
      "source_package_id": "pkg-001",
      "source_doc_file": "yiuti.md",
      "tags": ["style"],
      "content": {"entries": [{"key": "义体改造", "value": "...", "source_doc_file": "yiuti.md"}]},
      "created_at": "2026-06-26T10:00:00Z"
    }
  ],
  "total": 1
}
```

---

## 4. 迁移计划（M1–M5）

| 编号 | 名称 | 关联决策 | 关联任务 | 描述 |
|------|------|---------|---------|------|
| M1 | `_migrate_subculture_library_source_doc` | D1 | P1.1 | ALTER TABLE ADD COLUMN source_doc_file TEXT；幂等；历史 NULL |
| M2 | extract_library 写入双层 source_doc_file | D2 | P1.3, P1.4 | 表级 + entry 级；修改 subculture.py:278-290 |
| M3 | api_reparse_package 同步事务 | D3 | P1.6 | BEGIN/COMMIT/ROLLBACK；三计数；下沉到 library_sync_service |
| M4 | SubcultureLibrary.vue 三栏重构 | D4/D5/D6/D8/D9 | P4.1-4.7 | CSS Grid + ParseDiffPanel + 浮动栏 + URL query + n-drawer |
| M5 | ImportView.vue 串行流程 | D7 | P6.1-6.3 | import → extract → router.push；失败回退 |

**回滚策略**：
- M1 不可回滚（SQLite ALTER TABLE ADD COLUMN 无 DROP COLUMN，但 NULL 字段对旧代码无害）
- M2/M3 通过事务保证原子性，失败自动回滚
- M4/M5 纯前端，可 git revert

---

## 5. 风险矩阵

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|---------|
| reparse 事务失败导致库为空 | 中 | 高 | 事务 ROLLBACK；保留旧库快照（删除前 SELECT 备份到内存，异常时回写） |
| 现有库数据无 source_doc_file | 高 | 低 | NULL 容忍；列表显示"未知来源"（spec L1-050 scenario 2） |
| 三栏在小屏挤压 | 高 | 中 | n-drawer 降级（D9）；断点 1024px |
| extract_library 改造影响现有 API 响应 | 中 | 中 | 兼容旧响应格式（仅新增 source_doc_file 字段，不删除 key/value/tags/examples） |
| Vue 3.5 + Naive UI CSS Grid 兼容 | 低 | 中 | 提前在 dev 模式验证；n-drawer 与 CSS Grid 共存测试 |
| reparse 全删全建丢失用户手动编辑 | 中 | 中 | 仅删 `source_doc_file IS NOT NULL` 的 extract 条目；手工条目（source_doc_file IS NULL）保留 |
| extract_library_inner 下沉引入循环 import | 低 | 中 | library_sync_service 不依赖 routers；routers 依赖 service 单向 |
| 导入串行流程总耗时 > 3s | 中 | 低 | toast 显示"正在提取..."loading；extract 内核优化（已批量 INSERT） |

---

## 6. 验收门禁

- [ ] D1 迁移幂等：重复执行 init_db 不报错
- [ ] D2 双层存储：extract 后表级 + entry 级 source_doc_file 均正确
- [ ] D3 同步事务：reparse 失败时库条目数不变
- [ ] D4 三栏同屏：1920×1080 视口三栏均可见
- [ ] D5 ParseDiffPanel 单测通过
- [ ] D6 浮动栏：selectedIds.length > 0 时滑入
- [ ] D7 串行流程：import → extract → 跳库 一气呵成
- [ ] D8 URL query：刷新页面恢复筛选状态
- [ ] D9 移动端：1024px 以下抽屉式切换
- [ ] 5 个 API 端点契约测试通过
- [ ] vision-audit Phase 1/2/3 通过
