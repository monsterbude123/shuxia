# Checklist: 小说管理

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新 novels 管理内容
- [ ] `docs/ARCHITECTURE.md` §4 已反映 novels 路由变更

## 实现检查

### 小说 CRUD
- [ ] 三步创建表单可完整走通，校验失败有明确提示
- [ ] 创建后 novels 表正确导入 taboos/style_convention/world_info
- [ ] 列表/详情/更新/删除 API 全通过
- [ ] 删除小说后所有级联数据（outlines/chapters/arcs 等）同步清除
- [ ] title 为空的请求返回 422

### 映射预览
- [ ] 创建小说 Step 2 中，选择亚文化包后映射预览可展开
- [ ] 预览面板展示六类映射内容（调用 GET /packages/{pkg_id}/preview）
- [ ] world_info 按维度 key 正确分组

### 题材包选择联动
- [ ] 题材包列表从 genre-packs 配置加载
- [ ] 选择题材包后摘要面板实时更新
- [ ] 创建小说后 genre_pack_id 正确写入

## 测试门禁

- [ ] `uv run pytest tests/test_novels.py` 通过
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] 级联删除无残留数据
- [ ] 外键约束正确生效

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
