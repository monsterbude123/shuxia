# Tasks: 菜单重构 + 文档系统对齐

> **来源 Spec**: `docs/specs/novel-engine-alignment/spec.md` v0.1.0
> **生成时间**: 2026-06-24

## Phase 1: DOC SYNC GATE — 文档影响清单

### Task 1.1: 更新模块文档 (5 min)
- **目标**: 更新 docs/modules/engine.md 反映菜单流水线变更
- **输入**: spec.md §5 菜单配置
- **输出**: engine.md 版本号 + 变更记录
- **文件**: `docs/modules/engine.md`
- **验证**: 文档提到 P0-P4 流水线菜单

### Task 1.2: 确认现有文档不需要额外修改 (2 min)
- **目标**: 确认 interfaces.md, subculture.md, infrastructure.md 不受本次影响
- **输出**: 确认无需变更 (本次仅前端菜单 + 新增工作流文档)

---

## Phase 2: 前端菜单重构

### Task 2.1: 重构 App.vue 全局菜单 (15 min)
- **目标**: 将 menuOptions 从功能分组改为 P0-P4 流水线分组
- **文件**: `frontend/src/App.vue`
- **变更**:
  - 替换 menuOptions (L158-175) 为 P0-P4 阶段菜单 + 首页 + 亚文化包 + 设置
  - 新增 gateStatus 徽章渲染函数
  - 更新 navigate() 支持新菜单 key
  - 新增图标导入 CheckCircle, Activity, BarChart3
- **Spec 引用**: §5, BR-01, BR-02, BR-03

### Task 2.2: 重构 SidebarTree.vue 分组标签 (10 min)
- **目标**: 分组标签加阶段前缀 (P0·世界观, P1·分卷 等)
- **文件**: `frontend/src/components/layout/SidebarTree.vue`
- **变更**: 更新 7 个分组 label
- **Spec 引用**: §7.1 (G-02)

---

## Phase 3: 文档系统补齐

### Task 3.1: 创建 docs/workflows/README.md (10 min)
- **目标**: 工作流总览 + 文档索引
- **文件**: `docs/workflows/README.md`
- **Spec 引用**: §6

### Task 3.2: 创建 P0-P4 + W_ONBOARD 工作流文档 (20 min)
- **目标**: 6 个阶段工作流文档
- **文件**: `docs/workflows/P0_沙盒定义.md` ~ `P4_全局润色.md`, `W_ONBOARD_新会话接入.md`
- **内容**: 从 `docs/refs/skill-novel-engine/workflows/` 提取核心指南
- **Spec 引用**: §6

---

## Phase 4: 验证

### Task 4.1: 类型检查 + Lint (3 min)
- **命令**: `npm run typecheck && npm run lint`
- **Spec 引用**: §7.2

### Task 4.2: E2E 冒烟测试 (5 min)
- **命令**: `npx playwright test --grep "@smoke"`
- **Spec 引用**: §7.2
