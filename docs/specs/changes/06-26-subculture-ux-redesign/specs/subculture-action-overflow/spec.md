# subculture-action-overflow

> L4-215
> 来源 Proposal: docs/specs/changes/06-26-subculture-ux-redesign/proposal.md
> 状态: draft
> 类型: MODIFIED
> 前置能力: PackageDetailView.vue 顶部 9 按钮平铺 → 本能力收敛为主操作 + 更多下拉

PackageDetailView 顶部 SHALL 将当前 9 个按钮一行平铺收敛为「3 个主操作按钮 + 更多 ⋯ 下拉」，主操作为「编辑 / 解析对比 / 查看原文」，次操作（验证 / 重新解析 / 依赖图 / 导出 / 提取到库 / 同步到 Novel / 删除）收敛到「更多 ⋯」下拉，满足 ui-ux-pro-max `Single primary CTA` 与 `Minimal chrome` 法则。

## MODIFIED Requirements

### Requirement: 主操作按钮收敛

> 来源: frontend/src/views/PackageDetailView.vue 顶部按钮组（9 按钮一行平铺：返回 / 验证 / 重新解析 / 依赖图 / 编辑 / 导出 / 提取到库 / 同步到 Novel / 删除）
> 变更: 收敛为 3 个主操作按钮（编辑 / 解析对比 / 查看原文）+ 1 个「更多 ⋯」下拉，原"返回"独立左侧，其余 6 个次操作进下拉

#### Scenario: 默认渲染收敛后按钮组

- **GIVEN** 用户导航到 `/packages/pkg-001`
- **WHEN** 顶部按钮组渲染
- **THEN** SHALL 显示 4 个可见元素：左侧「返回」按钮 + 右侧 3 个主操作「编辑」/「解析对比」/「查看原文」+「更多 ⋯」下拉按钮
- **AND** SHALL NOT 一行平铺 9 个按钮
- **AND** 「编辑」SHALL 为次按钮（紫色描边），「解析对比」SHALL 为主 CTA（橙色填充），「查看原文」SHALL 为次按钮
- **AND** 「更多 ⋯」SHALL 使用 `n-dropdown` 触发器（三点图标）

#### Scenario: 主操作按钮可见性条件

- **GIVEN** 当前包 `pkg-001` 有 `documents` 列表
- **WHEN** 渲染主操作按钮
- **THEN** 「编辑」SHALL 始终可见
- **AND** 「解析对比」SHALL 始终可见（点击切换 `?view=diff`）
- **AND** 「查看原文」SHALL 仅在选中某文档时可见（无选中文档时隐藏，避免无意义点击）

### Requirement: 更多下拉次操作集合

「更多 ⋯」下拉 SHALL 包含原 9 按钮中除主操作外的 6 个次操作，按下拉菜单形式组织。

#### Scenario: 展开下拉菜单

- **GIVEN** 用户点击「更多 ⋯」按钮
- **WHEN** 下拉菜单展开
- **THEN** SHALL 列出 6 个次操作（按分组）：
  - **解析与验证组**：验证 / 重新解析 / 依赖图
  - **导出与同步组**：导出 / 提取到库 / 同步到 Novel
  - **危险操作组**：删除（红色文字）
- **AND** 每个操作 SHALL 有对应图标 + 文字
- **AND** 危险操作「删除」SHALL 与其他操作有视觉分隔（分隔线 + 红色文字）
- **AND** 点击菜单外区域 SHALL 关闭下拉

#### Scenario: 触发重新解析（D3 同步事务）

- **GIVEN** 下拉菜单展开
- **WHEN** 用户点击「重新解析」
- **THEN** 下拉 SHALL 关闭
- **AND** 系统 SHALL 调用 `POST /api/packages/{id}/reparse`（D3 同步事务，全删全建）
- **AND** 完成后 SHALL 显示三计数结果（`updated_docs` / `deleted_items` / `created_items`）toast
- **AND** 文档清单 SHALL 刷新

#### Scenario: 触发验证

- **GIVEN** 下拉菜单展开
- **WHEN** 用户点击「验证」
- **THEN** 下拉 SHALL 关闭
- **AND** 系统 SHALL 调用现有验证 API（保留原逻辑，不动后端）
- **AND** 验证结果 SHALL 在主区域展示（保留原展示位置）

#### Scenario: 触发依赖图

- **GIVEN** 下拉菜单展开
- **WHEN** 用户点击「依赖图」
- **THEN** 下拉 SHALL 关闭
- **AND** 系统 SHALL 导航到 `/packages/pkg-001/graph`（保留原 GraphView 跳转）
- **AND** SHALL NOT 在当前页内嵌渲染图（保持原跳转语义）

#### Scenario: 触发导出

- **GIVEN** 下拉菜单展开
- **WHEN** 用户点击「导出」
- **THEN** 下拉 SHALL 关闭
- **AND** 系统 SHALL 调用现有导出 API（保留原逻辑）
- **AND** 浏览器 SHALL 触发文件下载（保留原行为）

#### Scenario: 触发提取到库（D7 兜底入口）

- **GIVEN** 下拉菜单展开，当前包 `pkg-001` 未提取到库
- **WHEN** 用户点击「提取到库」
- **THEN** 下拉 SHALL 关闭
- **AND** 系统 SHALL 调用 `extractToLibrary`（保留 PackageDetailView 行 441-463 兜底逻辑）
- **AND** 完成后 SHALL 显示 toast"已提取 N 个条目到库"
- **AND** SHALL NOT 重写 D7 串行流程逻辑（仅复用）

#### Scenario: 触发同步到 Novel

- **GIVEN** 下拉菜单展开
- **WHEN** 用户点击「同步到 Novel」
- **THEN** 下拉 SHALL 关闭
- **AND** 系统 SHALL 调用现有同步 API（保留原逻辑）
- **AND** 同步进度 SHALL 在主区域或 toast 展示（保留原行为）

### Requirement: 删除包二次确认

「删除」作为危险操作 SHALL 强制二次确认，SHALL NOT 单击即删除。

#### Scenario: 点击删除弹确认框

- **GIVEN** 下拉菜单展开
- **WHEN** 用户点击「删除」（红色文字）
- **THEN** 下拉 SHALL 关闭
- **AND** SHALL 弹出二次确认弹窗（n-modal 或 n-dialog）
- **AND** 弹窗 SHALL 显示警告文案"删除后不可恢复，确认删除包 pkg-001？"
- **AND** 弹窗 SHALL 显示包名 + 文档数 + 条目数摘要
- **AND** 确认按钮 SHALL 为红色"确认删除"，取消按钮 SHALL 为中性"取消"

#### Scenario: 确认删除

- **GIVEN** 删除确认弹窗显示
- **WHEN** 用户点击「确认删除」
- **THEN** 系统 SHALL 调用 `DELETE /api/packages/{id}`（保留原逻辑）
- **AND** 删除成功后 SHALL 导航到 `/subculture-library`（或包列表）
- **AND** SHALL 显示 toast"包 pkg-001 已删除"

#### Scenario: 取消删除

- **GIVEN** 删除确认弹窗显示
- **WHEN** 用户点击「取消」或按 `Esc` 或点击遮罩
- **THEN** 弹窗 SHALL 关闭
- **AND** SHALL NOT 调用 DELETE API
- **AND** 包数据 SHALL 保持不变

### Requirement: 主操作与命令面板联动

主操作「解析对比」SHALL 与 L4-210 命令面板「操作 → 解析对比」等价，统一触发 `?view=diff` 状态。

#### Scenario: 点击解析对比按钮

- **GIVEN** 用户位于 `/packages/pkg-001`
- **WHEN** 用户点击主操作「解析对比」按钮
- **THEN** URL SHALL 更新为 `/packages/pkg-001?view=diff`（D8 扩展）
- **AND** ParseDiffPanel SHALL 以 split-view 渲染（详见 L4-211）
- **AND** 「解析对比」按钮 SHALL 切换为选中态（橙色填充保持）

#### Scenario: 命令面板触发等价

- **GIVEN** 用户位于 `/packages/pkg-001`，通过 `Cmd+K` 唤起命令面板
- **WHEN** 用户选择「操作 → 解析对比」
- **THEN** 结果 SHALL 与点击主操作「解析对比」按钮完全等价
- **AND** URL、ParseDiffPanel 状态、按钮选中态 SHALL 一致
- **AND** SHALL NOT 出现两条不一致的代码路径（统一通过 store 或 composable 触发）

### Requirement: 移动端按钮组降级

移动端 SHALL 将主操作按钮也部分收敛，保证不溢出。

#### Scenario: 移动端仅显示主 CTA + 更多

- **GIVEN** 视口宽度 < 1024px
- **WHEN** 顶部按钮组渲染
- **THEN** SHALL 显示：左侧「返回」+ 右侧「解析对比」（主 CTA）+「更多 ⋯」
- **AND** 「编辑」与「查看原文」SHALL 移入「更多 ⋯」下拉
- **AND** SHALL NOT 一行显示 4 个按钮导致溢出

#### Scenario: 移动端下拉菜单扩展

- **GIVEN** 移动端用户点击「更多 ⋯」
- **WHEN** 下拉展开
- **THEN** SHALL 列出 8 个操作（原 6 次操作 + 编辑 + 查看原文）
- **AND** 分组 SHALL 保持：编辑与查看原文归入「主操作」组置顶，其余分组不变
- **AND** 危险操作「删除」SHALL 仍置底 + 红色文字

### Requirement: 按钮状态与权限

按钮 SHALL 根据包状态显示禁用态，SHALL NOT 在不可操作时仍可点击。

#### Scenario: 重新解析中禁用

- **GIVEN** 用户已触发「重新解析」，API 进行中
- **WHEN** 下拉菜单展开
- **THEN** 「重新解析」SHALL 显示为禁用态 + 加载指示
- **AND** SHALL NOT 允许重复点击
- **AND** 其他操作 SHALL 保持可用

#### Scenario: 提取到库已提取

- **GIVEN** 当前包 `pkg-001` 已提取到库（库中存在 `source_package_id=pkg-001` 的条目）
- **WHEN** 下拉菜单展开
- **THEN** 「提取到库」SHALL 显示为"已提取"禁用态 + 灰色文字
- **AND** SHALL NOT 允许点击（避免幂等无意义调用）
- **AND** 鼠标悬浮 SHALL 显示 tooltip"该包已提取 N 个条目到库"

#### Scenario: 无文档时主操作禁用

- **GIVEN** 当前包 `pkg-001` 的 `documents` 列表为空（无任何文档）
- **WHEN** 渲染主操作按钮
- **THEN** 「解析对比」SHALL 显示为禁用态（无文档可对比）
- **AND** 「查看原文」SHALL 隐藏（无文档可查看）
- **AND** 「编辑」SHALL 保持可用（可编辑包元信息）
- **AND** 下拉中「重新解析」SHALL 禁用（无文档可解析）

## Open Questions

- 「同步到 Novel」是否在本期范围内？proposal 提到该按钮但未明确是否保留。建议保留（不动原逻辑），列为 Non-Goal 不改进。
- 主操作「编辑」点击后是否在当前页切换编辑模式，还是跳转独立编辑页？建议当前页切换（与 L4-201 原地编辑语义一致），design.md 确认。
- 下拉菜单分组是否需要可配置（用户自定义主操作）？建议 Non-Goal，保持固定主操作集合。
