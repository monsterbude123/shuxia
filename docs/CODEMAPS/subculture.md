# CODEMAP: Subculture — 亚文化域组件依赖与模块图

> 文件: `docs/CODEMAPS/subculture.md`
> 版本: v0.9 | 日期: 2026-06-26 | 覆盖: 亚文化域前后端全模块
> 关联变更: `docs/specs/changes/06-26-subculture-ux-refactor/`（D1-D9，P1-P6 已完成）

---

## 1. 前端组件依赖图

```
App.vue
└── <router-view />
    ├── ImportView.vue                                  ← D7 串行流程入口
    │   └── api/subcultureLibrary.ts::extractFromPackage
    │
    ├── PackageDetailView.vue                           ← 解析对比 Tab + "提取到库"按钮
    │   ├── api/subcultureLibrary.ts::extractFromPackage
    │   └── subculture/components/ParseDiffPanel.vue    ← D5 复用点 1
    │       ├── api/subcultureLibrary.ts::getEntrySource
    │       └── api/subcultureLibrary.ts::getEntryDiff
    │
    ├── DocViewerView.vue                               ← 反向跳转源（"已被 N 个条目引用"徽标）
    │   └── router.push('/subculture-library?source_doc_file={file}')
    │
    └── subculture/SubcultureLibrary.vue                ← D4 Swiss 三栏重构
        ├── stores/subcultureLibrary.ts::useSubcultureLibrary  ← D8 URL query 同步
        │   ├── vue-router::useRoute
        │   └── vue-router::useRouter
        ├── api/subcultureLibrary.ts::listLibrary
        ├── api/subcultureLibrary.ts::extractFromPackage
        └── subculture/components/ParseDiffPanel.vue    ← D5 复用点 2（右栏详情子面板）
```

### 关键组件状态

| 组件 | 文件 | 状态 | 备注 |
|------|------|------|------|
| SubcultureLibrary.vue | `views/subculture/SubcultureLibrary.vue` | ✅ v0.9 D4/D6/D8/D9 | Swiss 三栏 + 浮动栏 + URL query + n-drawer 降级 |
| ParseDiffPanel.vue | `views/subculture/components/ParseDiffPanel.vue` | ✅ v0.9 D5 NEW | 解析对比左右分栏 |
| ImportView.vue | `views/ImportView.vue` | ✅ v0.9 D7 | 串行 import→extract→跳库 |
| PackageDetailView.vue | `views/PackageDetailView.vue` | ✅ v0.9 | 新增"提取到库"按钮（行 17-21）+ `extractToLibrary`（行 441-463）+ 解析对比 Tab |

## 2. 前端 Store / API 依赖

### Store

| Store / Composable | 文件 | 依赖 | 职责 |
|--------------------|------|------|------|
| `useSubcultureLibrary` | `stores/subcultureLibrary.ts` | `vue-router` (useRoute, useRouter) | D8 URL query 双向同步：package/entry/tab/source_doc_file |

**注意**：`useSubcultureLibrary` 是 composable 形式（非 Pinia store），通过 `useRoute` 派生只读 computed，通过 `useRouter.replace` 写回 URL query，避免污染 history。

### API 模块

| 函数 | 文件 | 后端端点 | 调用方 |
|------|------|---------|--------|
| `extractFromPackage({package_id})` | `api/subcultureLibrary.ts` | `POST /api/v1/subculture-library/extract` | ImportView, PackageDetailView |
| `listLibrary(params)` | `api/subcultureLibrary.ts` | `GET /api/v1/subculture/library` | SubcultureLibrary |
| `getEntrySource(entryId)` | `api/subcultureLibrary.ts` | `GET /api/v1/subculture/entries/{entry_id}/source` | ParseDiffPanel |
| `getEntryDiff(entryId)` | `api/subcultureLibrary.ts` | `GET /api/v1/subculture/entries/{entry_id}/diff` | ParseDiffPanel |

## 3. 后端模块依赖图

```
main.py
  ├── include_router(subculture_router)            ← /api/v1/subculture-library 前缀
  │     ↳ interfaces/api/v1/subculture.py
  │           ├── extract_library                  (POST /extract，body 形式)
  │           ├── list_library                     (GET "")
  │           ├── create_library_item / get_library_item / update_library_item / delete_library_item
  │           └── → library_sync_service.extract_library_inner  (D2 双层存储)
  │
  └── include_router(subculture_api_router)        ← /api/v1/subculture 前缀 (NEW v0.9)
        ↳ interfaces/api/v1/subculture.py
              ├── extract_library_by_path          (POST /extract/{package_id}，D7 路径别名)
              │     └── → library_sync_service.extract_library_inner
              ├── get_entry_source                 (GET /entries/{entry_id}/source)
              ├── get_entry_diff                   (GET /entries/{entry_id}/diff)
              ├── reparse_package_alias            (POST /packages/{package_id}/reparse)
              │     └── → subculture.routers.packages.api_reparse_package  (委托)
              └── list_library_v1                  (GET /library?package_id=&source_doc_file=)

subculture/routers/packages.py
  └── api_reparse_package                           (POST /{package_id}/reparse)
        ├── → library_sync_service.sync_library_on_reparse  (D3 全删全建 + 事务)
        │     └── → library_sync_service.extract_library_inner
        ├── 事务外: manifest.yaml 更新
        └── 事务外: chroma_store.add_documents (check_available 通过才执行)

subculture/services/library_sync_service.py        ← NEW v0.9 D2/D3
  ├── extract_library_inner(db, package_id)        内核：D2 双层存储 + 幂等去重
  └── sync_library_on_reparse(db, package_id)      D3：DELETE + extract_library_inner

database.py
  ├── _migrate_subculture_library_source_doc       (D1 ALTER TABLE ADD COLUMN)
  └── init_db 挂载点                                紧跟 _migrate_chapters_plan_data 之后

infrastructure/persistence/schema/subculture.sql
  └── CREATE TABLE subculture_library
        └── source_doc_file TEXT                   (D1 新列，行 87)
```

### 关键模块状态

| 模块 | 文件 | 状态 | 备注 |
|------|------|------|------|
| subculture API v1 | `interfaces/api/v1/subculture.py` | ✅ v0.9 | 5 新端点 + _row_to_item 改造含 source_doc_file |
| library_sync_service | `subculture/services/library_sync_service.py` | ✅ v0.9 NEW | extract_library_inner + sync_library_on_reparse |
| packages router | `subculture/routers/packages.py` | ✅ v0.9 D3 | api_reparse_package 加 BEGIN/COMMIT/ROLLBACK + 三计数 |
| database | `database.py` | ✅ v0.9 D1 | _migrate_subculture_library_source_doc |
| subculture schema | `infrastructure/persistence/schema/subculture.sql` | ✅ v0.9 D1 | source_doc_file TEXT 列 |
| main | `main.py` | ✅ v0.9 | 注册 subculture_api_router（行 52, 55） |

## 4. API 端点清单

### 4.1 现有端点（v0.6 及之前）

| 方法 | 路径 | 实现位置 | 状态 |
|------|------|---------|------|
| GET | `/api/v1/subculture-library` | `interfaces/api/v1/subculture.py::list_library` | ✅ |
| POST | `/api/v1/subculture-library` | `::create_library_item` | ✅ |
| GET | `/api/v1/subculture-library/{item_id}` | `::get_library_item` | ✅ |
| PUT | `/api/v1/subculture-library/{item_id}` | `::update_library_item` | ✅ |
| DELETE | `/api/v1/subculture-library/{item_id}` | `::delete_library_item` | ✅ |
| POST | `/api/v1/subculture-library/extract` | `::extract_library` | ✅ v0.9 D2 |
| POST | `/api/packages/{id}/reparse` | `subculture/routers/packages.py::api_reparse_package` | ✅ v0.9 D3 |
| GET | `/api/packages` / `{id}` | `subculture/routers/packages.py` | ✅ |
| POST | `/api/packages/import/zip` / `folder` / `preview` | `subculture/routers/import_export.py` | ✅ |
| GET | `/api/packages/{id}/docs` / `docs/{file}` / `docs/search` | `subculture/routers/documents.py` | ✅ |
| POST/GET | `/api/packages/{id}/validate` | `subculture/routers/validation.py` | ✅ |
| GET | `/api/packages/{id}/graph` | `subculture/routers/packages.py` | ✅ |

### 4.2 v0.9 新增端点（5 个，design.md §3.3）

| 方法 | 路径 | 实现位置 | 决策 |
|------|------|---------|------|
| POST | `/api/v1/subculture/extract/{package_id}` | `interfaces/api/v1/subculture.py::extract_library_by_path` | D7 |
| GET | `/api/v1/subculture/entries/{entry_id}/source` | `::get_entry_source` | spec L1-050 |
| GET | `/api/v1/subculture/entries/{entry_id}/diff` | `::get_entry_diff` | spec L4-200 |
| POST | `/api/v1/subculture/packages/{package_id}/reparse` | `::reparse_package_alias`（委托给 packages.py） | D3 |
| GET | `/api/v1/subculture/library` | `::list_library_v1` | D8 |

## 5. 测试文件清单

### 后端测试

| 测试文件 | 覆盖范围 | 状态 |
|---------|---------|------|
| `backend/tests/test_subculture_library_api.py` | 库 CRUD + extract 幂等 + 双层存储（D2）| ✅ |
| `backend/tests/test_subculture_api_contract.py` | 5 个新 API 端点契约 + 404/500 错误码（v0.9 NEW）| ✅ |

### 前端测试

| 测试文件 | 覆盖范围 | 状态 |
|---------|---------|------|
| `frontend/src/views/subculture/SubcultureLibrary.test.ts` | 三栏渲染 + URL query 同步 + 批量栏 + n-drawer 降级（D4/D6/D8/D9）| ✅ |
| `frontend/src/views/subculture/components/ParseDiffPanel.test.ts` | Props/Emits + 空态占位 + 双向跳转 emit（D5）| ✅ |

## 6. 关联文档

| 文档 | 内容 |
|------|------|
| `docs/modules/subculture.md` | 亚文化域模块职责、数据表、关键流程、前端视图 |
| `docs/modules/interfaces.md` | 接口层模块、API 端点全览、统一错误响应 |
| `docs/architecture.md` §3 | 亚文化库三栏架构总览（D4/D5/D7/D8/D9） |
| `docs/specs/changes/06-26-subculture-ux-refactor/design.md` | D1-D9 9 决策设计原文 |
| `docs/specs/changes/06-26-subculture-ux-refactor/tasks.md` | P1-P8 任务清单 |
| `docs/CODEMAPS/frontend-overview.md` | 前端组件树总览（亚文化部分本文件补充） |
| `docs/CODEMAPS/backend-overview.md` | 后端 DDD 分层总览 |

## 7. 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-26 | v0.9 | 初始创建：亚文化域前后端组件依赖图 + Store/API 依赖 + 后端模块依赖图 + API 端点清单（5 新增）+ 测试文件清单；覆盖 D1-D9 全部决策引用 |
