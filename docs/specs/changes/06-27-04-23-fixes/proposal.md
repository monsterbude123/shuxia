# Proposal — 04-23 UI/UX 验证问题修复

> **来源**: [04-23-ui-ux-validation-2026-06-26.md](../../../validation-reports/04-23-ui-ux-validation-2026-06-26.md)
> **创建**: 2026-06-26
> **关联变更**: 04-22-workbench-integration-final, 04-23-workbench-layout-unification
> **状态**: 🚧 进行中

---

## Why

04-23 双模式改造在 tasks.md 标记为完成，但真实 UI/UX 浏览器操作发现 22 项问题（5 P0 严重 BUG、10 P1 明显问题、7 P2 边界态）。这是典型的"虚假完成"场景：代码审查通过 ≠ 真实交互可用。

## What

按优先级修复 22 项问题：
- **P0**（5 项）：阻塞任何发版，核心交互路径完全不工作
- **P1**（10 项）：严重影响用户体验（拼写错误、重复展示、spec 违规）
- **P2**（7 项）：边界态，可延后但建议一并修复

## Capabilities

| 编号 | 能力 | 范围 |
|------|------|------|
| L4-CAP1 | 侧栏导航响应 | 修复 9 个 menuitem 点击无响应 |
| L4-CAP2 | 模式切换路由同步 | 修复 WorkbenchModeSwitch 切换不切路由 |
| L4-CAP3 | 路由参数一致性 | 修复 novelId undefined 跳转 |
| L4-CAP4 | 入口语义统一 | 修复首页"全部 →"语义模糊、重复入口 |
| L4-CAP5 | 拼写与文案规范 | 修复 5 处拼写错误和 fallback 字符串 |
| L4-CAP6 | ModeTabs spec 合规 | 移除 spec 明确禁止的 2 个 tab |
| L4-CAP7 | 重复信息去重 | 修复 KPI / 状态信息重复展示 |
| L4-CAP8 | 边界态优化 | 修复字数显示、ImportView 空旷、分类节点不可点 |

## Non-Goals

- ❌ 04-23 spec 撤回重做（用户决定 P0+P1+P2 全部修复而非重做）
- ❌ 04-22/04-23 spec 归档到 archive/（用户决定等下一轮验收确认后再归档）
- ❌ 新增功能（如 06-26-subculture-ux-refactor 跳过交接的内容）
- ❌ 后端 API 重构

## Acceptance Criteria

- [ ] 5 项 P0 全部修复，浏览器实测确认
- [ ] 10 项 P1 全部修复
- [ ] 7 项 P2 全部修复或明确标记 known-issue
- [ ] `npm run typecheck` 0 错误
- [ ] `npm run build` 0 错误
- [ ] `npm run test:e2e` 全量通过
- [ ] integrated_browser 真实操作验证 22 项问题全部消失
- [ ] 验证报告更新（追加修复确认章节）

## 风险

| 风险 | 缓解 |
|------|------|
| 修改 useWorkbenchMode 影响所有 mode 切换路径 | 仅修复 toggleMode 路由同步，保留 ref 切换逻辑 |
| 修改 App.vue 侧栏 MAP 影响多个菜单项 | MAP 集中在一处，回归测试覆盖所有 menuitem |
| 修改 spec.md 引用计数 22 处 | 修复追踪表（tasks.md）集中管理 |

---

## Round 2 — 工作台 11 项顽固 UI/UX 问题（W01-W11）

> **创建**: 2026-06-26 | **来源**: 用户实际操作反馈

### Why

Round 1 修复了 22 项问题中的 15 项，但用户进一步操作工作台后反馈 11 个新顽固问题。这些问题集中在 ModeTabs 矩阵（含死 code tab）、面板折叠缺失、终端未连后端 WS、缺模型配置页、缺 Skill CRUD 入口等核心交互路径。

### What

一 PR 全量解决 11 项问题（W01-W11），按依赖关系 7 个提交分组实施：
M1(后端WS+模型API) → M2(删code+路由+图标) → M3(视图层DocBrowser/AgentInspector/PipelineView) → M4(折叠抽象) → M5(终端WS+模式接入) → M6(Skill入口+文档) → M7(tasks勾选+审计)

| # | 问题 | 等级 | 概述 |
|---|------|------|------|
| W01 | 代码tab多余 | P0 | 删除无效 code mode |
| W02 | 智能体布局错误 | P0 | agent mode 右栏用 AgentInspector |
| W03 | 文档tab内容不对 | P0 | 新建 DocBrowserView (章节树+预览) |
| W04 | 终端功能有问题 | P0 | 前后端 WS 协同 |
| W05 | 缺模型配置页 | P0 | 新路由 + ModelSettings |
| W06 | 窗口按钮作用不明 | P1 | lucide 图标 + aria-label |
| W07 | 便利/专家切换无反应 | P1 | useWorkbenchMode 接入 |
| W08 | 面板折叠缺失 | P1 | PanelHeaderCollapse 抽象 |
| W09 | 终端管线显示错误 | P0 | 统一 PipelineView |
| W10 | 编辑器4列布局混乱 | P0 | editor mode 右栏仅显示 inspector |
| W11 | Skill CRUD 未操作 | P0 | 跳转入口到 /settings/skills |

### Non-Goals（Round 2 不做）

- ❌ 新增亚文化 UX 重构（06-26-subculture-ux-redesign 已跳过）
- ❌ 重构 SkillManager 状态机（仅加跳转入口）
- ❌ 实现真 shell PTY（WS 透传即可，未来 V2）

---

**创建人**: Goal Pursuer
**关联任务**: [tasks.md](./tasks.md)
**关联 spec**: [bug-fixes/spec.md](./specs/bug-fixes/spec.md)
