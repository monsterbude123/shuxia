# Tasks: 亚文化维度管理与知识映射

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1
> 父计划: plan-v0.6 Phase 1 — P0 沙盒定义层

---

## 任务分解

### 阶段一：维度 CRUD (后端已有路由，前端待补)

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| D1.1 | 🔴RED 维度 CRUD 集成测试 | `tests/test_dimensions.py` | 🔴 | key 不可变性 / 预置维度创建 / 级联删除 |
| D1.2 | 🟢GREEN dimensions 表 DDL | `backend/infrastructure/persistence/schema/subculture.sql` | 🟢 | UNIQUE(package_id, key) 约束 |
| D1.3 | 🟢GREEN 预置 10 维度自动创建 | `backend/subculture/services/dimension_service.py` | 🟢 | 导入时创建，跳过已存在 key |
| D1.4 | 🟢GREEN DimensionPanel 组件 | `frontend/src/components/package/DimensionPanel.vue` | 🟢 | 表格展示 + 编辑/删除操作列 |
| D1.5 | 🟢GREEN PackageDetailView 维度 Tab | `frontend/src/views/PackageDetailView.vue` | 🟢 | 三 Tab 切换：文档/维度/依赖图 |
| D1.6 | 🟢GREEN 创建/编辑对话框 | `frontend/src/components/package/DimensionPanel.vue` | 🟢 | key(创建时必填)/label/category/description |
| D1.7 | 🟢GREEN 预置维度删除二次确认 | `frontend/src/components/package/DimensionPanel.vue` | 🟢 | 预置维度删除弹确认框 |

### 阶段二：文档编辑

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| D2.1 | 🔴RED PATCH 文档编辑测试 | `tests/test_documents.py` | 🔴 | content/category/load_triggers 更新 |
| D2.2 | 🟢GREEN PATCH /packages/{id}/docs/{name} | `backend/subculture/routers/documents.py` | 🟢 | content/category/load_triggers 可编辑 |
| D2.3 | 🟢GREEN 编辑后 ChromaDB 重新 embedding | `backend/subculture/services/chroma_store.py` | 🟢 | PATCH 成功后同步更新向量 |
| D2.4 | 🟢GREEN DocViewerView 编辑模式 | `frontend/src/views/DocViewerView.vue` | 🟢 | 阅读/编辑切换 + Markdown textarea |
| D2.5 | 🟢GREEN 保存反馈 toast | `frontend/src/views/DocViewerView.vue` | 🟢 | 成功/失败 toast，不吞错 |

### 阶段三：映射预览

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| D3.1 | 🔴RED 映射预览 API 测试 | `tests/test_packages.py` | 🔴 | 六类映射内容完整性 |
| D3.2 | 🟢GREEN GET /packages/{id}/preview | `backend/subculture/routers/packages.py` | 🟢 | dimensions/chars/plots/taboos/style/review |
| D3.3 | 🟢GREEN NovelManage 创建弹窗预览 | `frontend/src/views/writing/NovelManage.vue` | 🟢 | 选择包后展开预览面板 |
| D3.4 | 🟢GREEN world_info 按维度分组 | `backend/subculture/services/` | 🟢 | rules/items/geography/culture/background |

---

## 依赖顺序

```
D1.1 → D1.2 → D1.3 → D1.4 → D1.5 → D1.6 → D1.7
                                              ↓
D2.1 → D2.2 → D2.3 → D2.4 → D2.5
                              ↓
          D3.1 → D3.2 → D3.3 → D3.4
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 spec.md 提取任务 |
