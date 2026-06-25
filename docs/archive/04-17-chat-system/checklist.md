# Checklist: 对话系统

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新对话系统内容
- [ ] `docs/ARCHITECTURE.md` 已反映 chat_logs 表字段更新

## 实现检查

- [ ] session_id 正确分组
- [ ] 不同类型的 session 不混淆
- [ ] session 列表按 last_message_at 倒序
- [ ] ChatHistory 面板分页加载正常
- [ ] 虚拟滚动在 1000+ 条记录时流畅
- [ ] 聊天气泡风格正确区分 user/assistant

## 测试门禁

- [ ] `uv run pytest tests/test_chat_system.py` 通过
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] 分页边界测试通过

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
