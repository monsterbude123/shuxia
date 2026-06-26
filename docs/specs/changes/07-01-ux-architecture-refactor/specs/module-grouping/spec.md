# module-grouping

> L1-100
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C1
> 关联决策: D2 (6 大 group 确认) / D7 (routeResolver composable)
> 状态: draft
> 类型: MODIFIED

侧栏 SHALL 从 5 项扁平菜单重构为 **6 大 group**（首页 / 亚文化库 / 写作模块 / 工作台 / 书目管理 / 设置），每条路由 SHALL 携带 `meta.group` + `meta.order` 元数据，侧栏 group 列表 SHALL 从路由元数据派生而非硬编码。`App.vue::navigate` 函数 SHALL 抽取为独立 `useRouteResolver` composable，删除 17 个 MAP 硬编码（含 `onBookPicked` 重复的同份 MAP），消除 DRY 违反。**业务价值**：用户可在统一心智模型下定位任意功能（按 6 大 group 二分查找）；新增路由无需同步修改侧栏与 navigate 两处，避免遗漏导致菜单漂移；route 名称 → 路径解析为单一可测试单元。

## MODIFIED Requirements

### Requirement: 路由元数据 `meta.group` 标记

> 来源: frontend/src/router/index.ts（25 路由全部无 `meta`）
> 变更: 每条路由 SHALL 携带 `meta: { group, order, label, icon? }`，侧栏 SHALL 从 `router.getRoutes()` 派生

#### Scenario: 路由表携带 group 元数据

- **GIVEN** 路由 `/writing/:novelId/audit`（name=`global-audit`）已注册
- **WHEN** 读取该路由记录
- **THEN** `route.meta.group` SHALL 为 `"writing"`（写作模块 group）
- **AND** `route.meta.order` SHALL 为非负整数（group 内排序权重）
- **AND** `route.meta.label` SHALL 为字符串（侧栏显示名）
- **AND** SHALL NOT 缺少 `meta` 字段

#### Scenario: 6 大 group 值枚举

- **GIVEN** 25 路由全部携带 `meta.group`
- **WHEN** 收集去重 `meta.group` 值
- **THEN** SHALL 仅包含以下 6 个值：`"home"` / `"subculture"` / `"writing"` / `"workbench"` / `"novels"` / `"settings"`
- **AND** SHALL NOT 出现非枚举字符串（typo / 旧 key）

#### Scenario: group 内顺序稳定

- **GIVEN** group `writing` 含多条路由
- **WHEN** 侧栏按 `meta.order` 升序展开
- **THEN** 顺序 SHALL 在每次渲染保持一致（同 order 字段值排序）
- **AND** SHALL NOT 出现顺序漂移（不同刷新得到不同顺序）

### Requirement: 侧栏 6 大 group 分组渲染

> 来源: frontend/src/App.vue::menuOptions 行 265-271（5 项扁平）
> 变更: 侧栏 SHALL 使用 `n-menu` 的 `type="group"` 机制，按 `meta.group` 分组渲染，可折叠/展开

#### Scenario: 默认渲染 6 大 group

- **GIVEN** 用户进入任意页面（侧栏可见）
- **WHEN** 侧栏渲染
- **THEN** SHALL 渲染 6 个 group 标题：首页 / 亚文化库 / 写作模块 / 工作台 / 书目管理 / 设置
- **AND** 每个 group SHALL 包含至少 1 个子菜单项
- **AND** SHALL NOT 渲染扁平单层菜单

#### Scenario: group 折叠/展开

- **GIVEN** 侧栏已渲染，"写作模块" group 当前为展开态
- **WHEN** 用户点击 "写作模块" group 标题
- **THEN** SHALL 折叠为仅显示 group 标题
- **AND** 再次点击 SHALL 恢复展开
- **AND** SHALL NOT 影响其他 group 的折叠状态

#### Scenario: 当前路由高亮

- **GIVEN** 用户位于 `/writing/novel-001/audit`
- **WHEN** 侧栏渲染
- **THEN** "写作模块" group SHALL 处于展开态
- **AND** 对应子菜单项 SHALL 显示高亮样式
- **AND** SHALL NOT 需要用户手动展开 group 才能看到高亮

#### Scenario: 侧栏 group 列表与路由表同源

- **GIVEN** 新增一条路由 `meta.group="settings"`
- **WHEN** 侧栏渲染
- **THEN** SHALL 自动在"设置"group 出现该子项
- **AND** SHALL NOT 需要修改 App.vue 任何代码

### Requirement: `useRouteResolver` composable 新建

> 来源: frontend/src/App.vue::navigate 行 282-321（17 MAP）+ onBookPicked 行 323-350（重复同份 17 MAP）
> 变更: 抽离为 `composables/useRouteResolver.ts`，提供 `resolve(key, novelId?)` 接口，删除两处 MAP

#### Scenario: composable 导出 resolve 函数

- **GIVEN** 文件 `frontend/src/composables/useRouteResolver.ts` 存在
- **WHEN** 业务组件 `import { useRouteResolver } from '...'`
- **THEN** SHALL 获得 `resolve(key: string, novelId?: string): string` 函数
- **AND** SHALL 接受 novelId 参数（工作台子路由需要）
- **AND** SHALL 接受不带 novelId（顶级路由）

#### Scenario: resolve 顶级路由

- **GIVEN** 调用 `resolve("/import")`
- **WHEN** 函数执行
- **THEN** SHALL 返回 `"/import"`
- **AND** SHALL NOT 抛出未捕获异常
- **AND** SHALL NOT 出现末尾 `/` 不规范

#### Scenario: resolve 写作子路由

- **GIVEN** 调用 `resolve("/writing/cast", "novel-001")`
- **WHEN** 函数执行
- **THEN** SHALL 返回 `"/writing/novel-001/cast"`
- **AND** SHALL 复用 Vue Router `router.resolve({ name: 'cast', params: { novelId: 'novel-001' } })` 风格

#### Scenario: resolve 无 novelId 且需 novelId 路由

- **GIVEN** 调用 `resolve("/writing/cast")` 无 novelId
- **WHEN** 函数执行
- **THEN** SHALL 返回 `"/writing/novels"`（书目管理列表兜底）
- **AND** SHALL NOT 跳转至 `/writing/cast`（无 novelId 触发路由不匹配）

#### Scenario: 17 个 MAP 删除

- **GIVEN** 旧 `navigate` 函数包含 17 个 MAP 硬编码（`/writing/overview/world` / `/writing/cast` / `/writing/design/main` / `/writing/volume` / `/writing/foreshadows/recover` / `/writing/plan/enum` / `/writing/chapter/write` / `/writing/audit/rhythm` 等）
- **WHEN** 重构完成
- **THEN** SHALL NOT 在 `App.vue` 中出现 `MAP: Record<string, ...>` 字面量
- **AND** `onBookPicked` SHALL NOT 重复任何 MAP
- **AND** SHALL NOT 出现 `/writing/overview/world` 等 dead key 引用

### Requirement: App.vue navigate 函数改用 composable

> 来源: frontend/src/App.vue::navigate 行 282-321
> 变更: App.vue 内 navigate 函数 SHALL 改为 `useRouteResolver().resolve(...)` 单一调用

#### Scenario: navigate 函数瘦身

- **GIVEN** navigate 函数重构完成
- **WHEN** 读取 navigate 函数源码
- **THEN** 函数体 SHALL ≤ 10 行（仅含 `if (key === "_pipeline_header") return` 守卫 + `const resolved = routeResolver.resolve(key, novelId)` + `router.push(resolved)` + 选书兜底）
- **AND** SHALL NOT 包含任何 `MAP` / `Record<` 字面量

#### Scenario: onBookPicked 去重

- **GIVEN** onBookPicked 函数重构完成
- **WHEN** 读取 onBookPicked 源码
- **THEN** SHALL 调用 `routeResolver.resolve(pendingMenuKey, novelId)` 一次
- **AND** SHALL NOT 重复任何 MAP 字面量
- **AND** SHALL 行为与旧实现等价（novelId 选完后跳转正确路径）

#### Scenario: 选书对话框未触发

- **GIVEN** 用户已选择作品（`novelId` 存在）
- **WHEN** 点击侧栏"写作模块 → 卷宗"子菜单
- **THEN** SHALL 直接跳转 `/writing/{novelId}/volume/1`
- **AND** SHALL NOT 弹出选书对话框

#### Scenario: 选书对话框触发

- **GIVEN** 用户未选择任何作品
- **WHEN** 点击"写作模块"group 内任意子菜单
- **THEN** SHALL 弹出选书对话框（复用现有 `showBookPicker` / `pendingMenuKey`）
- **AND** 用户选书后 SHALL 跳转至 `routeResolver.resolve(key, pickedNovelId)` 结果
- **AND** SHALL NOT 跳过选书直接跳转 `/writing/novels`

### Requirement: 顶级路由解析回归兼容

> 来源: App.vue 行 319 `router.push(normKey)`（无 MAP 命中分支）
> 变更: routeResolver SHALL 覆盖所有当前 navigate 处理的 key（含顶级路由）

#### Scenario: 顶级路由 key 命中

- **GIVEN** 调用 `resolve("/subculture-library")`
- **WHEN** 函数执行
- **THEN** SHALL 返回 `"/subculture-library"`
- **AND** SHALL NOT 误识别为写作子路由
- **AND** SHALL NOT 触发选书对话框

#### Scenario: 未识别 key 回退

- **GIVEN** 调用 `resolve("/some/unknown/route")`（无对应路由）
- **WHEN** 函数执行
- **THEN** SHALL 返回 `"/some/unknown/route"` 原值（让 Vue Router 处理）
- **AND** SHALL NOT 抛错或静默跳转首页

### Requirement: 路由表改动向后兼容

> 来源: 现有 25 路由（路径 + name 不变）
> 变更: 仅添加 `meta` 字段，路径与 name SHALL NOT 变更

#### Scenario: 路径与 name 不变

- **GIVEN** 任意现有路由（如 `/writing/:novelId/cast`）
- **WHEN** 重构后读取路由
- **THEN** `path` SHALL 与重构前完全一致
- **AND** `name` SHALL 与重构前完全一致
- **AND** SHALL NOT 出现路径或 name 重命名（书签/深链不破坏）

#### Scenario: E2E 路由清单回归

- **GIVEN** `e2e/pages/all-routes.spec.ts` 已列出全部 22 路由
- **WHEN** 跑 E2E Phase 1
- **THEN** SHALL 全部 22 路由仍可通过深链访问（`/writing/novel-xxx/cast` 等）
- **AND** SHALL NOT 出现 404 或路由不匹配

## Open Questions

- `useRouteResolver` 是否需要支持 query 传递（如 `?entry=xxx`）？当前 navigate 函数未传 query，倾向于初版仅返回 path，后续扩展。
- 6 大 group 的中英文 `label` 映射（`meta.label` 默认中文）是否需要支持 i18n？项目暂无 i18n 框架，建议初版硬编码中文，列为 Non-Goal。
- 侧栏 group 是否需要支持"按角色动态隐藏"（如普通用户不显示工作台）？当前无角色体系，列为 Non-Goal。
- 旧 navigate 函数中"`/workbench` 跳转 `/writing/novels`"的 redirect 行为是否也并入 routeResolver？该行为属于路由重定向，保留 router redirect 配置即可。
