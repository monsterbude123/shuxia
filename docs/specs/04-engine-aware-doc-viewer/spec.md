# Spec A: 亚文化素材引擎感知 + T2 语义检索

> **状态**: draft → pending approval
> **创建日期**: 2026-06-24
> **关联**: 基于 vision-audit 对 DocViewerView 的评估 + 代码调研

---

## 1. 目标

让亚文化包的文档展示从"静态阅读"升级为"引擎感知"，同时提升写作管线 T2 层的检索质量。

---

## 2. 范围（In Scope）

### P0：DocViewer 引擎感知面板（前端）

- 在 [DocViewerView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/DocViewerView.vue) 右侧元数据面板增加「管线影响」卡片
- 展示当前文档被引擎消费的映射关系：
  - 该文档的 `category` → 映射到 Novel 的哪些字段（taboos / world_info / characters 等）
  - 该文档的 `load_triggers` → 在 T1 层的触发逻辑说明
  - 该文档在写作管线四层门控中的归属层级（T0/T1/T2/T3）
- 数据来源：后端已有的 `/packages/{id}/preview` 端点 + 前端本地推断（category → dimension 映射）

### P1：T2 层从分类查询升级为语义检索（后端）

- 修改 [chapter_writing_nodes.py](file:///d:/workspace/ai-dev/shuxia/backend/engine/graph/chapter_writing_nodes.py) 的 `context_node`
- T2 层当前硬编码 `category IN (physics,faction,technique,geography) LIMIT 2`，改为用 `scene_description` 对 ChromaDB 做语义检索
- 保留分类过滤作为 metadata filter（不丢失分类门控的优势）
- 不可用时降级到现有分类查询

---

## 3. 不在范围（Out of Scope）

- P2：亚文化包 → Novel 双向同步机制（独立 Spec）
- P3：特殊结构（公理/推导/约束）卡片渲染（独立 Spec）
- 修改 Novel 数据模型或 SQL schema
- 修改 manifest.yaml schema
- 修改五维验证算法

---

## 4. 验收标准

### AC-1: DocViewer 管线影响卡片可见

- 打开任意文档的 DocViewer 页面
- 右侧元数据面板出现「管线影响」卡片
- 卡片显示：
  - 「消费层级」：T0/T1/T2/T3 标签
  - 「提取目标」：该文档 category 对应的 Novel 字段名
  - 「触发词」：load_triggers 列表（如有）
- 卡片使用 Naive UI 组件，风格与现有元数据面板一致

### AC-2: preview_mapping 返回引擎消费摘要

- `GET /api/packages/{id}/preview` 返回的 `preview` 对象包含 `doc_engine_mapping` 字段
- `doc_engine_mapping` 为 `{file: {consumed_by: [...], layer: "T0"|"T1"|"T2"|"T3"}}` 结构
- 后端测试覆盖：mock DB 验证映射逻辑

### AC-3: T2 语义检索生效

- `context_node` 在 ChromaDB 可用时，用 `scene_description` 做语义检索
- 检索结果带 category metadata filter
- ChromaDB 不可用时，降级到现有分类查询（行为不变）
- 现有写作管线测试全部通过（不破坏 Mock 模式）

### AC-4: 类型检查 + Lint 通过

- `npm run typecheck` — 0 错误
- `uv run ruff check .` — 0 错误

---

## 5. 文档影响清单

| 文档 | 变更类型 | 说明 |
|------|---------|------|
| `docs/architecture.md` | 更新 | T2 层检索策略变更说明 |
| 无新增文档 | — | 不新建文件 |

---

## 6. 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| T2 语义检索返回结果与分类查询差异大 | LOW | 保留降级路径，不影响现有流程 |
| preview_mapping 新增字段破坏前端 | LOW | 前端做防御性读取 |
| ChromaDB 连接超时拖慢写作管线 | MEDIUM | 已有超时降级逻辑 |
