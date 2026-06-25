# Checklist: 上下文引擎

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新上下文引擎内容
- [ ] `docs/ARCHITECTURE.md` 已反映 context 模块

## 实现检查

### T0 硬约束
- [ ] T0 层总是最先构建，内容不可裁剪
- [ ] taboos 从 novels.taboos 正确加载
- [ ] 角色锚点从 novels.characters 正确提取
- [ ] 宪法公理从 world_info 正确分组

### T1 触发匹配
- [ ] 触发词注册表 CRUD 正常
- [ ] 匹配时三种 context_mode 正确生效
- [ ] 高优先级触发词优先占用 token 预算

### T2 分类门控
- [ ] 每类独立搜索正确执行
- [ ] 搜索结果按 score 降序排列
- [ ] 去重逻辑正确（同文档不重复返回）
- [ ] 相似度低于阈值的结果被过滤

### T3 动态填充
- [ ] T3 层正确引用 chapter_drafts 前文摘要
- [ ] 未回收伏笔全部注入
- [ ] 弧光进度匹配当前章号前后事件
- [ ] token 预算超限时按优先级裁剪

### 分类门控配置
- [ ] 分类门控配置可读写
- [ ] 配置变更即时生效

## 测试门禁

- [ ] `uv run pytest tests/test_context_engine.py` 通过
- [ ] token 预算超限场景测试通过
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] 四层构建无重复文档

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
