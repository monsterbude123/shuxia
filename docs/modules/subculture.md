# 模块: 亚文化管理 (subculture)

> 域: subculture | DDD 层: 核心域
> 关联: specs/dimension-management/spec.md | specs/concept-registry/spec.md | specs/import-export-roundtrip/spec.md

---

## 职责

管理亚文化世界构建包的导入、导出、验证、浏览、编辑和维度化组织。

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
| 维度路由 | `subculture/routers/dimensions.py` | ✅ |
| 包路由 | `subculture/routers/packages.py` | ✅ |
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

## 前端视图

| 视图 | 路径 | 状态 |
|------|------|------|
| HomeView | `views/HomeView.vue` | ✅ |
| ImportView | `views/ImportView.vue` | ✅ |
| PackageDetailView | `views/PackageDetailView.vue` | ⚠️ v0.6 增加维度Tab |
| DocViewerView | `views/DocViewerView.vue` | ⚠️ v0.6 增加编辑模式 |
| GraphView | `views/GraphView.vue` | ✅ |

## 关联

- 写作引擎通过 `SubcultureWorldImporter` 读取亚文化包映射到小说上下文
- 概念注册表依赖 `packages` 和 `documents` 表
- 引擎工具生态的 check.py 需要读取亚文化文档
