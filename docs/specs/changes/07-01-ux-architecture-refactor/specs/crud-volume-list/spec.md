# crud-volume-list

> L2-110
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C2.1
> 关联决策: D2 (卷宗列表属"书目管理" group)
> 状态: draft
> 类型: MODIFIED

`NovelManage.vue` SHALL 在书目详情页新增"卷宗"Tab，列出该作品所有卷宗（按卷号排序），每行 SHALL 显示卷号、卷名、章节数、最近更新时间，点击行 SHALL 跳转 `/writing/:novelId/volume/:n` 进入卷宗详情。**后端无需新增端点**（`api_list_volumes` 已存在）。**业务价值**：用户可在书目管理页总览所有卷宗，无需逐卷导航；为后续"卷级删除/重命名"扩展预留 Tab 容器。

## ADDED Requirements

### Requirement: NovelManage 新增"卷宗"Tab

> 来源: frontend/src/views/writing/NovelManage.vue（无 volume tab）
> 变更: 在 `n-tabs` 中"章节"Tab 之后新增"卷宗"Tab

#### Scenario: Tab 列表显示卷宗入口

- **GIVEN** 用户位于 `/writing/novel-001`（书目详情）
- **WHEN** NovelManage 渲染
- **THEN** SHALL 渲染 Tab 列表："基本信息" / "章节" / "卷宗"（新增）
- **AND** "卷宗"Tab SHALL 位于"章节"之后
- **AND** SHALL NOT 缺少"卷宗"Tab

#### Scenario: 默认进入章节 Tab

- **GIVEN** 用户进入 NovelManage
- **WHEN** URL 无 `?tab=` query
- **THEN** SHALL 默认激活"章节"Tab（保持现有行为）
- **AND** SHALL NOT 默认激活"卷宗"Tab（避免破坏既有用户路径）

#### Scenario: 切到卷宗 Tab 加载列表

- **GIVEN** 用户在 NovelManage
- **WHEN** 点击"卷宗"Tab
- **THEN** SHALL 触发 `GET /api/v1/writing/{novelId}/volumes`
- **AND** SHALL 在 Tab 内容区显示卷宗列表
- **AND** SHALL 在 URL 追加 `?tab=volumes`（D8 URL 状态）

### Requirement: 卷宗列表展示

> 后端: api_list_volumes 返回 `{ volumes: [{ id, novel_id, volume_number, title, chapter_count, updated_at }] }`（已存在）

#### Scenario: 列表数据展示

- **GIVEN** 作品 `novel-001` 存在 3 卷（卷号 1-3）
- **WHEN** 卷宗 Tab 加载完成
- **THEN** SHALL 渲染 3 行（按 volume_number 升序）
- **AND** 每行 SHALL 显示：卷号（如"第 1 卷"）+ 卷名（如"初入玄黄"）+ 章节数（如"12 章"）+ 最近更新时间（如"2026-06-25 14:30"）
- **AND** SHALL NOT 出现"undefined"或"NaN"

#### Scenario: 列表空态

- **GIVEN** 作品 `novel-002` 尚无卷宗
- **WHEN** 卷宗 Tab 加载完成
- **THEN** SHALL 显示空态提示"暂无卷宗"
- **AND** SHALL 显示"创建卷宗"按钮（如后端支持该 API；本 spec 不实现创建）
- **AND** SHALL NOT 显示空白或"加载中"占位

#### Scenario: 列表加载态

- **GIVEN** 卷宗 Tab 激活
- **WHEN** `api_list_volumes` 请求中
- **THEN** SHALL 显示 loading 态（`n-spin` 或骨架屏）
- **AND** SHALL NOT 闪现"暂无卷宗"误导

#### Scenario: 列表加载失败

- **WHEN** `api_list_volumes` 返回 5xx 或网络错误
- **THEN** SHALL 显示错误提示（复用全局 feedback 拦截器）
- **AND** SHALL 提供"重试"按钮
- **AND** SHALL NOT 静默失败

### Requirement: 行点击跳卷宗详情

#### Scenario: 点击行跳转

- **GIVEN** 卷宗列表显示 3 行
- **WHEN** 用户点击第 2 行
- **THEN** SHALL 跳转 `/writing/novel-001/volume/2`
- **AND** SHALL NOT 弹出模态或抽屉
- **AND** SHALL NOT 仅展开行（无折叠需求）

#### Scenario: 行 hover 高亮

- **GIVEN** 鼠标悬停在某行
- **WHEN** 视觉渲染
- **THEN** SHALL 显示 hover 高亮（背景色变化或下划线）
- **AND** SHALL NOT 与选中态冲突

### Requirement: 卷宗行操作占位（Non-Goal 预留）

#### Scenario: 操作列当前为空

- **GIVEN** 卷宗列表渲染
- **WHEN** 视觉审计
- **THEN** SHALL NOT 显示"删除" / "重命名"按钮（本 spec 不实现）
- **AND** SHALL NOT 预留 disabled 占位按钮（避免误导）

## Open Questions

- 卷宗 Tab 是否需要支持"按卷号范围筛选"（如只看 1-5 卷）？当前为小数据量列表（< 20 卷），初版无筛选。
- 卷宗列表是否需要导出为 JSON / Markdown？proposal 未提及，列为 Non-Goal。
- 卷宗行是否需要显示"卷状态"（草稿/已发布）？后端无该字段，列为 Non-Goal。
- 卷宗创建功能是否在本 spec 内实现？proposal §C2 明确"仅补 CRUD 缺口"未列创建入口，倾向**不实现**，用户通过工作台创建。
