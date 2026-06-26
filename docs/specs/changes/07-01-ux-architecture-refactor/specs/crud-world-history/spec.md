# crud-world-history

> L2-112
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C2.3
> 状态: draft
> 类型: MODIFIED

`WorldBuilderView.vue` SHALL 在主区左侧新增"已构建世界"侧栏（按 `created_at` 倒序），列出当前所有已构建的世界条目，点击侧栏项 SHALL 加载该世界到主编辑区。**后端无需新增端点**（`api_list_worlds` 已存在）。**业务价值**：用户可在多个已构建世界间快速切换；解决当前"无入口查看历史构建结果"的缺口。

## ADDED Requirements

### Requirement: WorldBuilder 侧栏"已构建世界"

> 来源: frontend/src/views/world-builder/WorldBuilderView.vue（grep list/history 0 命中）
> 变更: 在主区左侧（抽屉式）新增"已构建世界"列表

#### Scenario: 侧栏渲染

- **GIVEN** 用户位于 `/world-builder`
- **WHEN** WorldBuilderView 渲染
- **THEN** 主区左侧 SHALL 渲染"已构建世界"侧栏（宽度 ≤ 280px）
- **AND** 侧栏 SHALL 显示标题"已构建世界"+ 列表项
- **AND** SHALL NOT 与主编辑区重叠

#### Scenario: 侧栏可折叠

- **GIVEN** 侧栏已渲染
- **WHEN** 用户点击折叠按钮
- **THEN** SHALL 折叠为仅显示按钮（节省主区空间）
- **AND** 再次点击 SHALL 展开
- **AND** SHALL 保持折叠状态在路由切换间不持久（每次进入页面默认展开）

#### Scenario: 移动端窄屏抽屉化

- **GIVEN** 视口宽度 < 1024px
- **WHEN** 侧栏渲染
- **THEN** SHALL 折叠为抽屉（`n-drawer`）
- **AND** 默认隐藏，点击按钮 SHALL 从左侧滑入
- **AND** SHALL NOT 强制横向滚动

### Requirement: 列表数据展示

> 后端: `api_list_worlds` 返回 `{ worlds: [{ id, name, status, created_at, updated_at }] }`（已存在）

#### Scenario: 列表加载

- **GIVEN** 已构建世界数 = 5
- **WHEN** WorldBuilderView 挂载
- **THEN** SHALL 触发 `GET /api/v1/world-builder/worlds`
- **AND** SHALL 按 `created_at` 倒序渲染 5 项
- **AND** SHALL NOT 按名称字母序或乱序展示

#### Scenario: 列表项信息

- **GIVEN** 某已构建世界 `world-001`（name="玄黄界"，status="active"，created_at=2026-06-20T10:00:00Z）
- **WHEN** 渲染列表项
- **THEN** SHALL 显示世界名（如"玄黄界"）+ 状态徽章（如"启用"绿色）+ 创建时间（如"6/20 10:00"）
- **AND** SHALL NOT 显示原始 `world_id`

#### Scenario: 列表加载态

- **GIVEN** `api_list_worlds` 请求中
- **WHEN** 视觉渲染
- **THEN** SHALL 显示 skeleton 列表（5 行占位）
- **AND** SHALL NOT 闪现空态

#### Scenario: 列表加载失败

- **WHEN** `api_list_worlds` 返回错误
- **THEN** SHALL 显示错误提示（复用全局拦截器）
- **AND** SHALL 显示"重试"按钮
- **AND** SHALL NOT 静默失败

#### Scenario: 列表空态

- **GIVEN** 用户从未构建世界
- **WHEN** WorldBuilderView 挂载
- **THEN** 侧栏 SHALL 显示"暂无已构建世界"+ 提示"在主区完成首次构建后将在此显示"
- **AND** SHALL NOT 显示空白

### Requirement: 点击加载世界

#### Scenario: 点击侧栏项

- **GIVEN** 侧栏显示 5 项，当前主区无世界加载
- **WHEN** 用户点击第 3 项
- **THEN** SHALL 调用 `GET /api/v1/world-builder/worlds/{id}` 加载该世界
- **AND** SHALL 在主编辑区渲染该世界的实体/关系图
- **AND** SHALL 在侧栏对应项显示高亮（selected 态）

#### Scenario: 切换世界

- **GIVEN** 主区已加载世界 A，侧栏第 3 项高亮
- **WHEN** 用户点击第 5 项
- **THEN** SHALL 加载世界 B
- **AND** SHALL 清空世界 A 的编辑区（避免混淆）
- **AND** SHALL 高亮转移至第 5 项
- **AND** SHALL 弹确认弹窗"切换将丢失当前未保存的修改，是否继续？"（若有未保存修改）

#### Scenario: 加载失败

- **GIVEN** 用户点击侧栏某项
- **WHEN** `GET /api/v1/world-builder/worlds/{id}` 返回 404
- **THEN** SHALL 显示错误提示"该世界已被删除"
- **AND** SHALL 自动从侧栏移除该选项
- **AND** SHALL 保持当前主区不变

### Requirement: 当前编辑世界高亮

#### Scenario: URL query 恢复选中

- **GIVEN** 用户深链访问 `/world-builder?world=world-001`
- **WHEN** WorldBuilderView 渲染
- **THEN** SHALL 自动加载 `world-001` 到主区
- **AND** SHALL 高亮侧栏对应项
- **AND** SHALL NOT 仅渲染主区但侧栏无高亮

#### Scenario: 主区新建世界自动加入侧栏

- **GIVEN** 用户在主区点击"构建新世界"并完成构建
- **WHEN** 新世界保存成功
- **THEN** 侧栏 SHALL 顶部插入新项（最新）
- **AND** SHALL 自动选中新项
- **AND** SHALL NOT 需要手动刷新侧栏

## Open Questions

- 侧栏是否需要支持"重命名 / 删除 / 复制"操作？proposal 未提及，列为 Non-Goal。
- 侧栏项是否需要显示"实体数 / 关系数"等 KPI？后端 `api_list_worlds` 是否返回该字段需 review，倾向初版不显示。
- 侧栏"已构建世界"与世界构建器的"草稿"是否分开？当前世界构建无草稿概念，仅有"已构建"，侧栏即"已构建列表"。
- 侧栏是否需要支持搜索/筛选（按名称）？初版数据量小（< 20 项），无搜索需求。
