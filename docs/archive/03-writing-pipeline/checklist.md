# Checklist: 剧情编排管线 — 总门禁

> 版本: v0.2 | 日期: 2026-06-23 | 来源: spec.md v0.2

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新子 spec 索引
- [ ] `docs/architecture.md` 已反映管线拆分
- [ ] 所有子 spec 的 spec.md 状态已更新

## 阶段门禁链

| Phase | 子 Spec | 门禁通过 |
|-------|---------|----------|
| P0 | novel-management | [ ] 小说创建 + 映射预览完成 |
| P1 | outline-design | [ ] 总纲设计 + 人工审阅 PASS |
| P1 | volume-skeleton | [ ] 分卷骨架 + 角色分配矩阵完成 |
| P2 | foreshadow-system | [ ] 伏笔覆盖度 ≥ 70% |
| P2 | character-arc | [ ] 弧光章号一致性验证 PASS |
| P2 | chapter-plan | [ ] WinFormula 门禁 PASS |
| P3 | chapter-writing | [ ] DOC SYNC GATE + 审查 PASS |

## 子 Spec 门禁

每个子 spec 的详细验收门禁见各自的 checklist.md：
- `novel-management/checklist.md`
- `outline-design/checklist.md`
- `volume-skeleton/checklist.md`
- `foreshadow-system/checklist.md`
- `character-arc/checklist.md`
- `chapter-plan/checklist.md`
- `chapter-writing/checklist.md`
- `context-engine/checklist.md`
- `review-system/checklist.md`
- `audit-system/checklist.md`

## 全局测试

- [ ] 完整创作链路 E2E 测试通过（novel → outline → volume → arc → plan → chapter）
- [ ] 螺旋门禁链全 PASS

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.2 | 拆分为子 spec 门禁索引入口 |
| 2026-06-23 | v0.1 | 初始创建 |
