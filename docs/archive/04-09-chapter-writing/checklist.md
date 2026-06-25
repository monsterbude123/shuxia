# Checklist: 章节写作

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新章节写作管线内容
- [ ] `docs/ARCHITECTURE.md` 已反映 ChapterWritingGraph

## 实现检查

### 数据模型
- [ ] chapters 表 CRUD 正确
- [ ] chapter_drafts 版本递增正确
- [ ] chapter_reviews 审查记录完整

### 10 步管线
- [ ] T0 硬约束正确加载（taboos + 角色锚点）
- [ ] T1 触发匹配正确关联文档
- [ ] T2 分类门控按维度正确搜索
- [ ] T3 动态填充上下文正确注入到生成提示词
- [ ] 正文 SSE 流式生成正常
- [ ] 6 维审查结果正确写入 chapter_reviews

### 断点续写
- [ ] 中断后恢复不丢上下文
- [ ] 恢复后从正确步骤继续
- [ ] 检查点数据损坏时回退到上一个有效检查点

### 修正循环
- [ ] 5 轮修正循环正确计数
- [ ] 每轮修正后审查结果写入 chapter_reviews
- [ ] 5 轮后自动标记 status='reviewing' + 人工接管提示

### DOC SYNC GATE
- [ ] DOC SYNC GATE 三项检查齐全
- [ ] 任何一项不通过则阻止定稿
- [ ] 门禁结果在前端可见

## 测试门禁

- [ ] `uv run pytest tests/test_chapter_writing.py` 通过
- [ ] SSE 流式测试通过
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] LangGraph checkpoint 保存/恢复验证
- [ ] 5 轮修正上限守卫正确

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
