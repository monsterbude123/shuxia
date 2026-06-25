# Checklist: 亚文化维度管理与知识映射

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/subculture.md` 已更新版本号 + 维度 CRUD 内容
- [ ] `docs/ARCHITECTURE.md` §5 已反映 dimensions 表变更
- [ ] 新模块文档已创建（DimensionPanel / DocViewerView 编辑模式）

## 实现检查

### 维度 CRUD
- [ ] 维度 CRUD 全生命周期测试通过
- [ ] key 不可变性校验：PUT 修改 key 返回 409
- [ ] 删除维度后关联的 Novel 不受影响
- [ ] PackageDetailView 三 Tab 正常切换：文档/维度/依赖图
- [ ] 预置维度删除二次确认弹窗正常

### 文档编辑
- [ ] PATCH 端点可更新 content / category / load_triggers
- [ ] 编辑后 ChromaDB 向量自动刷新
- [ ] 编辑模式下 category 和 load_triggers 可独立修改
- [ ] 保存失败时前端有 toast 提示，不吞错

### 映射预览
- [ ] 创建 Novel 弹窗中，选择亚文化包后映射预览可展开
- [ ] 预览面板显示六类映射内容
- [ ] world_info 按维度 key 分组（rules/items/geography/culture/background）

## 测试门禁

- [ ] `uv run pytest tests/test_dimensions.py` 通过
- [ ] `uv run pytest tests/test_documents.py` 通过
- [ ] `uv run pytest tests/test_packages.py` 通过
- [ ] 前端手动验证：维度 CRUD 全流程
- [ ] 前端手动验证：映射预览展开正确

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] 无 console.log 残留
- [ ] 无 SQL 注入风险（参数化查询）

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
