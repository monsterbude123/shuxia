# 模块: 亚文化管理 (subculture)

> 域: subculture | DDD 层: 核心域
> 关联: specs/dimension-management/spec.md | specs/concept-registry/spec.md | specs/import-export-roundtrip/spec.md
> 关联变更: `docs/specs/changes/06-26-subculture-ux-refactor/`（D1-D9 决策，P1-P6 已完成）
> 关联变更: `docs/specs/changes/06-26-subculture-ux-redesign/`（D1-D9 决策，P1-P9，v0.10）

---

## 职责

管理亚文化世界构建包的导入、导出、验证、浏览、编辑和维度化组织。同时承载亚文化素材库（terminology/meme/style/reference/preference）的提取、检索、解析对比、双向回溯与同步事务。

## 子模块

| 子模块 | 路径 | 状态 |
|--------|------|------|
| 包管理 | `subculture/services/package_service.py` | ✅ |
| 导入服务 | `subculture/services/import_service.py` | ✅ |
| 导出服务 | `subculture/services/export_service.py` | ✅ |
| 文档服务 | `subculture/services/document_service.py` | ✅ |
| 验证服务 | `subculture/services/validation_service.py` | ✅ |
| 引用解析 | `subculture/services/ref_parser.py` | ✅ |
| 图服务 | `subculture/services/graph_service.py` | ✅ |
| 评分服务 | `subculture/services/scoring.py` | ✅ |
| 术语扫描 | `subculture/services/term_scanner.py` | ✅ |
| 审计服务 | `subculture/services/audit_service.py` | ✅ |
| 嵌入服务 | `subculture/services/embedding_service.py` | ✅ |
| ChromaDB 存储 | `subculture/services/chroma_store.py` | ✅ |
| **库同步服务** | `subculture/services/library_sync_service.py` | ✅ v0.9 (D2/D3, NEW) |
| 维度路由 | `subculture/routers/dimensions.py` | ✅ |
| 包路由 | `subculture/routers/packages.py` | ✅ v0.9 (D3 同步事务) |
| 文档路由 | `subculture/routers/documents.py` | ✅ |
| 导入导出路由 | `subculture/routers/import_export.py` | ✅ |
| 验证路由 | `subculture/routers/validation.py` | ✅ |

## 数据表

| 表 | DDL | 状态 |
|----|-----|------|
| packages | `infrastructure/persistence/schema/subculture.sql` | ✅ |
| documents | 同上 | ✅ |
| categories | 同上 | ✅ |
| query_chains | 同上 | ✅ |
| validations | 同上 | ✅ |
| dimensions | 同上 | ⚠️ v0.6 |
| settings | 同上 | ✅ |
| **subculture_library** | 同上 | ✅ v0.9 (D1 新增 `source_doc_file` 列) |

### subculture_library 字段（v0.9 D1）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | TEXT PK | 条目 ID（uuid.uuid4().hex[:12]）|
| type | TEXT CHECK | terminology / meme / style / reference / preference |
| name | TEXT | 条目名称（自动条目格式 `{包名} · {category}`）|
| content | TEXT JSON | `{"entries": [{"key","value","tags","examples","source_doc_file"}]}` |
| tags | TEXT JSON | 标签数组 |
| source_package_id | TEXT FK→packages | 来源亚文化包（手工条目为 NULL）|
| **source_doc_file** | TEXT | **表级源文档（首文件，D1）**；历史条目 NULL；extract 产生条目非 NULL |
| created_at / updated_at | TEXT | 时间戳 |

**source_doc_file 语义（D2 双层存储）**：
- 表级 `source_doc_file`：该亚文化条目解析时的"首文件"（`docs[0].file`，已 ORDER BY file），用于库列表"查看原文"快速入口
- entry 级 `content.entries[].source_doc_file`：每条 entry 来自的具体文件，用于解析对比 Tab 的双向跳转（spec parse-diff-view scenario 5）
- 手工条目：`source_doc_file IS NULL`；reparse 全删全建时仅删 `source_doc_file IS NOT NULL` 的条目（D3）

### Schema 迁移函数（D1）

`backend/database.py::_migrate_subculture_library_source_doc(db)`（行 78-91）

```python
async def _migrate_subculture_library_source_doc(db):
    """为 subculture_library 添加 source_doc_file 列（D1）。
    历史条目保持 NULL，不回填。spec L1-050 scenario 2 明确 NULL 容忍。"""
    try:
        cursor = await db.execute("PRAGMA table_info(subculture_library)")
        cols = {row[1] for row in await cursor.fetchall()}
        if "source_doc_file" not in cols:
            await db.execute(
                "ALTER TABLE subculture_library ADD COLUMN source_doc_file TEXT"
            )
    except Exception:
        pass
```

挂载点：`init_db()` 中，紧跟 `_migrate_chapters_plan_data(db)` 之后调用。幂等：重复执行不报错。新库直接通过 CREATE TABLE 具备该列（schema/subculture.sql 行 87）。

## 关键流程

### Extract 流程（D2 双层存储）

**入口**：`POST /api/v1/subculture-library/extract`（body 形式）或 `POST /api/v1/subculture/extract/{package_id}`（路径形式，D7 串行流程用）

**内核**：`library_sync_service.extract_library_inner(db, package_id)`

```
1. 验证包存在 + 读包名
2. 读 documents WHERE package_id=? ORDER BY file
3. 读已存在条目（用于幂等去重：name+type 唯一）
4. 按 category 分组文档（_CATEGORY_TO_TYPE 映射）
5. 每分类组：
   - 幂等：已存在 (name, type) 跳过
   - 构建 entries[]，每 entry 含 source_doc_file = doc.file（D2 entry 级）
   - 表级 source_doc_file = docs[0].file（D2 表级）
   - 批量 INSERT（列扩展含 source_doc_file）
6. 返回 {extracted: [...], created_count: N}
```

幂等保证：已存在相同 `(name, type, source_package_id)` 的条目跳过，不破坏现有 source_doc_file。

### Reparse 流程（D3 同步事务 + 全删全建）

**入口**：`POST /api/packages/{id}/reparse` 或 `POST /api/v1/subculture/packages/{id}/reparse`（路径别名，design.md §3.3.4）

**handler**：`subculture/routers/packages.py::api_reparse_package`（行 147-240）

**事务边界**：

```
async with get_db() as db:
    await db.execute("BEGIN")
    try:
        # 1. UPDATE documents.category（原逻辑，计数 updated_docs）
        # 2. sync_library_on_reparse(db, package_id):
        #    - DELETE FROM subculture_library
        #      WHERE source_package_id=? AND source_doc_file IS NOT NULL
        #      （仅删 extract 产生条目，保留手工条目 source_doc_file IS NULL）
        #    - 调 extract_library_inner 重建
        #    - 返回 {deleted_items, created_items}
        await db.execute("COMMIT")
    except Exception:
        await db.execute("ROLLBACK")
        raise HTTPException(500, "reparse 同步事务失败")
```

**三计数响应**：

```json
{
  "success": true,
  "reclassified": 3,        // 兼容旧前端
  "total": 5,               // 兼容旧前端
  "updated_docs": 3,        // D3 新增：documents.category 实际更新行数
  "deleted_items": 1,       // D3 新增：删除的 extract 产生条目数
  "created_items": 1        // D3 新增：重建的新条目数
}
```

**事务外操作**（非关键路径，失败不影响事务）：
- `manifest.yaml` 更新（categories 列表重写）
- ChromaDB `add_documents` 调用（`check_available()` 通过才执行）

### 导入串行流程（D7）

**入口**：`frontend/src/views/ImportView.vue::doImport`（ZIP）和 `doFolderImport`（文件夹）

```
1. POST /api/packages/import/zip → 拿到 pkgId
2. extractFromPackage({ package_id: pkgId })  ← 前端串行 await
3. router.push('/subculture-library?package=' + pkgId)
```

**失败回退**（spec import-extract-merge scenario 4-6）：
- import 失败 → 不调 extract，显示错误详情
- extract 失败 → `router.push('/packages/' + pkgId)` 回退到包详情 + toast.warning
- extract `created_count=0`（幂等）→ 仍跳库 + toast "库中已有该包的条目"

**PackageDetailView 兜底入口**（spec scenario 7-9）：顶部"提取到库"按钮（行 19）调用 `extractToLibrary`（行 441-463），兼容老包与重试场景。

## 前端视图

| 视图 | 路径 | 状态 |
|------|------|------|
| HomeView | `views/HomeView.vue` | ✅ |
| ImportView | `views/ImportView.vue` | ✅ v0.9 (D7 串行流程) |
| PackageDetailView | `views/PackageDetailView.vue` | ✅ v0.9 (新增"提取到库"按钮 + 解析对比 Tab) |
| DocViewerView | `views/DocViewerView.vue` | ⚠️ v0.6 增加编辑模式 |
| GraphView | `views/GraphView.vue` | ✅ |
| **SubcultureLibrary** | `views/subculture/SubcultureLibrary.vue` | ✅ v0.10 (D7 Command Center 两栏 + split-view) |

### ParseDiffPanel.vue（D5/D6 可复用组件）

**路径**：`frontend/src/views/subculture/components/ParseDiffPanel.vue`（~508 行）

**用途**：解析对比视图（split-view），左右分栏展示原文 ↔ 解析后字段。被两处复用：
- `PackageDetailView.vue` 解析对比 Tab
- `SubcultureLibrary.vue` 右栏详情子面板

**split-view 语义**（D6）：CSS Grid `6fr 6fr` 左右等宽分栏，中间 1px 紫色分隔条。窄屏（≤1023px）自动回退为上下堆叠（`grid-template-rows: 1fr 1fr`），分隔条改为水平。

**Props 契约**：

```typescript
interface Props {
  entryId: string | null         // 当前条目 ID（null 时不加载）
  sourceFile: string | null      // entry 级 source_doc_file
  parsedContent: ParsedContent | null  // 已解析字段对象
  rawContent?: string            // v0.10 新增：原始 Markdown 文本（跳过 API 直接渲染）
  docs?: DocRef[]                // v0.10 新增：文档列表（doc selector）
  selectedDoc?: string           // v0.10 新增：当前选中文档文件名
}

interface ParsedContent {
  title?: string
  category?: string
  description?: string
  load_triggers?: string[]
}
```

**Emits 契约**：

```typescript
interface Emits {
  (e: 'close'): void
  (e: 'navigate-to-file', file: string): void  // 双向跳转：entry → file
  (e: 'reparse-doc', file: string): void       // 内联重新解析
  (e: 'update:selectedDoc', file: string): void // v0.10 新增：切换文档
  (e: 'navigate-to-library', filter: object): void // v0.10 新增：跳转库（贡献链接）
}
```

**API 双轨制**：
- `GET /api/v1/subculture/entries/{entry_id}/source` → 左侧 raw_markdown
- `GET /api/v1/subculture/entries/{entry_id}/diff` → 右侧 parsed 字段 + `referenced_count`

**watch entryId**：父组件切换 entry 时，自动重新拉取两侧数据。

**空态**（spec parse-diff-view scenario 2-4）：
- 空 content → "该文档无 raw markdown 内容"
- 空 title/category/description → "未解析" 灰色占位
- `referenced_count > 0` → "该文档已贡献到 N 个库条目 →" 链接（点击跳 `/subculture-library?source_doc_file={file}`）

**窄屏回退**（`@media (max-width: 1023px)`）：
- 网格从 `6fr 6fr` 变为 `1fr` 上下堆叠
- 分隔条从 `border-right` 变为 `border-bottom`
- ParseDiffPanel 右栏正文在移动端改为 `<n-drawer :width="85%">` 抽屉展示（D9）

---

### SubcultureTopBar.vue（D8 顶栏简化）

**路径**：`frontend/src/views/subculture/components/SubcultureTopBar.vue`（173 行）

**用途**：亚文化库顶栏，替代旧的双搜索框 + 多按钮布局。
- 左侧：工作区切换器（`n-dropdown`）+ 命令面板入口按钮（含 `⌘K` 提示）
- 右侧：单一主 CTA「导入新包」（橙色填充）
- 不渲染：双搜索框 / "+ 新建条目" / "从亚文化包提取"（已收敛到命令面板/空态引导卡）

**Emits**：`navigate-import` — 跳转到导入页

---

### FilterChips.vue（D3/D4/D5 筛选行）

**路径**：`frontend/src/views/subculture/components/FilterChips.vue`（455 行）

**用途**：水平 chip 行替代左栏树，提供包 + 类型二维筛选：
- 「包」组（左侧可横向滚动）：全部 + 包列表 + 手工条目 chip，中性灰色，单选语义
- 「类型」组（右侧固定）：全部 + 5 类型 chip（terminology/meme/style/reference/preference），选中态用 TypeBadge 配色
- 来源文档清除 chip（`?source_doc_file=xx.md` 激活时显示 `×` 清除按钮）
- 类型 chip 显示计数（如「术语 · 32」），0 计数灰色不可点击
- 窄屏（<1024px）自动换行；宽屏包 > 10 时横向滚动 + 左右箭头
- 数据源：`GET /api/v1/subculture/packages`（包列表）+ 条目列表计数

---

### EntryKpiCard.vue（D5 KPI 卡片）

**路径**：`frontend/src/views/subculture/components/EntryKpiCard.vue`（313 行）

**用途**：中栏条目列表卡片，替代旧树形/表格行：
- 左上角 `<TypeBadge :type="entry.type" />`
- 主标题 `entry.name`（大字号加粗）
- 次行来源包徽章（查 `entry.source_package_id` / null 显示"手工"灰色 + Edit 图标）
- 右下角引用次数 sparkline（SVG 单点静态）+ 数字（≥20px）
- 底栏 `entry.updated_at` 相对时间
- 引用次数 0/缺失：灰色横线 + "0" + tooltip
- 选中态：紫色左边框 + 浅紫背景；hover 态：浅灰背景
- 复选框：左上角（selectable=true 时）

**Emits**：`click` / `toggle-select` / `filter-package`

---

### TypeBadge.vue（D5 类型徽章）

**路径**：`frontend/src/views/subculture/components/TypeBadge.vue`（67 行）

**用途**：内联彩色药丸徽章（图标 + 文字），色盲可达性（图标+文字+颜色三重编码）。
- Props：`{ type: string|null, size?: 'sm'|'md' }`
- 配色（来自 `typeBadgeConfig.ts`）：terminology=#3B82F6 / meme=#F97316 / style=#7C3AED / reference=#10B981 / preference=#EAB308 / unknown=#9CA3AF
- 渲染：`<span class="type-badge"><n-icon :component="cfg.icon" />{{ cfg.label }}</span>` + 背景色 + 20% 透明度

---

### typeBadgeConfig.ts（D5 类型配置）

**路径**：`frontend/src/views/subculture/constants/typeBadgeConfig.ts`（58 行）

**用途**：5 种条目类型的唯一真相源配置。
- `TYPE_BADGE_CONFIG`：5 类型 → { color, icon (lucide-vue-next), label } 映射
- `UNKNOWN_BADGE_CONFIG`：未知类型回退（HelpCircle 图标）
- `getBadgeConfig(type)`：查询函数，未知类型返回 fallback + `console.warn`

---

### EmptyStateGuide.vue（D5/D7/D8 空态引导卡）

**路径**：`frontend/src/views/subculture/components/EmptyStateGuide.vue`（452 行）

**用途**：三种空态复用组件：

| Variant | 触发条件 | 渲染内容 |
|---------|---------|---------|
| `unselected` | 右栏无选中条目 | 三段：「快速操作」（导入/新建/命令面板 ⌘K）+「最近导入」（前 3 包）+「示例包」（预留） |
| `no-result` | 筛选/搜索无结果 | 主文案 + 筛选摘要 + 「清除筛选」/「导入新包」按钮 |
| `empty-library` | 库全空 | 欢迎文案 + 分步引导（1.导入 2.提取 3.对比）+ 主 CTA |

- 视觉：浅紫背景 `#FAF5FF` 或白底紫描边 + 主文案 ≥18px 加粗 + SVG 图标
- 响应式：窄屏按钮堆叠

---

### commandRegistry.ts（D1/D8 命令注册表）

**路径**：`frontend/src/stores/commandRegistry.ts`（83 行）

**用途**：Pinia store，全局 CommandPalette 的命令注册表。页面 onMounted 注册命令，onUnmounted 注销，实现跨路由状态隔离。

```typescript
interface Command {
  id: string
  label: string
  category: 'navigation' | 'search' | 'action'
  keywords?: string[]
  icon?: Component
  shortcut?: string
  action: () => void
  needNovel?: boolean
}

// Store API
register(cmds: Command[])   // 批量注册，重复 id 去重
unregister(ids: string[])   // 批量注销
clear()                     // 清空全部
```

---

### usePackageActions.ts（D2 包操作复用）

**路径**：`frontend/src/views/subculture/composables/usePackageActions.ts`（213 行）

**用途**：包详情页操作的可复用 composable，命令面板注册和下拉菜单共用同一逻辑路径。
- 签名：`usePackageActions(packageId: Ref<string | null>)`
- 方法：`reparse` / `validate` / `extractToLibrary` / `exportPackage` / `deletePackage` / `syncToNovel` / `viewGraph`
- `states: Reactive<PackageActionsState>`：每个操作的 `idle|loading|disabled` 状态机
- `deletePackage` 内置二次确认弹窗 hook

---

### useEntryList.ts（D4 条目列表）

**路径**：`frontend/src/views/subculture/composables/useEntryList.ts`（104 行）

**用途**：一次性拉取全部条目，客户端 4 维过滤（packageId / type / q / sourceDocFile）。
- 输入：`filter: ComputedRef<EntryListFilter>`
- 输出：`{ entries: Ref<Entry[]>, loading, error, refresh }`
- `MANUAL_PACKAGE_ID` 常量：手工条目专用 package ID
- 支持虚拟滚动（> 100 条目时启用 `vue-virtual-scroller`）

### useSubcultureLibrary store（D3/D4/D8 URL 状态管理）

**路径**：`frontend/src/stores/subcultureLibrary.ts`（~117 行）

**用途**：URL query 状态双向同步，使筛选/选中状态可分享、可刷新。v0.10 扩展为 8 个 query key。

```typescript
export function useSubcultureLibrary() {
  // === v0.9 已有 ===
  const selectedPackageId = computed(() => route.query.package as string | null)
  const selectedEntryId = computed(() => route.query.entry as string | null)
  const selectedTab = computed(() => (route.query.tab as string) || 'list')
  const sourceDocFileFilter = computed(() => route.query.source_doc_file as string | null)

  // === v0.10 新增（D3/D4）===
  const selectedType = computed(() => route.query.type as EntryType | null)
  const viewMode = computed(() => (route.query.view as string) || 'list')
  const entryQuery = computed(() => route.query.q as string | null)
  const packageQuery = computed(() => route.query.package_q as string | null)

  // setters（v0.9 4 个 + v0.10 4 个 = 8 个）
  function setType(type: EntryType | null)     { ... }
  function setView(view: string)               { ... }
  function setEntryQuery(q: string | null)     { ... }
  function setPackageQuery(q: string | null)   { ... }
  // + 原有 setPackage / setEntry / setTab / setSourceDocFile
}
```

**设计要点**：
- 用 `router.replace` 而非 `push`，避免每次筛选污染 history
- 纯 query string，无 localStorage 依赖，刷新即恢复
- URL 格式：`/subculture-library?package=pkg-001&type=terminology&q=龙&view=list`
- **tab vs view 优先级**（v0.10 澄清）：`tab` 控制中栏视图模式（list/diff），`view` 控制全局布局（仅 URL 透传，ParseDiffPanel 默认 split-view）
- 反向跳转入口：`DocViewer` 中"已被 N 个条目引用"徽标 → `?source_doc_file={file}` 预筛选

## 关联

- 写作引擎通过 `SubcultureWorldImporter` 读取亚文化包映射到小说上下文
- 概念注册表依赖 `packages` 和 `documents` 表
- 引擎工具生态的 check.py 需要读取亚文化文档
- 接口层 `interfaces/api/v1/subculture.py` 提供 5 个新 API（详见 `docs/modules/interfaces.md`）
- 前端架构详见 `docs/architecture.md` §亚文化库三栏架构
- 组件依赖图详见 `docs/CODEMAPS/subculture.md`

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-26 | v0.10 | 06-26-subculture-ux-redesign DOC SYNC：SubcultureLibrary Swiss 三栏 → Command Center 两栏 + split-view；新增 SubcultureTopBar / FilterChips / EntryKpiCard / TypeBadge / EmptyStateGuide / commandRegistry / usePackageActions / useEntryList / typeBadgeConfig 章节；ParseDiffPanel Props/Emits 契约更新（v0.10 新增 rawContent/docs/selectedDoc props + update:selectedDoc/navigate-to-library emits）；useSubcultureLibrary 扩展 4 个新 query key（type/view/q/package_q）+ tab vs view 优先级澄清 |
| 2026-06-26 | v0.9 | 06-26-subculture-ux-refactor DOC SYNC：新增 source_doc_file 字段说明（D1）+ 迁移函数引用；新增 library_sync_service 子模块（D2/D3）；新增 ParseDiffPanel.vue 章节 + Props/Emits 契约（D5）；新增 useSubcultureLibrary store 章节（D8）；Extract 流程小节改写为双层存储（D2）；Reparse 流程小节改写为同步事务 + 三计数响应（D3）；导入串行流程小节（D7）|
| 2026-06-23 | v0.6 | 初始创建：包/导入/导出/文档/验证等子模块清单，packages/documents/categories 等数据表清单 |
