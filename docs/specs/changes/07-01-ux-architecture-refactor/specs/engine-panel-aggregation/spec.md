# engine-panel-aggregation

> L2-140
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C5.1 / C5.2
> 关联决策: D5 (ParseDiffPanel 契约不变)
> 状态: draft
> 类型: MODIFIED

`GlobalAuditView.vue` 现有 3 个 Tab（六维 / 涟漪 / 主题）SHALL 保留不变；新增路由 `/writing/:novelId/engines` 作为"引擎能力"统一入口，聚合 6 大能力（六维 / 涟漪 / 主题 / 武戏 / 文戏 / 枚举）。`ChapterWrite.vue` SHALL 抽出 `useEnginePanel` composable，武戏（`combatScore`）/ 文戏（`dramaScore`）调用逻辑从内联迁出，渲染侧边 `EnginePanel.vue` 独立组件。**后端无需新增端点**（武戏/文戏/六维/涟漪/主题 API 均已存在）。**业务价值**：用户从单入口总览作品所有引擎能力评分；武戏/文戏从章节内联区剥离，避免评分组件与编辑器混杂。

## ADDED Requirements

### Requirement: 引擎能力统一入口路由

> 来源: 路由表无 `/writing/:novelId/engines`
> 变更: 路由表新增 `meta.group='writing'`

#### Scenario: 路由注册

- **GIVEN** 路由表新增 `/writing/:novelId/engines`
- **WHEN** 读取路由
- **THEN** `name` SHALL 为 `'engine-hub'`
- **AND** `meta.group` SHALL 为 `'writing'`
- **AND** `meta.order` SHALL 排在 GlobalAudit（`/audit`）之后
- **AND** `meta.label` SHALL 为"引擎能力"

#### Scenario: 路由表 meta 一致性

- **GIVEN** 引擎能力路由注册
- **WHEN** 侧栏按 meta 派生
- **THEN** SHALL 在"写作模块" group 内显示"引擎能力"子菜单
- **AND** SHALL NOT 出现"双源"硬编码（meta 是唯一来源）

#### Scenario: 深链访问

- **GIVEN** 用户访问 `/writing/novel-001/engines`
- **WHEN** 路由解析
- **THEN** SHALL 加载 `EngineHubView.vue` 组件
- **AND SHALL NOT` 404` 或重定向

### Requirement: EngineHubView 6 大能力聚合

> 6 大能力: 六维 (six-dim) / 涟漪 (ripple) / 主题 (theme) / 武戏 (combat) / 文戏 (drama) / 枚举 (enumerate)

#### Scenario: 6 Tab 渲染

- **GIVEN** EngineHubView 挂载
- **WHEN** 渲染完成
- **THEN** SHALL 渲染 6 个 Tab：六维 / 涟漪 / 主题 / 武戏 / 文戏 / 枚举
- **AND** 前 3 个 Tab（六维/涟漪/主题） SHALL 复用 GlobalAuditView 现有图表组件
- **AND** 武戏/文戏 SHALL 渲染 EnginePanel 组件
- **AND** 枚举 SHALL 渲染 EngineEnumeratePanel 组件（见 engine-enumerate spec）

#### Scenario: 默认 Tab

- **GIVEN** 用户首次进入 EngineHubView
- **WHEN** 视觉渲染
- **THEN** SHALL 默认激活"六维"Tab（与 GlobalAudit 一致）
- **AND** SHALL NOT 默认激活其他 Tab

#### Scenario: 跨 Tab 状态保持

- **GIVEN** 用户在"六维"Tab 加载了数据
- **WHEN** 切换到"涟漪"再切回"六维"
- **THEN** SHALL 保留"六维"已加载数据（不重新请求）
- **AND** SHALL NOT 重新触发 API 调用

#### Scenario: 全局刷新

- **GIVEN** EngineHubView 已加载
- **WHEN** 用户点击"全部刷新"按钮
- **THEN** SHALL 并发调用 6 个 Tab 对应 API
- **AND** SHALL NOT 串行调用（避免慢）

### Requirement: GlobalAuditView 现有能力保留

> 来源: frontend/src/views/writing/GlobalAuditView.vue（已有 3 Tab）
> 变更: 保持现状不变

#### Scenario: 现有 3 Tab 仍渲染

- **GIVEN** 用户访问 `/writing/novel-001/audit`
- **WHEN** 渲染完成
- **THEN** SHALL 仍显示"伏笔审计" / "节奏热力" / "主题密度" 3 Tab（注：实际 Tab 名以 GlobalAuditView 为准，proposal §C5.1 描述为"六维/涟漪/主题"是合并表述）
- **AND** SHALL NOT 出现回归

#### Scenario: 路由不破坏

- **GIVEN** GlobalAuditView 重构
- **WHEN** 路由表读取
- **THEN** `/writing/:novelId/audit` SHALL 仍可访问
- **AND** SHALL NOT 重定向到 `/engines`

### Requirement: `useEnginePanel` composable 抽出

> 来源: frontend/src/views/writing/ChapterWrite.vue 行 325-343（combatScore/dramaScore 内联）
> 变更: 抽离为 `composables/useEnginePanel.ts`

#### Scenario: composable 导出

- **GIVEN** 文件 `frontend/src/composables/useEnginePanel.ts` 存在
- **WHEN** 业务组件 import
- **THEN** SHALL 获得 `useEnginePanel(novelId, chapterNum)` 函数
- **AND** 返回 `{ combatScore, dramaScore, combatLoading, dramaLoading, refreshCombat, refreshDrama, computedCombat, computedDrama }`
- **AND** SHALL 保留原有所有依赖（`editorContent` 等状态不丢失）

#### Scenario: 调用等价

- **GIVEN** ChapterWrite 内联调用 `combatScore(chapterNum)` / `dramaScore(chapterNum)`
- **WHEN** 重构后调用 `useEnginePanel(novelId, chapterNum).combatScore.value` / `.dramaScore.value`
- **THEN** SHALL 返回相同数据结构
- **AND** SHALL NOT 改变原有响应式行为（自动重算依赖不变）

### Requirement: 武戏/文戏独立 `EnginePanel` 组件

> 来源: ChapterWrite.vue 内联
> 变更: 新建 `components/engine/EnginePanel.vue`

#### Scenario: Props 接口

- **GIVEN** 业务组件 import
- **WHEN** 使用
- **THEN** Props SHALL 包含：
  - `type: 'combat' | 'drama'`
  - `score: CombatScore | DramaScore | null`
  - `loading: boolean`
  - `onRefresh?: () => void`
- **AND** SHALL NOT 包含具体业务 novelId/chapterNum（由调用方管理）

#### Scenario: 雷达图渲染

- **GIVEN** `type='combat'` + 完整 `score` 数据
- **WHEN** EnginePanel 渲染
- **THEN** SHALL 渲染 4 维雷达图（武戏四维：力量/速度/技巧/心理）
- **AND** SHALL 显示总分（如 87/100）
- **AND** SHALL NOT 仅显示数字

#### Scenario: 维度细项展示

- **GIVEN** `type='drama'` + 完整 `score` 数据
- **WHEN** EnginePanel 渲染
- **THEN** SHALL 渲染 5 维雷达图（文戏温度：冲突/共情/节奏/伏笔/对话）
- **AND** SHALL 在雷达图下方列出各维度得分 + 评价
- **AND** SHALL NOT 仅显示总分

#### Scenario: 加载态

- **GIVEN** `loading=true`
- **WHEN** 视觉渲染
- **THEN** SHALL 显示 skeleton 雷达图 + 维度细项占位
- **AND** SHALL NOT 闪现 0 分（误导用户）

#### Scenario: 错误态

- **GIVEN** `score=null` + `loading=false`（请求失败）
- **WHEN** 视觉渲染
- **THEN** SHALL 显示错误占位"评分暂不可用" + "重试"按钮
- **AND** SHALL NOT 显示空白或 0 分

### Requirement: ChapterWrite 集成 EnginePanel

> 来源: ChapterWrite.vue 行 325-343（内联）
> 变更: 改为在右侧面板挂载 EnginePanel

#### Scenario: 右侧面板渲染

- **GIVEN** ChapterWrite 渲染
- **WHEN** 视觉渲染
- **THEN** 编辑区右侧 SHALL 渲染 EnginePanel（武戏）
- **AND** 文戏 EnginePanel 位于武戏下方（堆叠）
- **AND** SHALL NOT 出现在编辑区内（与编辑器混杂）

#### Scenario: 编辑器字数变化触发重算

- **GIVEN** 编辑区字数从 1000 变为 2000
- **WHEN** debounce 1s 后
- **THEN** SHALL 自动调用 `refreshCombat()` / `refreshDrama()`
- **AND** EnginePanel 雷达图 SHALL 更新
- **AND** SHALL NOT 每次按键都调用（防抖）

#### Scenario: 章节切换重置

- **GIVEN** 用户切换到章节 6
- **WHEN** 切换完成
- **THEN** EnginePanel SHALL 清空旧章节数据
- **AND** SHALL 自动加载章节 6 的评分
- **AND** SHALL NOT 显示章节 5 残留数据

## Open Questions

- EngineHubView 是否需要支持"切换作品"（从下拉选其他 novelId）？初版 URL 已含 novelId，无需组件内切换。
- 6 大能力的雷达图颜色是否需统一调色板？参考 GlobalAuditView 现有配色。
- 引擎能力是否需要导出报告（PDF / JSON）？proposal 未提及，列为 Non-Goal。
- 武戏/文戏独立面板是否仅在 ChapterWrite 可见，还是 GlobalAudit 也可见？本 spec 仅覆盖 ChapterWrite 集成，GlobalAudit 集成由后续 spec 覆盖。
