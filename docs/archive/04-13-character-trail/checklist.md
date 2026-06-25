# Checklist: 角色动线

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新动线内容
- [ ] `docs/ARCHITECTURE.md` 已反映 character_trails 表字段

## 实现检查

- [ ] 情绪曲线正确渲染（横轴章号/纵轴情绪值）
- [ ] 位置色带按 location_key 颜色映射
- [ ] 节点 tooltip 显示完整信息
- [ ] 多角色叠加对比曲线可区分
- [ ] 节点可拖拽调整情绪值
- [ ] 拖拽后数据持久化
- [ ] 情绪值范围 -10 ~ +10 校验
- [ ] 颜色映射正确
- [ ] TrailView 正确渲染复合图表
- [ ] 角色选择器支持多选叠加
- [ ] TrailEditor 表格可编辑（位置/情绪/动作）

## 测试门禁

- [ ] `uv run pytest tests/test_character_trail.py` 通过
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] 情绪值范围校验守卫正确

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
