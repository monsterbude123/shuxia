# Checklist: 分卷骨架

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新分卷骨架内容
- [ ] `docs/ARCHITECTURE.md` 已反映 volume_skeletons/chapter_cast 表

## 实现检查

- [ ] 分卷骨架可生成/查看/编辑
- [ ] 章节拖拽排序后 position_index 正确更新
- [ ] 排序变更持久化到 volume_skeletons.chapter_sequence
- [ ] 拖拽排序前端流畅（≤ 100 章列表无卡顿）
- [ ] 矩阵开关交互正常（点击切换 role）
- [ ] 行列计数实时更新
- [ ] 主要角色长期未出场时黄色提醒
- [ ] AI 角色分配建议可一键应用
- [ ] 主题句为空时标红
- [ ] 相邻卷主题重复时标红
- [ ] hook_end 为空时标黄
- [ ] 无高潮章时标黄
- [ ] VolumeDesignView 正确渲染卷/部/章三级结构
- [ ] CastAssignView 矩阵正常渲染，开关交互正常

## 测试门禁

- [ ] `uv run pytest tests/test_volume_skeleton.py` 通过
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] 唯一约束正确生效
- [ ] 外键级联删除正确

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 从 writing-pipeline §二 拆分独立 |
