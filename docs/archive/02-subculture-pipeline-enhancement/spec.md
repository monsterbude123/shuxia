# Spec B: 亚文化包双向同步 + 特殊结构渲染

> **状态**: draft → pending approval
> **创建日期**: 2026-06-24
> **关联**: Spec A（引擎感知 + T2语义检索）的后续增强

---

## 1. 目标

1. 建立亚文化包 → Novel 双向同步机制，消除一次性导入导致的 stale 数据问题
2. 为亚文化宪法文档的"公理-推导-约束"结构提供专用卡片渲染

---

## 2. 范围（In Scope）

### P2：亚文化包 → Novel 双向同步（后端+前端）

**问题**：`SubcultureWorldImporter.import_to_novel()` 只在创建 Novel 时执行一次。后续修改亚文化包文档后，已关联 Novel 的数据不会更新。

**方案**：
- 新增 `novel_packages` 关联记录（或复用 `novels.subculture_package_id`）
- `PackageDetailView` 增加「同步到 Novel」按钮
- 后端新增 `POST /api/packages/{id}/sync-to-novel/{novel_id}` 端点
- 重新执行 importer 逻辑，覆盖更新 taboos/style_convention/characters/world_info/foreshadows
- 同步后前端提示变更摘要（新增/修改/删除）

### P3：特殊结构卡片渲染（前端）

**问题**：亚文化宪法文档的典型结构（公理编号、陈述、推导、约束）在纯 Markdown 表格中可读性差。

**方案**：在 Markdown 渲染层识别 `### 公理X` + `**陈述：**` + `**推导：**` + `**约束：**` 模式，渲染为折叠卡片：
- 公理标题 + 严重级别 Tag（hard/soft/style）
- 折叠内容区：陈述 → 推导 → 约束，三栏布局
- 不改变 Markdown AST，仅在渲染层添加 CSS 样式

---

## 3. 不在范围（Out of Scope）

- 多 Novel 批量同步
- 冲突解决策略（第一版覆盖即可）
- 非宪法类文档的特殊渲染（仅处理公理模式）
- 修改 Markdown 解析器（marked）本身

---

## 4. 验收标准

### AC-1: 同步按钮可见且可用
- PackageDetailView 顶部出现「同步到 Novel」下拉按钮
- 列出关联的 Novel 列表
- 点击后触发同步，loading 状态 + 完成提示

### AC-2: 同步后数据正确更新
- 修改包内 physics 文档后同步，novel.taboos 反映新内容
- 新增 character 文档后同步，novel.characters 包含新角色
- 删除文档后同步，novel 对应数据移除

### AC-3: 特殊结构卡片渲染
- 包含"公理X" + "陈述/推导/约束"的文档，渲染为折叠卡片
- 卡片显示公理标题 + 级别标签
- 展开后三栏展示陈述/推导/约束
- 非匹配内容保持原 Markdown 渲染

### AC-4: typecheck + lint
- `npm run typecheck` — 0 错误
- `uv run ruff check .` — 变更文件 0 错误

---

## 5. 文档影响清单

| 文档 | 变更类型 | 说明 |
|------|---------|------|
| `docs/architecture.md` | 更新 | 双向同步流程 + novel_packages 关联 |
| `docs/modules/subculture.md` | 新增 | 同步服务说明 |

---

## 6. 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| 同步覆盖导致用户手动编辑丢失 | MEDIUM | 同步前展示 diff 预览，用户确认 |
| 特殊结构正则匹配误判 | LOW | 限定 `### 公理` 前缀 + 必需字段完整性检查 |
