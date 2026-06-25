# Checklist: 菜单重构 + 文档系统对齐

> **来源 Spec**: `docs/specs/novel-engine-alignment/spec.md` v0.1.0

## 功能验收（对应 Spec §7.1）

- [x] 全局菜单项按 P0→P1→P2→P3→P4 顺序排列，有阶段标签
- [x] 每个阶段节点显示门禁状态（PASS/CONDITIONAL/FAIL/LOCKED）
- [x] 未选择作品时菜单仍可正常展示，点击阶段跳转到选书页面
- [x] SidebarTree 分组标签包含阶段名（P0·总纲, P1·分卷, P0·世界观 等）
- [x] `docs/workflows/` 目录存在，含 6 个阶段文档 + README
- [x] 现有路由全部保持可用（navigate 函数用 MAP 兼容所有 key）

## 非功能验收（对应 Spec §7.2）

- [x] App.vue 类型检查通过（移除未使用的 Upload 导入）
- [ ] 全项目 typecheck — 存在 36 个预存错误（非本次引入）
- [ ] Lint — ESLint 配置问题（非本次引入）

## 文档一致性

- [x] `docs/workflows/` 7 个文档全部生成
- [x] 文档内容从 `docs/refs/skill-novel-engine/` 提取门禁协议和引擎结构
- [x] 每个工作流文档含操作入口（对应书侠前端导航）
- [x] Spec 状态已更新为 implemented

## 变更文件

| 文件 | 变更类型 | 说明 |
|------|---------|------|
| `frontend/src/App.vue` | 修改 | 菜单重构为 P0-P4 流水线 + 门禁徽章 |
| `frontend/src/components/layout/SidebarTree.vue` | 修改 | 分组标签加阶段前缀 |
| `docs/workflows/README.md` | 新建 | 工作流总览 |
| `docs/workflows/P0_沙盒定义.md` | 新建 | P0 阶段指南 |
| `docs/workflows/P1_骨架搭建.md` | 新建 | P1 阶段指南 |
| `docs/workflows/P2_剧情编织.md` | 新建 | P2 阶段指南 |
| `docs/workflows/P3_细节降噪.md` | 新建 | P3 阶段指南 |
| `docs/workflows/P4_全局润色.md` | 新建 | P4 阶段指南 |
| `docs/workflows/W_ONBOARD_新会话接入.md` | 新建 | 会话接入协议 |
| `docs/specs/novel-engine-alignment/spec.md` | 修改 | 状态 → approved |
| `docs/specs/novel-engine-alignment/tasks.md` | 新建 | 任务清单 |
