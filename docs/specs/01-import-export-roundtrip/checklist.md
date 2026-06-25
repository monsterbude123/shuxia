# Checklist: 导入导出往返一致性与安全加固

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/subculture.md` 已更新导入导出板块
- [ ] `docs/ARCHITECTURE.md` §5.4 已反映安全加固变更

## 实现检查

### Roundtrip 一致性
- [ ] 往返一致性测试通过（test_roundtrip.py）
- [ ] import_time 字段在导出时正确排除
- [ ] ZIP 内文件顺序稳定（按字母序）

### 安全加固
- [ ] 软链接/硬链接跳过并记录 warning
- [ ] 加密 ZIP 拒绝
- [ ] 嵌套 ZIP 拒绝
- [ ] 导入中断时清理半成品目录
- [ ] ZIP > 100MB 拒绝
- [ ] 解压炸弹防护
- [ ] 路径穿越防护
- [ ] 文件数 > 5000 拒绝

### 前端
- [ ] 导入错误展示 details 字段
- [ ] warning 列表可展开

## 测试门禁

- [ ] `uv run pytest tests/test_roundtrip.py` 通过
- [ ] `uv run pytest tests/test_import_security.py` 通过
- [ ] 多种 PlotPilot 兼容包 roundtrip 验证

## 审查门禁

- [ ] 路径穿越防护已加固
- [ ] 解压炸弹防护有效
- [ ] 所有风险场景已覆盖测试

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
