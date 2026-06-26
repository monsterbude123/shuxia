# crud-novel-edit

> L2-113
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C2.4
> 状态: draft
> 类型: MODIFIED

`NovelManage.vue` SHALL 在书目卡片 / 列表行新增"编辑"按钮，点击后弹出 `n-drawer` 编辑抽屉，包含可编辑字段（作品名 / 简介 / 目标字数 / 类型等），保存时调用后端 `PUT /api/v1/writing/{novel_id}`（即 `api_update_novel`）接口。**后端无需新增端点**（已存在）。**业务价值**：用户可在书目管理页内联修改作品元数据，避免工作台切换成本。

## ADDED Requirements

### Requirement: 书目"编辑"按钮入口

> 来源: frontend/src/views/writing/NovelManage.vue（无编辑入口）
> 变更: 书目卡片 / 列表行新增"编辑"按钮

#### Scenario: 按钮位置

- **GIVEN** 用户位于 `/writing/novels`（书目列表）
- **WHEN** 渲染作品卡片
- **THEN** 每张卡片 SHALL 显示"编辑"按钮（位于卡片右上或操作区）
- **AND** SHALL NOT 与"进入工作台" / "删除"按钮冲突
- **AND** 列表行模式 SHALL 在每行末尾显示"编辑"按钮（小图标 + 文字）

#### Scenario: 按钮 hover 提示

- **GIVEN** 鼠标悬停"编辑"按钮
- **WHEN** 视觉渲染
- **THEN** SHALL 显示 tooltip "编辑作品元数据"
- **AND** SHALL NOT 仅显示"编辑"

### Requirement: 编辑抽屉

> 后端: api_update_novel 行 116-135（已存在），接受 `{ name, description, target_word_count, genre, ... }`

#### Scenario: 打开抽屉

- **GIVEN** 用户点击"编辑"按钮
- **WHEN** 交互触发
- **THEN** SHALL 弹出 `n-drawer`（右侧抽屉）
- **AND** 抽屉标题 SHALL 为"编辑作品：{novelName}"
- **AND** 抽屉 SHALL 从右侧滑入（300ms 动画）
- **AND** SHALL NOT 弹出模态框（避免遮蔽列表）

#### Scenario: 字段回显

- **GIVEN** 作品 `novel-001`（name="玄黄仙途"，description="..."，target_word_count=2000000，genre="玄幻"）
- **WHEN** 抽屉打开
- **THEN** SHALL 回显：作品名输入框 = "玄黄仙途" + 简介 textarea = "..." + 目标字数 = 2000000 + 类型选择 = "玄幻"
- **AND** SHALL NOT 显示空字段或占位符

#### Scenario: 字段编辑

- **GIVEN** 抽屉已打开
- **WHEN** 用户修改作品名为"玄黄仙途（修订）"
- **THEN** SHALL 实时更新表单状态
- **AND** SHALL NOT 立即发送 PUT 请求（仅保存时发送）

#### Scenario: 必填校验

- **GIVEN** 用户清空作品名输入框
- **WHEN** 点击"保存"按钮
- **THEN** SHALL 显示校验错误"作品名不能为空"
- **AND** SHALL NOT 发送 PUT 请求
- **AND** 输入框 SHALL 显示红色边框

#### Scenario: 字数校验

- **GIVEN** 用户输入目标字数为 -100
- **WHEN** 点击"保存"
- **THEN** SHALL 显示校验错误"目标字数必须为正整数"
- **AND** SHALL NOT 发送请求

### Requirement: 保存提交

#### Scenario: 成功保存

- **GIVEN** 用户修改简介为"修订后描述"并点击"保存"
- **WHEN** `PUT /api/v1/writing/{novelId}` 返回 200
- **THEN** SHALL 关闭抽屉
- **AND** SHALL 显示 toast "作品已更新"
- **AND** SHALL 刷新列表显示新数据
- **AND** SHALL NOT 需要手动刷新页面

#### Scenario: 校验失败

- **GIVEN** 后端返回 422 + `{ "error": "validation_failed", "fields": ["name"] }`
- **WHEN** 前端处理响应
- **THEN** SHALL 在"作品名"输入框下显示后端错误信息
- **AND** SHALL 保持抽屉打开
- **AND** SHALL 恢复"保存"按钮可点击

#### Scenario: 网络错误

- **GIVEN** PUT 请求超时
- **WHEN** 前端处理响应
- **THEN** SHALL 显示错误提示（复用全局拦截器）
- **AND** SHALL 保持抽屉打开
- **AND** SHALL 恢复"保存"按钮可点击
- **AND** SHALL NOT 静默失败

### Requirement: 取消/关闭抽屉

#### Scenario: 点击取消按钮

- **GIVEN** 抽屉已打开且有未保存修改
- **WHEN** 用户点击"取消"按钮
- **THEN** SHALL 弹出确认弹窗"未保存的修改将丢失，是否离开？"
- **AND** 用户确认后 SHALL 关闭抽屉且丢弃修改
- **AND** 用户取消 SHALL 留在抽屉

#### Scenario: 关闭按钮（无修改）

- **GIVEN** 抽屉已打开，用户未修改任何字段
- **WHEN** 用户点击抽屉右上角 X
- **THEN** SHALL 立即关闭抽屉（无确认弹窗）
- **AND** SHALL NOT 误弹确认

#### Scenario: ESC 关闭

- **GIVEN** 抽屉已打开
- **WHEN** 用户按 ESC 键
- **THEN** SHALL 等同于点击"取消"按钮（有修改则弹确认）

### Requirement: 乐观更新（可选）

#### Scenario: 列表立即反映新值

- **GIVEN** 用户保存修改
- **WHEN** API 返回 200
- **THEN** 列表中对应作品的展示 SHALL 立即更新（无需等待刷新）
- **AND** SHALL NOT 出现"已更新但列表仍显示旧值"

## Open Questions

- 抽屉是否需要支持"删除作品"入口？proposal 未提及，倾向**不放**（避免误操作，删除走单独确认弹窗）。
- 抽屉字段是否包含"标签 / 自定义属性"？后端是否支持需 review，初版仅含 proposal 列出的基本字段。
- 是否需要"自动保存"（每 30s PUT 一次）？proposal 未提及，倾向**无自动保存**，用户主动点击保存。
- 字数字段后端是否支持"自由文本"（如"100万字"）？初版按数字处理。
