# Checklist: 五维验证算法可测试化

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/subculture.md` 已更新验证板块
- [ ] `docs/ARCHITECTURE.md` §6 已反映模块拆分变更
- [ ] 新模块文档：scoring.py / term_scanner.py / ref_parser.py

## 实现检查

### 模块拆分
- [ ] 评分逻辑拆为 `scoring.py` 纯函数模块
- [ ] 术语扫描拆为 `term_scanner.py` 独立模块
- [ ] 引用解析拆为 `ref_parser.py` 独立模块
- [ ] validation_service.py 改为组合上述三模块
- [ ] 评分逻辑与 DB/文件 I/O 解耦

### 测试补齐
- [ ] 100 条标注测试数据集就位
- [ ] 循环引用/自引用检测已添加
- [ ] 测试覆盖率 ≥ 98%
- [ ] 固定输入 → 固定输出 snapshot 测试

### 可解释性
- [ ] 评分返回明细而非单分数
- [ ] 验证结果可回归对比

## 测试门禁

- [ ] `uv run pytest tests/test_scoring.py` 通过
- [ ] `uv run pytest tests/test_term_scanner.py` 通过
- [ ] `uv run pytest tests/test_ref_parser.py` 通过
- [ ] `uv run pytest tests/test_services.py` 通过
- [ ] 覆盖率 ≥ 98%

## 审查门禁

- [ ] 纯函数模块无副作用
- [ ] 组合模式解耦正确
- [ ] 无循环导入

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
