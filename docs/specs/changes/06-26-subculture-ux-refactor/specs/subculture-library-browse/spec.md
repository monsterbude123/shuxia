# subculture-library-browse

> L4-201
> 来源 Proposal: specs/06-26-subculture-ux-refactor/proposal.md
> 状态: draft

SubcultureLibrary 页面 SHALL 按 Swiss Modernism 网格风重构为三栏同屏布局（左:包/分类树 / 中:条目列表 / 右:详情对比），消除当前 5-Tab + 模态编辑割裂体验，支持搜索/筛选/批量操作/原地编辑/原文跳转。

## MODIFIED Requirements

### Requirement: 三栏网格布局

> 来源: frontend/src/views/subculture/SubcultureLibrary.vue（当前 5-Tab + n-modal 编辑）
> 变更: 整体重构为 12 列 Swiss 网格三栏同屏，紫色 #7C3AED 主调 + 橙 #F97316 CTA + Fira Code/Sans 字体

#### Scenario: 进入库页面默认三栏

- **WHEN** 用户导航到 `/subculture-library`
- **THEN** 系统 SHALL 渲染三栏布局：左栏（包/分类树）+ 中栏（条目列表）+ 右栏（详情/原文对比）
- **AND** 三栏 SHALL 同屏可见，无需切换
- **AND** 顶栏 SHALL 显示"SHUXIA / 亚文化工作区"标题 + 工作区包选择器 + "导入新包" CTA 按钮
- **AND** 主题色 SHALL 使用 `#7C3AED`（紫）作为主调，`#F97316`（橙）作为 CTA 强调色
- **AND** 等宽文本（标签/计数）SHALL 使用 Fira Code 字体

#### Scenario: 移动端降级

- **GIVEN** 视口宽度 < 1024px
- **WHEN** 渲染三栏布局
- **THEN** 系统 SHALL 折叠为单栏 + 抽屉式切换（优先级：列表 > 详情 > 树）
- **AND** SHALL NOT 强制横向滚动

### Requirement: 左栏包/分类树

左栏 SHALL 以树形结构展示"包 → 分类"层级，每节点显示条目计数。

#### Scenario: 选择包筛选列表

- **GIVEN** 左栏树根节点为"全部"，下含 `赛博朋克2077` / `古风仙侠` 两个包节点
- **WHEN** 用户点击 `赛博朋克2077` 节点
- **THEN** 中栏列表 SHALL 只显示 `source_package_id=赛博朋克2077` 的条目
- **AND** 节点 SHALL 展开，显示该包下的 5 个分类子节点（术语/梗/风格/参考/圈层）及计数

#### Scenario: 选择分类筛选列表

- **GIVEN** 用户已展开 `赛博朋克2077` 节点
- **WHEN** 用户点击子节点"术语 · 32"
- **THEN** 中栏列表 SHALL 只显示该包 + `terminology` 类型的条目
- **AND** 当前选中节点 SHALL 用紫色高亮

#### Scenario: 树节点空态

- **GIVEN** 某包无 `meme` 分类条目
- **WHEN** 渲染该包子节点
- **THEN** "梗 · 0" 节点 SHALL 显示为灰色不可点击
- **AND** SHALL NOT 隐藏该节点（保持 5 分类结构完整）

### Requirement: 中栏条目列表与搜索

中栏 SHALL 显示筛选后的条目列表，顶部提供实时搜索框。

#### Scenario: 实时搜索过滤

- **GIVEN** 中栏列表显示 32 个术语条目
- **WHEN** 用户在搜索框输入 "edgerunner"
- **THEN** 列表 SHALL 实时过滤为名称、`content.entries[].key/value`、`tags` 任意字段包含 "edgerunner" 的条目
- **AND** 延迟 SHALL ≤ 200ms
- **AND** 搜索框 SHALL 显示"找到 N 个匹配"计数

#### Scenario: 列表为空态引导

- **GIVEN** 当前筛选条件下无任何条目
- **WHEN** 渲染中栏
- **THEN** 系统 SHALL 显示空态引导卡片，包含"导入新包"与"新建条目"两个 CTA
- **AND** SHALL NOT 显示空白区域或 `undefined`

### Requirement: 多选与批量操作

中栏列表 SHALL 支持多选，选中后底部出现批量操作栏。

#### Scenario: 多选触发批量栏

- **GIVEN** 中栏列表显示多个条目
- **WHEN** 用户勾选 3 个条目复选框
- **THEN** 底部 SHALL 出现批量操作栏，显示"已选 3 项"
- **AND** 操作栏 SHALL 包含按钮：删除、导出、移动分类
- **AND** 列表 SHALL 保持滚动位置不跳动

#### Scenario: 批量删除确认

- **GIVEN** 用户已勾选 3 项并点击"删除"
- **WHEN** 弹出确认弹窗并用户确认
- **THEN** 系统 SHALL 调用 DELETE 接口删除 3 个条目
- **AND** 列表 SHALL 移除这 3 行
- **AND** 批量操作栏 SHALL 消失

### Requirement: 右栏详情与原地编辑

点击中栏条目 SHALL 在右栏显示详情面板，包含解析对比 + 操作按钮 + 原地编辑模式。

#### Scenario: 点击条目显示详情

- **GIVEN** 用户在中栏点击条目 `edgerunner`
- **WHEN** 右栏渲染详情
- **THEN** 右栏 SHALL 显示：条目名称、类型 tag、tags、解析对比子面板（raw ↔ 解析后字段）
- **AND** 底部 SHALL 显示按钮组：编辑、查看原文、删除
- **AND** SHALL NOT 弹出模态框

#### Scenario: 点击编辑切换原地模式

- **GIVEN** 右栏显示 `edgerunner` 详情
- **WHEN** 用户点击"编辑"按钮
- **THEN** 右栏 SHALL 切换为编辑表单（名称/类型/entries/tags 字段可编辑）
- **AND** SHALL NOT 弹出 n-modal
- **AND** 顶部 SHALL 显示"保存"与"取消"按钮

#### Scenario: 点击查看原文新 tab 打开

- **GIVEN** 当前条目 `source_doc_file="yiuti.md"`、`source_package_id="pkg-001"`
- **WHEN** 用户点击"查看原文"
- **THEN** 系统 SHALL 在新浏览器 tab 打开 `/packages/pkg-001/docs/yiuti.md`
- **AND** 当前库页面 SHALL 保持不跳转

#### Scenario: 详情面板历史条目无原文按钮

- **GIVEN** 选中条目 `source_doc_file=null`
- **WHEN** 渲染右栏详情
- **THEN** "查看原文"按钮 SHALL NOT 渲染
- **AND** 其他按钮（编辑、删除）SHALL 正常显示

### Requirement: URL 状态可分享

库页面的筛选/选中状态 SHALL 反映到 URL query，支持分享定位。

#### Scenario: 选包后 URL 更新

- **WHEN** 用户在左栏选择 `赛博朋克2077` 包
- **THEN** URL SHALL 更新为 `/subculture-library?package=pkg-001`
- **AND** 刷新页面 SHALL 恢复到该包筛选状态

#### Scenario: 选中条目 URL 更新

- **WHEN** 用户在中栏点击条目 `item-abc`
- **THEN** URL SHALL 追加 `&item=item-abc`
- **AND** 刷新 SHALL 自动滚动到该条目并在右栏显示其详情

## Open Questions

- 三栏宽度比例是固定（如 2/6/4）还是用户可拖拽调整？proposal 线框图标注"6列/3列"但未说明拖拽。
- 工作区包选择器（顶栏 [包: 赛博朋克2077 ▾]）与左栏包树是否冗余？是否应合并为单一入口？
- 批量"移动分类"是否需要新增 API（当前 `PUT /subculture-library/{id}` 只支持单条更新）？
