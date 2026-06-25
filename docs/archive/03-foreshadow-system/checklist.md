# Checklist: 伏笔系统

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新伏笔系统内容
- [ ] `docs/ARCHITECTURE.md` 已反映 foreshadows 表 category 字段

## 实现检查

- [ ] 伏笔 CRUD 全生命周期可用
- [ ] 比例算法正确分配（例: N=100, 卷=40/20/20/15/5）
- [ ] 分类分布比例在 ±5% 容差内
- [ ] 状态机流转正确（planted→triggered→resolved）
- [ ] stats 统计信息准确
- [ ] 播种计划生成按钮可触发 AI 建议
- [ ] 分卷骨架生成后可为该卷生成伏笔计划
- [ ] 伏笔 planted_chapter 超出卷范围时报错
- [ ] 卷级门禁正确检查伏笔比例
- [ ] ForeshadowList 支持三条件过滤
- [ ] ForeshadowPlan 比例图表正确渲染
- [ ] 伏笔详情可编辑状态和关联章节

## 测试门禁

- [ ] `uv run pytest tests/test_foreshadow_system.py` 通过
- [ ] 比例算法测试通过（含边界：N=0, N=1, N=1000）
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] 状态机单向流转守卫正确

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
