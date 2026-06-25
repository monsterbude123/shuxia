# Checklist: 章节规划

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新章节规划内容
- [ ] `docs/ARCHITECTURE.md` 已反映 plan_data 字段

## 实现检查

- [ ] 8 维模板每章可独立编辑和保存
- [ ] AI 预填充按钮可一键填入 8 维
- [ ] 伏笔操作标记可关联到已注册伏笔
- [ ] 埋设操作可创建新伏笔
- [ ] 推进/回收操作正确更新伏笔状态
- [ ] 章结尾可能性枚举列表可用（3-5 个候选）
- [ ] 选择候选后下章规划的 AI 预填充参考该方向
- [ ] 赢面公式 PASS：主角能力/关系/线索至少一项有进展
- [ ] 伏笔覆盖度 ≥ 70%（调用 foreshadow stats）
- [ ] 冲突密度 ≥ 1（plot.conflict 非空）
- [ ] 门禁不通过退回 ChapterPlan 补充
- [ ] 门禁状态指示灯实时更新（红/黄/绿）

## 测试门禁

- [ ] `uv run pytest tests/test_chapter_plan.py` 通过
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] 门禁三项检查全覆盖

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 从 writing-pipeline §四 拆分独立 |
