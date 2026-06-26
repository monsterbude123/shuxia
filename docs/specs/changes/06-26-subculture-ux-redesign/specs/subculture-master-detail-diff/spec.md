# subculture-master-detail-diff

> L4-211
> 来源 Proposal: docs/specs/changes/06-26-subculture-ux-redesign/proposal.md
> 状态: draft
> 类型: MODIFIED
> 前置能力: subculture-library-browse (L4-201, 三栏 Swiss 布局) → 本能力推翻为两栏 + split-view

SubcultureLibrary 页面 SHALL 推翻上一轮 Swiss 三栏布局，重构为「两栏 master-detail + split-view 解析对比」布局（中栏 KPI 化条目列表 6fr + 右栏详情与解析对比 6fr），左栏包/分类树改为顶部 filter chip 行（详见 subculture-filter-chips），右栏 ParseDiffPanel 由上下堆叠改为左右分屏 diff，并保留 D5 Props/Emits 契约、D8 URL 状态、D9 移动端抽屉降级不变。

## MODIFIED Requirements

### Requirement: 两栏 master-detail 布局

> 来源: frontend/src/views/subculture/SubcultureLibrary.vue（L4-201 Swiss 三栏 2fr 6fr 4fr）
> 变更: 推翻三栏为两栏（6fr / 6fr），左栏树改为顶部 chip 行（见 subculture-filter-chips），顶栏改为命令面板入口 + 工作区切换器 + 单一主 CTA

#### Scenario: 进入库页默认两栏

- **GIVEN** 用户导航到 `/subculture-library`
- **WHEN** 页面渲染完成
- **THEN** 系统 SHALL 渲染两栏同屏布局：中栏（条目列表，6fr）+ 右栏（详情与解析对比，6fr）
- **AND** SHALL NOT 渲染独立的左栏包/分类树（已迁移为顶部 chip 行）
- **AND** 顶栏 SHALL 显示：命令面板入口（含 `Cmd+K` 提示）+ 工作区切换器 + 单一主 CTA「导入新包」
- **AND** SHALL NOT 显示双搜索框（已收敛到命令面板）
- **AND** SHALL NOT 嵌入 ShuXia 全局侧栏（首页/创作流水线/工作台/亚文化包/设置）

#### Scenario: 顶栏全局导航剥离

- **GIVEN** 用户位于 `/subculture-library`
- **WHEN** 渲染顶栏
- **THEN** 全局 ShuXia 侧栏（首页 / 创作流水线 / 工作台 / 亚文化包 / 设置）SHALL NOT 出现在库主区
- **AND** SHALL 收敛为顶栏「工作区切换器」下拉（点击展开工作区列表）
- **AND** 库主区 SHALL 独占视口宽度

#### Scenario: 移动端抽屉降级（保留 D9）

- **GIVEN** 视口宽度 < 1024px
- **WHEN** 渲染两栏布局
- **THEN** 系统 SHALL 折叠为单栏（中栏条目列表优先显示）
- **AND** 右栏详情 SHALL 改为抽屉（n-drawer），点击条目时从右侧滑入
- **AND** SHALL NOT 强制横向滚动
- **AND** 抽屉宽度 SHALL 占视口 ≥ 85%

### Requirement: split-view 解析对比替代上下堆叠

> 来源: frontend/src/views/subculture/components/ParseDiffPanel.vue（L4-200 D5 上下堆叠）
> 变更: ParseDiffPanel 内部展示样式由上下堆叠改为左右分屏 diff（类 VS Code diff editor），Props/Emits 契约保持不变（Non-Goal: 不重写组件契约）

#### Scenario: 选中条目渲染 split-view

- **GIVEN** 用户在中栏点击条目 `edgerunner`（`entryId=item-abc`，`source_doc_file=yiuti.md`）
- **WHEN** 右栏渲染 ParseDiffPanel
- **THEN** ParseDiffPanel SHALL 接收 Props `entryId="item-abc"` / `sourceFile="yiuti.md"` / `parsedContent={...}`（D5 契约不变）
- **AND** 内部 SHALL 渲染左右分屏：左侧原文 raw markdown（6fr）+ 右侧解析后字段（6fr）
- **AND** SHALL NOT 渲染上下堆叠布局
- **AND** 两侧 SHALL 同屏可见，中间有可拖拽分隔条（可选）或固定 50/50

#### Scenario: split-view 窄屏回退（Q5）

- **GIVEN** 视口宽度 < 1024px 且右栏抽屉已打开
- **WHEN** ParseDiffPanel 渲染
- **THEN** split-view SHALL 自动回退为上下堆叠（原文在上，解析后字段在下）
- **AND** 两侧标题 SHALL 保持「原文 (Raw Markdown)」/「解析后字段」
- **AND** 回退 SHALL 自动触发，无需用户切换

#### Scenario: 双向跳转保留（D5 Emits 不变）

- **GIVEN** split-view 右侧某字段标注 `source_doc_file=yiuti.md`
- **WHEN** 用户点击该字段的「查看原文」链接
- **THEN** ParseDiffPanel SHALL emit `navigate-to-file` 事件，payload 为 `"yiuti.md"`
- **AND** 父组件 SHALL 处理跳转（在新 tab 打开 `/packages/{source_package_id}/docs/yiuti.md`）
- **AND** SHALL NOT 修改 D5 既定的 Emits 契约

#### Scenario: 内联重新解析保留（D5 Emits 不变）

- **GIVEN** split-view 顶部显示「重新解析此文档」按钮
- **WHEN** 用户点击该按钮
- **THEN** ParseDiffPanel SHALL emit `reparse-doc` 事件，payload 为当前 `sourceFile`
- **AND** 父组件 SHALL 调用 `POST /api/packages/{id}/reparse`（D3 同步事务）
- **AND** 完成后 SHALL 刷新右侧解析后字段
- **AND** 左侧 raw markdown SHALL 保持不变

### Requirement: 右栏空态承载（与 subculture-actionable-empty-state 联动）

> 来源: SubcultureLibrary.vue 右栏"未选择条目"纯文字
> 变更: 空态改为引导卡片，详见 subculture-actionable-empty-state（L4-214）

#### Scenario: 未选中条目显示引导卡

- **GIVEN** 用户进入库页且未选中任何条目（URL 无 `entry` query）
- **WHEN** 右栏渲染
- **THEN** 右栏 SHALL 渲染 `EmptyStateGuide` 引导卡片（详见 L4-214）
- **AND** SHALL NOT 显示纯文字"未选择条目"
- **AND** SHALL NOT 渲染 ParseDiffPanel

#### Scenario: 选中条目后空态消失

- **GIVEN** 右栏显示空态引导卡
- **WHEN** 用户在中栏点击某条目
- **THEN** 右栏 SHALL 移除引导卡
- **AND** SHALL 渲染 ParseDiffPanel split-view
- **AND** URL SHALL 追加 `&entry={item-id}`（D8）

### Requirement: URL 状态扩展（D8 增量）

> 来源: useSubcultureLibrary store（L4-201 D8 URL query 双向同步）
> 变更: 在既有 `package` / `entry` / `tab` / `source_doc_file` 基础上新增 `view` query 表达视图状态

#### Scenario: 视图状态写入 URL

- **GIVEN** 用户在右栏点击「切换到解析对比」按钮
- **WHEN** ParseDiffPanel 切换到 split-view
- **THEN** URL SHALL 追加 `&view=diff`
- **AND** 刷新页面 SHALL 自动恢复 split-view 状态
- **AND** SHALL 使用 `router.replace` 而非 `push`（避免 history 污染）

#### Scenario: 默认视图无 query

- **GIVEN** 用户进入 `/subculture-library` 且未操作右栏
- **WHEN** 渲染页面
- **THEN** URL SHALL NOT 包含 `view` query
- **AND** 右栏 SHALL 默认显示详情模式（非 diff）
- **AND** 选中条目后右栏 SHALL 默认显示详情卡，用户主动点击「解析对比」才进入 `view=diff`

#### Scenario: 视图状态可分享

- **GIVEN** 用户位于 `/subculture-library?package=pkg-001&entry=item-abc&view=diff`
- **WHEN** 用户复制 URL 到新浏览器 tab 打开
- **THEN** 新 tab SHALL 恢复：包筛选 pkg-001 + 选中 item-abc + split-view 解析对比
- **AND** ParseDiffPanel SHALL 自动加载该条目的两侧内容

### Requirement: 顶栏命令面板入口联动

> 来源: SubcultureLibrary.vue 顶栏（L4-201 顶栏按钮组平铺）
> 变更: 顶栏收敛为命令面板入口 + 工作区切换器 + 单一主 CTA，命令面板触发跳转/操作详见 subculture-command-palette（L4-210）

#### Scenario: 顶栏命令面板入口可见

- **GIVEN** 用户位于 `/subculture-library`
- **WHEN** 顶栏渲染
- **THEN** 顶栏 SHALL 显示命令面板入口按钮（含放大镜图标 + `Cmd+K` 提示文字）
- **AND** 点击该按钮 SHALL 唤起命令面板（详见 L4-210）
- **AND** 顶栏 SHALL NOT 显示独立的"搜索包"与"搜索条目"输入框

#### Scenario: 单一主 CTA

- **GIVEN** 顶栏渲染
- **WHEN** 用户查看主操作区
- **THEN** 顶栏 SHALL 仅显示一个主 CTA 按钮「导入新包」（橙色 #F97316）
- **AND** 点击 SHALL 导航到 `/import`
- **AND** SHALL NOT 显示"+ 新建条目" / "从亚文化包提取"等次级按钮（已收敛到命令面板操作组或右栏空态引导卡）

## Open Questions

- split-view 中间分隔条是否支持用户拖拽调整左右比例？proposal 标注"可拖拽分隔条（可选）"，建议初版固定 50/50，拖拽列为 P2。
- 右栏抽屉（移动端）打开时是否遮蔽中栏列表？建议半遮蔽 + 列表仍可点击切换条目，避免来回关闭抽屉。
- `view=diff` 与 ParseDiffPanel 在 PackageDetailView 的复用是否也需要 `?view=diff`？建议是，保持一致。
