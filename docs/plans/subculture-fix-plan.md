# 亚文化模块修复计划 v1.0

> **状态**: approved
> **创建日期**: 2026-06-24
> **关联 Spec**: specs/subculture-pipeline-enhancement/spec.md (Spec B)
> **关联模块**: docs/modules/subculture.md
> **权威参考**: docs/refs/skill-novel-engine/SKILL.md

---

## 1. 诊断总结

### 1.1 当前状态

| 层次 | 状态 | 说明 |
|------|------|------|
| 后端 service 层 | ✅ 代码完整 | import/export/document/validation/graph/embedding 等服务均实现 |
| 后端 router 层 | ✅ 路由已注册 | 6 个 router 在 main.py 已注册 |
| 后端 API 服务 | ✅ ONLINE | 端口 8765 运行中 v0.5.0 |
| 前端 Vue 组件 | ✅ 代码完整 | 7 个亚文化相关视图均已实现，API 调用链完整 |
| 前端 Dev Server | ❌ OFFLINE | 端口 5173 未启动 |
| Embedding API | ❓ 待验证 | 依赖 http://172.18.0.1:1234/v1（Docker 容器 IP），可能不可达 |

### 1.2 "空架子"根因分析

用户看到的"空架子"问题来自以下三个根因：

1. **前端 Dev Server 未启动** → 用户无法通过浏览器访问 UI，看到的是旧缓存或空白页
2. **Embedding API 不可达** → 导入后文档向量化失败，语义搜索降级为子串匹配，分类推断退回 `meta` 兜底
3. **缺乏测试数据** → 即使用户能看到 UI，也没有导入过亚文化包，所有列表/网格都是空态

### 1.3 脏逻辑清单（后续治理）

| 位置 | 问题 | 治理优先级 |
|------|------|-----------|
| `routers/packages.py:api_package_structure()` | 路由层直接操作 DB + 文件 I/O，违反 DDD 分层 | P2 |
| `routers/packages.py:api_reparse_package()` | 路由层直接操作 DB，逻辑链过长 | P2 |
| `routers/documents.py:api_create_doc/api_patch_doc` | 路由层直接操作 DB + manifest.yaml | P2 |

---

## 2. 修复范围

### Phase 1: 基础设施修复（P0 — 先让系统能跑）

| # | 任务 | 文件/命令 | 验收标准 |
|---|------|----------|---------|
| 1.1 | 启动前端 Dev Server | `cd frontend && npm run dev` | 端口 5173 可访问，HomeView 正常渲染 |
| 1.2 | 诊断 Embedding API 可达性 | `curl http://172.18.0.1:1234/v1/models` | 确认 BGE-M3 服务是否可用 |
| 1.3 | 若 Embedding 不可用 → 配置本地降级方案 | `backend/subculture/services/embedding_service.py` | 写入环境变量 `SHUXIA_EMBEDDING_URL` 指向可用服务或使用本地 sentence-transformers |
| 1.4 | 验证后端 API 全链路 | 逐端点 curl 测试 | import → list → detail → validate → search 全部 200 |

### Phase 2: 导入→向量化→索引 全链路（P0）

| # | 任务 | 验收标准 |
|---|------|---------|
| 2.1 | 准备测试亚文化包 | 包含 manifest.yaml + docs/*.md 的合法 ZIP |
| 2.2 | 验证 ZIP 导入流程 | ImportView 上传 → 预览 → 确认导入 → 200 OK |
| 2.3 | 验证文档分类推断 | 导入后分类为 physics/character/culture 等而非全部 meta |
| 2.4 | 验证 ChromaDB 向量化 | 导入后 ChromaDB 中 `pkg_{id}` collection 有文档向量 |
| 2.5 | 验证语义搜索 | DocViewerView 搜索返回语义相关文档 |
| 2.6 | 验证重新解析 | reparse 端点更新分类 + 重建 ChromaDB 索引 |

### Phase 3: UI/UX 验收（P1 — 用户视角逐页检查）

| # | 页面 | 路由 | 验收项 |
|---|------|------|--------|
| 3.1 | HomeView | `/` | 全局统计卡片数据正确、包列表可见、创建 Novel 流程可用 |
| 3.2 | ImportView | `/import` | ZIP 拖拽上传 → 预览 → 确认导入 → 跳转详情页 |
| 3.3 | PackageDetailView | `/packages/:id` | 元数据展示、文档清单按分类折叠、维度管理 CRUD、验证弹窗、导出下载 |
| 3.4 | DocViewerView | `/packages/:id/docs/:docId` | 左栏文档列表搜索、中间 Markdown 渲染、编辑模式保存后内容更新、元数据面板 |
| 3.5 | GraphView | `/packages/:id/graph` | 依赖图正确渲染、布局切换、节点搜索 |
| 3.6 | WorldBuilderView | `/world-builder` | 分步向导完整、导出 ZIP 可被 ImportView 重新导入 |

### Phase 4: 编辑+版本更新（P1）

| # | 任务 | 验收标准 |
|---|------|---------|
| 4.1 | 文档编辑保存后 ChromaDB 更新 | 编辑文档内容 → upsert_documents 被调用 → 搜索反映新内容 |
| 4.2 | 元数据编辑保存 | PackageDetailView 编辑 author/description → PATCH 成功 → 重新加载反映 |
| 4.3 | 包删除级联清理 | 删除包 → packages/documents/categories/dimensions/validations 表清理 + ChromaDB collection 删除 + 文件目录清理 |
| 4.4 | Novel 创建时亚文化包导入 | HomeView 创建 Novel → SubcultureWorldImporter 执行 → taboos/style/characters/world_info 正确写入 |

### Phase 5: E2E 验收（P2 — 截图 + vision-audit）

| # | 场景 | 步骤 |
|---|------|------|
| 5.1 | 导入→查看→编辑→验证→导出 全流程 | Playwright 脚本覆盖完整用户旅程 |
| 5.2 | vision-audit 截图分析 | 对 Phase 3 各页面截图进行视觉审计 |
| 5.3 | 后端日志关联诊断 | 如发现异常，关联后端日志定位根因 |

---

## 3. 不在范围（Out of Scope）

- Spec B 的双向同步功能（需单独 Spec approved）
- 宪法文档特殊结构卡片渲染（P3 需求，需 Spec B approved）
- Router 层脏逻辑重构成 DDD（P2 治理，非本次修复目标）
- 多 Novel 批量同步

---

## 4. 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| Embedding API 完全不可达且无本地替代 | HIGH | 预备 sentence-transformers  API |
| 前端 Dev Server 端口冲突 | LOW | 检查端口占用 |
| 测试数据包格式不兼容 | MEDIUM | 准备最小合法 manifest.yaml 模板 |
| ChromaDB 持久化文件损坏 | LOW | 删除 DATA_DIR/chroma_db 重建 |

---

## 5. 实施顺序

```
Phase 1 (基础设施) → Phase 2 (全链路) → Phase 3 (UI/UX) → Phase 4 (编辑版本) → Phase 5 (E2E)
```

每个 Phase 完成后暂停，确认验收标准通过后再进入下一 Phase。

---

## 6. 文档影响清单

| 文档 | 变更类型 | 说明 |
|------|---------|------|
| `docs/modules/subculture.md` | 更新 | 状态表更新、新增已知问题章节 |
| `docs/architecture.md` | 可能更新 | 若 Embedding 部署方案有变化 |

---

## 7. 参考资料

- Skill Reference: `docs/refs/skill-novel-engine/SKILL.md` — 螺旋门禁模型、维度映射、引擎消费结构
- Module Doc: `docs/modules/subculture.md` — 子模块清单、数据表、前端视图
- Spec B: `specs/subculture-pipeline-enhancement/spec.md` — 双向同步 + 特殊渲染（draft）
- Product Spec: `specs/shu-xia/spec.md` — 55 项功能清单中的亚文化相关项
