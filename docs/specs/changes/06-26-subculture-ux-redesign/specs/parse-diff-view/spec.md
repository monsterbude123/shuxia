# parse-diff-view

> L4-200
> 来源 Proposal: specs/06-26-subculture-ux-refactor/proposal.md
> 状态: draft

PackageDetailView SHALL 新增"解析对比"Tab，左右分栏同屏展示 raw markdown 与解析后结构化字段，使用户可直观审计解析器输出质量并触发单文档级重解析。

## ADDED Requirements

### Requirement: 解析对比 Tab 入口

PackageDetailView 的 Tab 列表 SHALL 在"文档清单"之后新增"解析对比"项，点击进入对比视图。

#### Scenario: 打开解析对比 Tab

- **GIVEN** 用户位于 `/packages/pkg-001` 详情页
- **WHEN** 用户点击"解析对比"Tab
- **THEN** 系统 SHALL 在主区域渲染左右分栏布局
- **AND** 左侧标题 SHALL 为"原文 (Raw Markdown)"
- **AND** 右侧标题 SHALL 为"解析后字段"
- **AND** 顶部 SHALL 显示文档选择器，默认选中第一份文档

### Requirement: 文档选择与内容加载

用户 SHALL 通过下拉/列表选择包内任意文档，系统同步加载两侧内容。

#### Scenario: 切换文档同步刷新两侧

- **GIVEN** 解析对比 Tab 已打开，当前显示 `glossary.md`
- **WHEN** 用户从文档选择器选中 `yiuti.md`
- **THEN** 左侧 SHALL 显示 `documents.content` 中 `yiuti.md` 的原始 markdown
- **AND** 右侧 SHALL 显示解析后字段：`title` / `category` / `description` / `load_triggers`
- **AND** SHALL NOT 保留前一个文档的任何内容残影

#### Scenario: 文档无 content 字段

- **GIVEN** 选中文档的 `documents.content` 为空字符串
- **WHEN** 渲染对比视图
- **THEN** 左侧 SHALL 显示占位提示"该文档无 raw markdown 内容"
- **AND** 右侧 SHALL 仍正常展示结构化字段

### Requirement: 解析后字段空值占位

任何解析后字段为空时 SHALL 显示明确的"未解析"占位，而非空白。

#### Scenario: load_triggers 为空数组

- **GIVEN** 文档 `glossary.md` 的 `load_triggers="[]"`
- **WHEN** 渲染右侧字段
- **THEN** `load_triggers` 字段行 SHALL 显示灰色文本"未解析"
- **AND** SHALL NOT 渲染空标签或空数组符号 `[]`

#### Scenario: category 字段为空

- **GIVEN** 文档 `category` 为空字符串
- **WHEN** 渲染右侧字段
- **THEN** `category` 行 SHALL 显示"未解析"
- **AND** 颜色 SHALL 与其他"未解析"占位一致

### Requirement: 内联触发单文档重解析

对比视图 SHALL 提供"重新解析此文档"按钮，触发后只重解析当前文档并刷新对比。

#### Scenario: 重新解析当前文档

- **GIVEN** 用户在对比视图查看 `glossary.md`，当前 `category="meta"`
- **WHEN** 用户点击"重新解析此文档"按钮
- **THEN** 系统 SHALL 调用重解析 API（针对该文档）
- **AND** 完成后 SHALL 刷新右侧字段
- **AND** 若新 `category="style"` 则右侧 SHALL 立即显示新值
- **AND** 左侧 raw markdown SHALL 保持不变

#### Scenario: 重解析失败

- **WHEN** 重解析 API 返回错误
- **THEN** 系统 SHALL 显示错误提示
- **AND** SHALL NOT 清空当前对比内容
- **AND** "重新解析此文档"按钮 SHALL 恢复可点击状态

### Requirement: 与库条目同步关系展示

对比视图右侧 SHALL 显示"该文档已贡献到 N 个库条目"链接（若 N>0）。

#### Scenario: 文档已贡献到库条目

- **GIVEN** 文档 `yiuti.md` 被 1 个库条目引用（`source_doc_file=yiuti.md`）
- **WHEN** 渲染右侧字段
- **THEN** SHALL 显示"该文档已贡献到 1 个库条目 →"链接
- **AND** 点击链接 SHALL 跳转 `/subculture-library?source_doc_file=yiuti.md`

## Open Questions

- "重新解析此文档"是新增单文档级 API，还是复用 `POST /packages/{id}/reparse` 全量重解析后过滤？前者性能好但需新端点，后者简单但浪费。
- 对比视图是否需要支持 diff 高亮（标注哪些字段相对上次解析发生了变化）？proposal 未提及，建议列为 Non-Goal。
