# crud-chapter-delete

> L2-111
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C2.2
> 关联决策: D3 (后端走 FastAPI 标准 `@router.delete`)
> 状态: draft
> 类型: MODIFIED（前端 + 新增 1 个后端端点）

`ChapterWrite.vue` SHALL 在章节头部新增"删除章节"按钮（带二次确认弹窗），触发后调用新增的 `DELETE /api/v1/writing/{novel_id}/chapter/{chapter_num}` 端点，删除指定章节并级联清理 `chapter_cast` 关系 + 重置后续章节的 `pipeline_stage` 状态。后端 SHALL 在 `backend/interfaces/api/v1/writing_chapter.py` 增加 `@router.delete` 标准端点。**业务价值**：用户可清理错误章节（如 LLM 生成废稿），无需手动操作数据库；删除前置二次确认避免误操作。

## MODIFIED Requirements

### Requirement: 后端 DELETE 端点

> 来源: backend/interfaces/api/v1/writing_structure.py:371（仅删 chapter_cast 关系，无章节删除 API）
> 变更: 新增 `DELETE /api/v1/writing/{novel_id}/chapter/{chapter_num}` 端点（FastAPI 标准 `@router.delete`）

#### Scenario: 删除存在章节

- **GIVEN** 作品 `novel-001` 第 5 章存在（`chapters.id=ch-005`）
- **WHEN** 调用 `DELETE /api/v1/writing/novel-001/chapter/5`
- **THEN** SHALL 返回 `200 OK` + `{ "deleted_chapter_id": "ch-005", "affected_casts": 3, "affected_pipeline": 2 }`
- **AND** 数据库 `chapters` 表 SHALL 移除该行
- **AND** 数据库 `chapter_cast` 表 SHALL 移除所有 `chapter_id=ch-005` 的关系
- **AND** 数据库 `pipeline_states` 表 SHALL 移除或重置 `chapter_id=ch-005` 的状态

#### Scenario: 删除不存在章节

- **GIVEN** 作品 `novel-001` 无第 999 章
- **WHEN** 调用 `DELETE /api/v1/writing/novel-001/chapter/999`
- **THEN** SHALL 返回 `404 Not Found` + `{ "error": "chapter_not_found", "message": "章节 999 不存在" }`
- **AND** SHALL NOT 删除其他章节
- **AND** SHALL NOT 影响数据库状态

#### Scenario: 错误 novelId 格式

- **GIVEN** novelId 为非字符串或空
- **WHEN** 调用 `DELETE /api/v1/writing//chapter/5`（路径空）
- **THEN** SHALL 返回 `404`（FastAPI 路由不匹配）
- **AND** SHALL NOT 触发后端逻辑

#### Scenario: chapter_num 非整数

- **GIVEN** chapter_num 为字符串 `abc`
- **WHEN** 调用 `DELETE /api/v1/writing/novel-001/chapter/abc`
- **THEN** SHALL 返回 `422 Unprocessable Entity`（FastAPI path 校验失败）
- **AND** SHALL NOT 触发删除逻辑

#### Scenario: 删除事务回滚

- **GIVEN** 删除过程中 `chapter_cast` 删除失败（如外键约束）
- **WHEN** 事务回滚触发
- **THEN** 数据库 SHALL 保持原状态（`chapters` 表无变化）
- **AND** SHALL 返回 `500 Internal Server Error` + `{ "error": "delete_failed" }`
- **AND** SHALL NOT 出现半删除状态

### Requirement: 章节删除按钮（前端）

> 来源: frontend/src/views/writing/ChapterWrite.vue（无删除按钮）
> 变更: 章节头部工具栏新增"删除章节"按钮（红色危险样式）

#### Scenario: 按钮位置

- **GIVEN** 用户位于 `/writing/novel-001/chapter/5`
- **WHEN** ChapterWrite 渲染
- **THEN** 章节头部 SHALL 显示"删除章节"按钮（红色 / 危险样式）
- **AND** 按钮 SHALL 位于工具栏右侧
- **AND** SHALL NOT 与现有"保存"/"导出"按钮冲突

#### Scenario: 按钮 hover 提示

- **GIVEN** 鼠标悬停"删除章节"按钮
- **WHEN** 视觉渲染
- **THEN** SHALL 显示 tooltip "永久删除该章节，不可恢复"
- **AND** SHALL NOT 仅显示"删除"（强调不可恢复）

#### Scenario: 按钮禁用态

- **GIVEN** 章节正在保存（`saving=true`）
- **WHEN** 视觉渲染
- **THEN** "删除章节"按钮 SHALL 处于 disabled 态
- **AND** SHALL NOT 触发二次确认弹窗

### Requirement: 二次确认弹窗

#### Scenario: 点击按钮弹确认

- **GIVEN** 用户点击"删除章节"按钮
- **WHEN** 交互触发
- **THEN** SHALL 弹出 `n-popconfirm` 或 `n-modal` 二次确认
- **AND** 弹窗 SHALL 包含：标题"确认删除章节 N"+ 内容"该操作不可恢复，是否继续？"+ "确认" / "取消"按钮
- **AND** "确认"按钮 SHALL 为红色危险样式

#### Scenario: 用户取消删除

- **GIVEN** 二次确认弹窗已弹出
- **WHEN** 用户点击"取消"
- **THEN** SHALL 关闭弹窗
- **AND** SHALL NOT 调用 DELETE API
- **AND** 章节内容 SHALL 保持不变

#### Scenario: 用户确认删除

- **GIVEN** 二次确认弹窗已弹出
- **WHEN** 用户点击"确认"
- **THEN** SHALL 调用 `DELETE /api/v1/writing/{novelId}/chapter/{n}`
- **AND** SHALL 显示 loading 态（按钮 disabled + spinner）
- **AND** SHALL NOT 关闭弹窗直至请求完成

### Requirement: 删除成功跳转

#### Scenario: API 200 跳转

- **GIVEN** DELETE API 返回 200
- **WHEN** 前端处理响应
- **THEN** SHALL 关闭确认弹窗
- **AND** SHALL 显示 toast "章节 N 已删除"
- **AND** SHALL 跳转至书目详情页 `/writing/novel-001`（默认章节 Tab）
- **AND** SHALL NOT 留在删除后空白页

#### Scenario: API 404 提示

- **GIVEN** DELETE API 返回 404（章节已被其他客户端删除）
- **WHEN** 前端处理响应
- **THEN** SHALL 关闭确认弹窗
- **AND** SHALL 显示错误提示"章节不存在，可能已被删除"
- **AND** SHALL 跳转至书目详情页（同上）

#### Scenario: API 500 保留现场

- **GIVEN** DELETE API 返回 500
- **WHEN** 前端处理响应
- **THEN** SHALL 关闭确认弹窗
- **AND** SHALL 显示错误提示"删除失败，请重试"
- **AND** SHALL 保留在当前章节页面（不跳转）
- **AND** SHALL 恢复"删除章节"按钮为可点击

### Requirement: 路由切换后不可达保护

#### Scenario: URL 章节不存在

- **GIVEN** 用户深链访问 `/writing/novel-001/chapter/999`（章节不存在）
- **WHEN** ChapterWrite 渲染
- **THEN** SHALL 渲染空态"章节 999 不存在"+ 跳转回书目按钮
- **AND** SHALL NOT 显示"删除章节"按钮（无可删对象）

## Open Questions

- 删除章节是否应同时清理"伏笔/角色分配/审计记录"中的引用？proposal §C2.2 明确仅清理 `chapter_cast` + `pipeline_states`，倾向**保守清理**，其他引用保留为历史记录。
- 删除后是否需要"软删除"（status=deleted）机制便于恢复？proposal 未提及，倾向**硬删除**（更简单），若需恢复用户从 git/数据库备份。
- 二次确认弹窗用 `n-popconfirm`（轻量）还是 `n-modal`（强提示）？倾向 `n-popconfirm`（Naive UI 标准用法，符合现有项目风格）。
- 批量删除（多选章节）是否在本 spec 内？proposal 未提及，列为 Non-Goal。
