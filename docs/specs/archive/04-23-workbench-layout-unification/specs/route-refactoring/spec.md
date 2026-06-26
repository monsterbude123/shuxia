# Spec — 路由改造

> **关联 Proposal**: [../../proposal.md](../../proposal.md)
> **创建**: 2026-06-25
> **编号体系**: L0-L4，续自 04-22（L4:200+），本 capability 起始 L4-209

---

## ADDED Requirements

### [L4-209] Requirement: `/writing/:novelId` 根据用户偏好加载双模式之一

#### Scenario: 动态路由加载用户偏好模式

- **WHEN** 用户访问 `/writing/:novelId`（如 `/writing/novel-abc`）
- **THEN** 系统 SHALL 读取 `localStorage.shuxia-workbench-mode` 决定加载便利模式或专家模式
- **AND** SHALL NOT 渲染 `WritingWorkspaceView.vue` 卡片入口页
- **AND** novelId SHALL 正确传递到对应模式组件的 props 或 route params

#### Scenario: 未设置偏好时默认加载便利模式

- **WHEN** 用户首次访问 `/writing/:novelId` 且 localStorage 中无 `shuxia-workbench-mode`
- **THEN** 系统 SHALL 默认加载便利模式（Convenience Mode）

#### Scenario: 所有写作子路由仍正常工作

- **WHEN** 用户访问 `/writing/:novelId/chapter/:chapterNum` 或 `/writing/design/:novelId` 等子路由
- **THEN** 原有子路由 SHALL 不受影响，正常渲染对应视图

---

### [L4-210] Requirement: 卡片入口页迁移到新路由

#### Scenario: 卡片入口页从独立路由访问

- **WHEN** 用户访问 `/writing/:novelId/home`
- **THEN** 系统 SHALL 渲染 `WritingWorkspaceView.vue` 卡片入口页
- **AND** 页面 SHALL 包含所有原有卡片入口（剧情设计/分卷骨架/角色管理/开始写作等）

#### Scenario: 旧路由 `/writing/:novelId` 不再渲染卡片入口

- **WHEN** 用户访问 `/writing/:novelId`
- **THEN** 系统 SHALL NOT 渲染卡片入口页
- **AND** 卡片入口页 SHALL 仅通过 `/writing/:novelId/home` 访问

#### Scenario: 工作台内提供跳转到卡片入口的途径

- **WHEN** 用户在便利模式或专家模式下
- **THEN** SHALL 提供跳转到 `/writing/:novelId/home` 的入口按钮
- **AND** 按钮标签 SHALL 为"写作概览"或等效中文

---

### [L4-211] Requirement: 路由守卫适配新路由结构

#### Scenario: `/writing/:novelId` 双模式路由受守卫保护

- **WHEN** 用户访问 `/writing/:novelId`（便利模式或专家模式）
- **THEN** 路由守卫 SHALL 检查 `novelId` 存在性
- **AND** 若 novelId 缺失 SHALL 重定向到 `/writing/novels`

#### Scenario: writing 子路由守卫保持原有逻辑

- **WHEN** 用户访问 `/writing/design/:novelId` 等子路由
- **THEN** 路由守卫 SHALL 保持原有逻辑（检查 novelId → 缺失则跳转 novel 管理页）

#### Scenario: `/writing/:novelId/home` 不受守卫误拦截

- **WHEN** 用户访问 `/writing/:novelId/home`
- **THEN** 路由守卫 SHALL 正确放行（不因 "home" 不是数字 novelId 而误判）

---

### [L4-212] Requirement: 路由别名和重定向保留

#### Scenario: `/workbench` 别名重定向到便利模式默认视图

- **WHEN** 用户访问 `/workbench`
- **THEN** 系统 SHALL 重定向到 `/writing/novels`（便利模式默认视图）

#### Scenario: `/workbench-trae` 重定向保留

- **WHEN** 用户访问 `/workbench-trae`
- **THEN** 系统 SHALL 重定向到 `/workbench-unified`

#### Scenario: `/workbench-unified` 加载专家模式（跳过模式检测）

- **WHEN** 用户访问 `/workbench-unified`
- **THEN** 系统 SHALL 直接加载专家模式，跳过 `localStorage.shuxia-workbench-mode` 检测

---

### [L4-213] Requirement: 首页「进入工作台 →」按钮跳转到便利模式

#### Scenario: 首页 CTA 按钮跳转目标

- **WHEN** 用户在首页（/）点击「进入工作台 →」按钮
- **THEN** 系统 SHALL 导航到 `/writing/novels`（便利模式默认视图）
- **AND** 若用户之前设置过偏好模式，首页按钮 SHALL 仍然跳转到 `/writing/novels`（便利模式为统一入口）

---

### [L4-214] Requirement: 模式 Switch 控件在所有路由下可见

#### Scenario: 便利模式/专家模式切换控件全局可见

- **WHEN** 用户在 `/writing/:novelId`、`/workbench-unified`、`/writing/:novelId/home` 等任意工作台相关路由
- **THEN** 系统 SHALL 渲染模式切换 Switch 控件（便利 ⇄ 专家）
- **AND** 切换时 SHALL 更新 `localStorage.shuxia-workbench-mode` 并即时生效

#### Scenario: Switch 控件不在非工作台页面出现

- **WHEN** 用户在 `/writing/novels`（小说列表）、首页 `/` 等非工作台页面
- **THEN** 系统 SHALL NOT 渲染模式切换 Switch 控件

---

## 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| E2E 测试中硬编码 `/writing/:novelId` 的断言需更新 | MEDIUM | 先定位所有相关测试用例，逐一定位后修改预期 |
| 现有链接/导航可能指向 `/writing/:novelId` 期望看到卡片页 | LOW | `/writing/:novelId/home` 作为显式卡片入口，原链接改为指向 `/home` 子路由 |
| `shuxia-workbench-mode` 与旧版 `shuxia-workbench-layout` 并存 | LOW | 首次加载时检测旧 key，若存在则迁移到新 key 并删除旧值 |
