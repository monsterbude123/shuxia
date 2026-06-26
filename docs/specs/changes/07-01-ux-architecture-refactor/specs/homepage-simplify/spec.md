# homepage-simplify

> L2-160
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C7
> 关联变更: 06-27-fix tasks.md（U03 / U04 / U07 已修复）
> 状态: draft
> 类型: MODIFIED

`HomeView.vue` SHALL 移除剩余的"创建作品"表单（与 `NovelManage` 重复）和"导入包"卡片（与 `ImportView` 重复），保留欢迎语 + 快捷入口（去重后）+ 侧栏 3 KPI。**业务价值**：首页聚焦"导航中枢"职责，避免与下游页功能堆砌重复；用户从首页直达下游页（书目管理 / 导入 / 库），减少"在首页做半截操作"的认知割裂。

## MODIFIED Requirements

### Requirement: HomeView 移除"创建作品"表单

> 来源: frontend/src/views/HomeView.vue（含创建作品表单，与 NovelManage 重复）
> 变更: 移除首页创建作品表单

#### Scenario: 表单不再渲染

- **GIVEN** 用户位于 `/`（首页）
- **WHEN** HomeView 渲染
- **THEN** SHALL NOT 渲染"创建作品"表单（输入框 + 提交按钮）
- **AND** SHALL 仅显示"创建作品"按钮（跳转 `/writing/novels`）
- **AND** SHALL NOT 出现"作品名"输入框、"类型"选择器、"目标字数"输入框

#### Scenario: 跳转兜底

- **GIVEN** 用户点击"创建作品"按钮
- **WHEN** 交互触发
- **THEN** SHALL 跳转 `/writing/novels`（书目管理页提供创建入口）
- **AND** SHALL NOT 在首页处理创建逻辑
- **AND** SHALL NOT 调用 `POST /writing/novels` API（首页无权限/职责）

### Requirement: HomeView 移除"导入包"卡片

> 来源: HomeView.vue（含导入包卡片，与 ImportView 重复）
> 变更: 移除首页导入包卡片

#### Scenario: 卡片不再渲染

- **GIVEN** 用户位于 `/`
- **WHEN** HomeView 渲染
- **THEN** SHALL NOT 渲染"导入包"卡片
- **AND** SHALL 仅显示"导入包"按钮（跳转 `/import`）
- **AND** SHALL NOT 出现"选择文件"按钮 / "选择文件夹"按钮

#### Scenario: 跳转兜底

- **GIVEN** 用户点击"导入包"按钮
- **WHEN** 交互触发
- **THEN** SHALL 跳转 `/import`
- **AND** SHALL NOT 在首页处理文件选择/上传
- **AND** SHALL NOT 调用 `POST /packages/import/zip` 等 API

### Requirement: HomeView 保留内容

> 来源: proposal §C7（保留：欢迎语 + 快捷入口（去重后）+ 侧栏 3 KPI）

#### Scenario: 欢迎语渲染

- **GIVEN** 用户位于 `/`
- **WHEN** HomeView 渲染
- **THEN** SHALL 渲染欢迎语（如"欢迎回到 ShuXia"）+ 当前时间问候（早/中/晚）
- **AND** SHALL NOT 出现冗长营销文案

#### Scenario: 快捷入口（去重后）

- **GIVEN** HomeView 渲染
- **WHEN** 视觉渲染
- **THEN** SHALL 渲染 3-4 个快捷入口卡片：书目管理 / 导入包 / 亚文化库 / 设置
- **AND** SHALL NOT 包含与已删除卡片重复的入口
- **AND** SHALL NOT 超过 6 个（避免页面变臃肿）

#### Scenario: 快捷入口视觉

- **GIVEN** 4 个快捷入口
- **WHEN** 视觉渲染
- **THEN** 每个入口 SHALL 显示图标 + 标题 + 简短说明（≤ 30 字）
- **AND** 点击 SHALL 跳转对应路由
- **AND** SHALL NOT 仅显示文字（无图标可点性差）

#### Scenario: 侧栏 3 KPI 保留

- **GIVEN** 侧栏已渲染（与 06-27-fix 一致）
- **WHEN** 视觉渲染
- **THEN** SHALL 保留 3 KPI：作品数 / 总字数 / 今日新建章节
- **AND** SHALL NOT 删除或合并 KPI

### Requirement: 06-27-fix 已修复项不重复

> 来源: docs/specs/changes/06-27-04-23-fixes/tasks.md（U03 / U04 / U07 已修复）

#### Scenario: U03 已修复（不重复）

- **GIVEN** U03 任务已修复 4 个重复入口
- **WHEN** 本 spec 实施
- **THEN** SHALL NOT 重复处理 U03 涉及项
- **AND** SHALL 假设首页已无 4 个重复入口

#### Scenario: U04 已修复（不重复）

- **GIVEN** U04 任务已删除顶栏 KPI 重复
- **WHEN** 本 spec 实施
- **THEN** SHALL NOT 重复处理顶栏 KPI
- **AND** SHALL 假设顶栏已无重复 KPI

#### Scenario: U07 已修复（不重复）

- **GIVEN** U07 任务已删除首页 P0-P4 流水线
- **WHEN** 本 spec 实施
- **THEN** SHALL NOT 重复处理 P0-P4 流水线入口
- **AND** SHALL 假设首页已无 P0-P4 入口

### Requirement: 首页定位明确

#### Scenario: 首页职责单一

- **GIVEN** HomeView 重构完成
- **WHEN** 视觉审计
- **THEN** 首页 SHALL 仅承担"导航中枢"职责（展示全局入口 + KPI 总览）
- **AND** SHALL NOT 承担"创建作品" / "导入包" / "开始新章节" 等具体业务操作
- **AND** SHALL NOT 内嵌 LLM 交互或编辑器

#### Scenario: 下游页功能完整

- **GIVEN** 用户从首页点击"书目管理"
- **WHEN** 跳转 `/writing/novels`
- **THEN** SHALL 看到完整的"创建作品"功能
- **AND** SHALL NOT 因首页删除创建表单而功能缺失

## Open Questions

- 首页"快捷入口"是否需要支持用户自定义（如用户拖拽排序）？初版固定 4 个，列 P2。
- 侧栏 3 KPI 是否需要"点击跳详情"？当前无详情页，列 P2。
- 欢迎语是否需要支持"用户姓名"（从后端获取）？当前无登录/用户体系，列 P2。
- 首页是否需要"最近编辑章节"快捷入口？proposal §C7 未列，倾向**不放**（保持精简）。
- 首页"导入包"按钮的图标/位置是否与"创建作品"按钮对称？需 vision-audit 验证。
