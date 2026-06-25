# Checklist: 总纲设计

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新总纲设计管线内容
- [ ] `docs/ARCHITECTURE.md` §6 已反映 PlotDesignGraph 变更

## 实现检查

- [ ] 7 步管线可完整走通，每步 SSE 流式输出
- [ ] 每步人工审阅门禁不可跳过
- [ ] 驳回时附带反馈，重生成使用反馈作为上下文
- [ ] SSE 中断后（用户关闭/token 耗尽）可恢复
- [ ] 总纲生成后自动落库 outlines 表
- [ ] PUT 保存后 GET 返回最新版本
- [ ] DesignOverview 正确展示总纲概要
- [ ] PlotDesign 分步视图流式渲染正常
- [ ] 人工审阅面板三种操作（通过/驳回/编辑）均可执行
- [ ] Markdown 编辑器保存后 outlines 表更新

## 测试门禁

- [ ] `uv run pytest tests/test_outline_design.py` 通过
- [ ] SSE 流式测试通过
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] interrupt_before 门禁正确触发
- [ ] SSE 无内存泄漏

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 从 writing-pipeline §一 拆分独立 |
