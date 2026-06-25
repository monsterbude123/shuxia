# Checklist: 概念注册表与术语红线系统

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/subculture.md` 已更新注册表内容
- [ ] `docs/ARCHITECTURE.md` 已反映概念路由
- [ ] `docs/specs/term-redline-accuracy/spec.md` 已更新三层数据源版本

## 实现检查

### 概念注册表
- [ ] 概念注册表 YAML 可导入/导出/编辑
- [ ] 术语红线扫描通过 check.py 三层数据源
- [ ] 废弃别名匹配 100% 准确（无假阳性/假阴性）
- [ ] 标点引号豁免规则正确
- [ ] 概念校验端点返回 orphan/duplicate/broken_ref/alias_conflict
- [ ] 涟漪传播依赖图可从概念 related 字段自动构建

### 血缘追踪
- [ ] author_seed 类型概念不可被 AI 修改
- [ ] worldbuilding 类型可修订但需记录推导链
- [ ] constitutional 类型修改需启动修宪流程
- [ ] experimental_{id} 类型可追溯创意吸收历史

### 违规分拣
- [ ] R1 标点引号豁免正确
- [ ] R2 代码块豁免正确
- [ ] R3 废弃别名匹配正确
- [ ] R4 正则模式匹配正确

## 测试门禁

- [ ] `uv run pytest tests/test_concepts.py` 通过
- [ ] `uv run pytest tests/test_term_scanner.py` 通过
- [ ] `uv run pytest tests/test_concept_graph.py` 通过
- [ ] 100 条标注测试集准确率达标

## 审查门禁

- [ ] YAML Schema 校验无遗漏字段
- [ ] 递归 related 遍历无边循环
- [ ] 前端搜索性能可接受

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
