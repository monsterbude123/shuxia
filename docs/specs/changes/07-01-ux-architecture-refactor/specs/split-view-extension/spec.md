# split-view-extension

> L3-120
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C3
> 关联决策: D5 (ParseDiffPanel Props/Emits 契约不变)
> 状态: draft
> 类型: MODIFIED

`ParseDiffPanel.vue`（亚文化库 split-view，06-26 周期已实现）SHALL 抽象为通用 `SplitViewPanel<T>` 组件，**接口契约** SHALL 为 `{ source: Ref<T>, parsed: Ref<T>, diff: Ref<DiffLine[]> }`。`ChapterWrite.vue` SHALL 新增"原始大纲 vs 实际正文"split-view，引用 `SplitViewPanel<T>` 实例。**业务价值**：通用 split-view 模式可复用到正文审计、包结构对比、设计总纲对比等场景；用户可直观对比预期输出与实际输出。

## ADDED Requirements

### Requirement: 通用 `SplitViewPanel<T>` 组件接口

> 来源: frontend/src/views/subculture/components/ParseDiffPanel.vue（专用）
> 变更: 抽离出 `components/common/SplitViewPanel.vue`，提供泛型 `<T>` 数据源接口

#### Scenario: Props 接口定义

- **GIVEN** 新组件 `SplitViewPanel.vue` 存在
- **WHEN** 业务组件 import
- **THEN** Props SHALL 包含：
  - `source: T`（原始数据，渲染左栏）
  - `parsed: T`（解析/计算后数据，渲染右栏）
  - `diff?: DiffLine[]`（可选 diff 列表，用于高亮差异行）
  - `sourceTitle?: string`（默认"原文"）
  - `parsedTitle?: string`（默认"解析后"）
- **AND** `T` SHALL 为泛型（TypeScript `<T>` 约束）

#### Scenario: DiffLine 数据结构

- **GIVEN** DiffLine 数组传入
- **WHEN** 组件渲染
- **THEN** 每行 SHALL 包含 `{ lineNumber: number, type: 'unchanged' | 'added' | 'removed' | 'modified', content: string }`
- **AND** `type='added'` SHALL 显示绿色背景
- **AND** `type='removed'` SHALL 显示红色背景 + 删除线
- **AND** `type='modified'` SHALL 显示黄色背景
- **AND** `type='unchanged'` SHALL 无背景色

#### Scenario: Emits 契约

- **GIVEN** 业务组件订阅事件
- **WHEN** SplitViewPanel 内交互触发
- **THEN** SHALL emit `navigate-to-source`（payload: 源数据标识符）
- **AND** SHALL emit `reparse`（payload: 当前 source 标识符）
- **AND** SHALL 保持与 ParseDiffPanel 既有 D5 Emits 契约一致

### Requirement: ParseDiffPanel 重构为 SplitViewPanel 实例

> 来源: frontend/src/views/subculture/components/ParseDiffPanel.vue
> 变更: ParseDiffPanel 改为薄壳，调用 `SplitViewPanel<T>` + 注入 subculture 业务字段映射

#### Scenario: 行为保持一致

- **GIVEN** ParseDiffPanel 重构完成
- **WHEN** 用户在 SubcultureLibrary 选中某条目触发 ParseDiffPanel
- **THEN** SHALL 渲染效果与 06-26 周期已实现的 72 个 GREEN 测试完全一致
- **AND** SHALL NOT 引入视觉/行为回归
- **AND** E2E all-routes Phase 1 SHALL 全部通过

#### Scenario: Props 注入映射

- **GIVEN** 业务组件传入 `{ entryId, sourceFile, parsedContent }`
- **WHEN** ParseDiffPanel 内部渲染 SplitViewPanel
- **THEN** SHALL 映射 `source = sourceFile` 对应 raw markdown + `parsed = parsedContent` 对应解析后字段
- **AND** SHALL NOT 破坏 SubcultureLibrary 调用方

### Requirement: ChapterWrite 新增"原始大纲 vs 正文"split-view

> 来源: frontend/src/views/writing/ChapterWrite.vue（无 split-view）
> 变更: 章节头部新增"对比"按钮，唤起 SplitViewPanel 显示大纲与正文

#### Scenario: 对比按钮入口

- **GIVEN** 用户位于 `/writing/novel-001/chapter/5`
- **WHEN** ChapterWrite 渲染
- **THEN** 章节头部 SHALL 显示"对比"按钮（次要操作）
- **AND** 点击按钮 SHALL 切换为 split-view 模式
- **AND** SHALL NOT 替代现有编辑区（split-view 在编辑区下方展开或抽屉化）

#### Scenario: 原始大纲来源

- **GIVEN** 章节 5 关联大纲（`chapter_outline.content`）
- **WHEN** split-view 渲染左栏
- **THEN** SHALL 调用 `GET /api/v1/writing/{novelId}/chapter/{n}/outline` 获取大纲
- **AND** 左栏 SHALL 显示大纲 markdown（rendered）
- **AND** 标题 SHALL 为"原始大纲"

#### Scenario: 实际正文来源

- **GIVEN** 章节 5 已有正文
- **WHEN** split-view 渲染右栏
- **THEN** 右栏 SHALL 显示当前章节正文（实时）
- **AND** 标题 SHALL 为"实际正文"
- **AND** SHALL NOT 重新请求（复用 `editorContent` ref）

#### Scenario: diff 高亮

- **GIVEN** 大纲含 50 段，正文含 50 段
- **WHEN** split-view 计算 diff
- **THEN** SHALL 调用后端 diff 端点（`POST /api/v1/writing/{novelId}/chapter/{n}/diff`，**需新增**）或前端 LLM-less diff 算法
- **AND** 差异行 SHALL 按 §DiffLine 数据结构高亮
- **AND** SHALL NOT 简单全文高亮（无 diff 粒度）

#### Scenario: 关闭 split-view

- **GIVEN** split-view 已展开
- **WHEN** 用户点击"关闭对比"按钮
- **THEN** SHALL 折叠 split-view
- **AND** SHALL 恢复编辑区为单栏
- **AND** SHALL NOT 丢失编辑区内容

### Requirement: 后续扩展预留（Non-Goal 占位）

#### Scenario: 包结构对比

- **GIVEN** 未来 spec 需支持"包结构 vs 提取物"对比
- **WHEN** 引用 SplitViewPanel
- **THEN** SHALL 仅需传入 `source: PackageStructure` + `parsed: ExtractionResult` 即可复用
- **AND** SHALL NOT 需要修改 SplitViewPanel 内部实现

#### Scenario: 设计总纲对比

- **GIVEN** 未来 spec 需支持"PlotDesign 总纲 vs 实际章节"
- **WHEN** 引用 SplitViewPanel
- **THEN** SHALL 仅需传入 `source: PlotDesign` + `parsed: ChapterSummary[]`
- **AND** SHALL NOT 需新增通用组件

## Open Questions

- diff 计算走前端（diff-match-patch / jsdiff）还是后端？proposal 未明确，倾向**后端端点**（与 parse-diff-view 一致），列为 Open Question。
- split-view 在 ChapterWrite 内是"编辑区下方展开"还是"全屏替换编辑区"？proposal 未明确，倾向**编辑区下方展开**（保留编辑能力）。
- 移动端（< 1024px）split-view 自动回退为上下堆叠（参考 ParseDiffPanel D9 决策）？建议是。
- 章节无大纲时 split-view 如何处理？显示"该章节无大纲"占位 + 禁用对比按钮。
