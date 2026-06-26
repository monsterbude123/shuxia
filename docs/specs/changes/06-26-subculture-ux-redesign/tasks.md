# Tasks: 06-26-subculture-ux-redesign

> 编写日期: 2026-06-26
> 关联 design: `docs/specs/changes/06-26-subculture-ux-redesign/design.md`
> 关联 spec: L4-210 ~ L4-215（6 前端 UX 能力 / 34 Req / 96 Scenario）+ L1-050 ~ L4-201（5 后端能力 / 40 Scenario，来自 refactor）
> 关联决策: D1-D9（详见 design.md §3）+ D1ref-D3ref（详见 design.md §0）
> 总预计耗时: 36.25h（refactor 后端 P1-P2: 10.25h 已完成）+ 19h（redesign 前端 P1-P8: 已完成）
> 执行原则: TDD 红绿重构 + DOC SYNC GATE + vision-audit 三阶段验收

## 后端基础（来自 06-26-subculture-ux-refactor，P1-P2，全部已完成）

> 后端所有工作已在 refactor 变更中实现完毕。详见 `design.md §0` 的 D1ref-D3ref 决策摘要。
> 原有 refactor tasks.md 中 P1（8 任务 / 7.25h）+ P2（6 任务 / 3h）全部 [x]。

| Phase | 内容 | 任务数 | 状态 |
|-------|------|--------|------|
| P1 (refactor) | Schema 迁移 + 双层存储 + reparse 同步事务 | 8 | ✅ 全部完成 |
| P2 (refactor) | 5 个新 API 端点 | 6 | ✅ 全部完成 |
| P3 (refactor) | ParseDiffPanel + useSubcultureLibrary 骨架 | 5 | ✅ 全部完成 |
| P4 (refactor) | Swiss 三栏重构（已被 P8 推翻） | 7 | ✅ 已完成但已废弃 |
| P5 (refactor) | 解析对比 Tab | 5 | ✅ 全部完成 |
| P6 (refactor) | ImportView 串行流程 | 3 | ✅ 全部完成 |

---

## Phase 1: 基础设施 (P1, 2h)

> 基础常量、store 扩展、composable 骨架 — 不接入 UI，可独立合并

- [x] **1.1** 新建 `typeBadgeConfig.ts` 常量文件 (30min)
  - 路径: `frontend/src/views/subculture/constants/typeBadgeConfig.ts`
  - 内容: `EntryType` 类型 + `TYPE_BADGE_CONFIG` 5 类型映射（颜色/SVG图标/文字）+ `UNKNOWN_BADGE_CONFIG` + `getBadgeConfig(type)` 函数
  - 图标来源: `lucide-vue-next`（Tag/Zap/Palette/Bookmark/Users/HelpCircle）
  - 配色: terminology=#3B82F6 / meme=#F97316 / style=#7C3AED / reference=#10B981 / preference=#EAB308 / unknown=#9CA3AF
  - 涉及 spec: L4-212 scenario "5 类型徽章配色映射" / "未知类型回退"
  - 涉及决策: D5
  - TDD: 先写 `typeBadgeConfig.test.ts` 覆盖 5 类型 + unknown 回退 + console.warn

- [x] **1.2** 新建 `TypeBadge.vue` 组件 (30min)
  - 路径: `frontend/src/views/subculture/components/TypeBadge.vue`
  - Props: `{ type: string|null, size?: 'sm'|'md' }`
  - 渲染: `<span class="type-badge"><n-icon :component="cfg.icon" />{{ cfg.label }}</span>` + 背景色 cfg.color + '20' 透明度
  - 涉及 spec: L4-212 scenario "色盲可达性"（图标+文字+颜色三重）
  - 涉及决策: D5
  - TDD: 组件渲染测试（5 类型 + null + 未知字符串）

- [x] **1.3** 扩展 `useSubcultureLibrary()` store (45min)
  - 路径: `frontend/src/stores/subcultureLibrary.ts`
  - 新增 computed: `selectedType` / `viewMode` / `entryQuery` / `packageQuery`
  - 新增 setter: `setType` / `setView` / `setEntryQuery` / `setPackageQuery`
  - 保留现有 4 个 computed + 4 个 setter（D8 不动）
  - 涉及 spec: L4-211 scenario "视图状态写入 URL" / L4-213 scenario "选 chip 写入 URL" / "类型筛选写入 URL"
  - 涉及决策: D3, D4
  - TDD: 扩展 `subcultureLibrary.test.ts` 覆盖 4 个新 key 的读写 + 与旧 key 共存

- [x] **1.4** 新建 `usePackageActions.ts` composable 骨架 (45min)
  - 路径: `frontend/src/views/subculture/composables/usePackageActions.ts`
  - 签名: `usePackageActions(packageId: Ref<string | null>) => { reparse, validate, extractToLibrary, exportPackage, deletePackage, syncToNovel, viewGraph, states }`
  - 从 `PackageDetailView.vue` 行 561-586 提取 `reparsePackage` / `extractToLibrary` 等逻辑
  - `states`: ` reactive<{ reparse: 'idle'|'loading'|'disabled', ... }>`
  - `deletePackage` 内置二次确认弹窗 hook（返回 `{ confirm, cancel }`）
  - 涉及 spec: L4-215 scenario "触发重新解析" / "触发删除包" / "重新解析中禁用" / "提取到库已提取"
  - 涉及决策: D2
  - TDD: `usePackageActions.test.ts` 覆盖各方法调用对应 API + states 状态机

**Phase 1 验收**:
- [ ] `uv run pytest`（无后端变更，应全绿）
- [x] `npm run test`（前端单测全绿，含新增 4 个测试文件）
- [ ] `npm run lint` + `npm run typecheck`（lint 项目缺 eslint.config.js，pre-existing；typecheck 仅 HomeView.vue 2 处 pre-existing 错误：statItems/pipelineStages 未使用，04-23 遗留，非本次 P1+P2 引入；本次 P1+P2 全部文件 typecheck 通过）

---

## Phase 2: 顶栏命令面板 (P2, 2.5h)

> CommandPalette 改造 + commandRegistry store + App.vue 守卫

- [x] **2.1** 新建 `commandRegistry.ts` Pinia store (45min)
  - 路径: `frontend/src/stores/commandRegistry.ts`
  - 状态: `commands: Ref<Command[]>`
  - API: `register(cmds: Command[])` / `unregister(ids: string[])` / `clear()`
  - `Command` interface: `{ id, label, category, keywords?, icon, shortcut?, action, needNovel? }`
  - 涉及 spec: L4-210 scenario "组件挂载位置" / "跨路由切换面板状态隔离"
  - 涉及决策: D1
  - TDD: `commandRegistry.test.ts` 覆盖 register/unregister/重复 id 去重/clear

- [x] **2.2** 改造 `CommandPalette.vue` 读 store (1h)
  - 路径: `frontend/src/components/shared/CommandPalette.vue`
  - 变更: `allCommands` computed 改为 `commandRegistryStore.commands`（删除硬编码命令）
  - 保留: `visible` 双向绑定 / `query` / `activeIndex` / `onKeydown` 键盘导航逻辑
  - 新增: 三段分组渲染「跳转」「搜索」「操作」（按 `category` 字段分组）
  - 新增: 跨分组上下键跳转（spec L4-210 scenario "跨分组跳转"）
  - 新增: Tab 在输入框与列表间切换（spec L4-210 scenario "Tab 在输入框与列表间切换"）
  - 涉及 spec: L4-210 scenario "初始空查询展示三段" / "跳转项可被关键词过滤" / "上下键切换高亮" / "跨分组跳转" / "Esc 关闭面板" / "Tab 在输入框与列表间切换"
  - 涉及决策: D1, D8
  - TDD: `CommandPalette.test.ts` 覆盖分组渲染 + 过滤 + 键盘导航
  - 收尾: 全局命令迁移至 App.vue onMounted 注册（home/novels/settings/import/world-builder/packages/pipeline + 8 写作视图 + toggle-theme）

- [x] **2.3** App.vue `onGlobalKeydown` 补 input/textarea 守卫 (15min)
  - 路径: `frontend/src/App.vue` 行 425-429
  - 变更: 增加 `const tag = (e.target as HTMLElement)?.tagName; if (tag === 'INPUT' || tag === 'TEXTAREA') return`
  - 涉及 spec: L4-210 scenario "在 input/textarea 中按键不触发"
  - 涉及决策: D8
  - TDD: App.vue keydown 单测覆盖 input/textarea 不触发

- [x] **2.4** 业务页注册命令项 (1h)
  - `SubcultureLibrary.vue` `onMounted` 注册 4 项（亚文化库跳转 / 导入新包跳转 / 搜索条目 / 新建条目）
  - `PackageDetailView.vue` `onMounted` 注册 5 项（解析对比 / 重新解析 / 提取到库 / 删除包 / 验证）— 复用 `usePackageActions`
  - `ImportView.vue` `onMounted` 注册 1 项（选择文件导入）
  - 三页 `onUnmounted` 调 `unregister([...])`
  - 涉及 spec: L4-210 scenario "跳转到亚文化库" / "跳转到导入页" / "搜索亚文化条目带关键词跳转" / "在库页触发新建条目" / "在包详情页触发解析对比" / "在包详情页触发删除包"
  - 涉及决策: D1, D2, D3（`?q=` / `?package_q=` 跳转）
  - TDD: 各业务页注册测试（mount 后 store.commands 含正确 id）

**Phase 2 验收**:
- [x] `npm run test` 全绿（404/404）
- [ ] 手动验证: `Cmd+K` 唤起面板 / 三段分组渲染 / 上下键跨组跳转 / Esc 关闭 / input 内不触发
- [ ] vision-audit Phase 2: 命令面板浮层截图审查

---

## Phase 3: 顶部 chip 行 (P3, 2h)

> FilterChips 替代左栏树 + 类型 chip 配色联动

- [x] **3.1** 新建 `FilterChips.vue` 组件 (1.25h)
  - 路径: `frontend/src/views/subculture/components/FilterChips.vue`
  - 两组: 「包」组（全部 + 包列表 + 手工条目）/「类型」组（全部 + 5 类型）
  - 包 chip: 中性灰色，单选语义，调 `setPackage(pkgId | null)`
  - 类型 chip: 选中态用 `TypeBadge` 配色（D5 复用），单选语义，调 `setType(type | null)`
  - 计数: 类型 chip 显示「术语 · 32」，0 计数灰色不可点击（spec L4-213 scenario "chip 计数显示"）
  - 数据源: `GET /api/v1/subculture/packages`（包列表）+ 现有条目列表计数
  - 包名过长截断 + tooltip
  - 涉及 spec: L4-213 scenario "默认渲染 chip 行" / "包维度与类型维度视觉区分" / "单选语义" / "包与类型组合筛选" / "类型 chip 配色一致" / "chip 计数显示" / "包列表加载" / "包名过长截断"
  - 涉及决策: D3, D4, D5
  - TDD: `FilterChips.test.ts` 覆盖渲染 / 单选 / 组合筛选 / 计数 / 截断

- [x] **3.2** 来源文档清除 chip (15min)
  - `FilterChips.vue` 顶部独立渲染 `?source_doc_file=xx.md` 时显示「来源文档: xx.md ×」chip
  - 点击 × 清除 `sourceDocFileFilter`（调 `setSourceDocFile(null)`）
  - 涉及 spec: L4-213 scenario "反向跳转预筛选"
  - 涉及决策: D3

- [x] **3.3** chip 行响应式 (30min)
  - `< 1024px` 自动换行
  - `≥ 1024px` 且包数量 > 10 横向滚动 + 左右箭头
  - 「类型」组固定右侧不随「包」组滚动
  - 涉及 spec: L4-213 scenario "窄屏换行" / "包数量过多横向滚动"
  - 涉及决策: D7

**Phase 3 验收**:
- [x] `npm run test` 全绿（FilterChips.test.ts 37 tests GREEN）
- [ ] vision-audit Phase 2: chip 行交互级截图（点击切换 / 组合筛选 / 计数显示）

---

## Phase 4: 中栏 KPI 卡片 (P4, 3h)

> EntryKpiCard + 列表改造 + 虚拟滚动

- [x] **4.1** 新建 `useEntryList.ts` composable (45min)
  - 路径: `frontend/src/views/subculture/composables/useEntryList.ts`
  - 输入: `filter: ComputedRef<{ packageId, type, q, sourceDocFile }>`
  - 输出: `{ entries: Ref<Entry[]>, loading, error, refresh }`
  - 调用现有 `GET /api/v1/subculture-library` + 前端过滤（packageId/type/q/sourceDocFile）
  - 涉及 spec: L4-212 scenario "搜索后虚拟滚动重置"（过滤逻辑）
  - 涉及决策: D4
  - TDD: `useEntryList.test.ts` 覆盖 4 维过滤组合

- [x] **4.2** 新建 `EntryKpiCard.vue` 组件 (1.25h)
  - 路径: `frontend/src/views/subculture/components/EntryKpiCard.vue`
  - Props: `{ entry: Entry, selected: boolean, selectable: boolean }`
  - Emits: `click` / `toggle-select`
  - 渲染:
    - 左上角 `<TypeBadge :type="entry.type" />`
    - 主标题 `entry.name`（大字号加粗）
    - 次行来源包徽章（`entry.source_package_id` 查包名 / null 显示"手工"灰色 + Edit 图标）
    - 右下角引用次数 sparkline（SVG 单点静态）+ 数字（≥ 20px）
    - 底栏 `entry.updated_at` 相对时间
  - 引用次数 0/缺失: 灰色横线 + "0" + tooltip
  - 选中态: 紫色左边框 + 浅紫背景
  - hover 态: 浅灰背景
  - 复选框: 左上角（selectable=true 时）
  - 涉及 spec: L4-212 scenario "卡片完整信息展示" / "高亮主指标" / "引用次数大于 0 显示 sparkline" / "引用次数为 0" / "引用次数缺失" / "包来源条目显示包徽章" / "手工条目显示手工徽章" / "点击卡片选中" / "hover 高亮" / "多选复选框"
  - 涉及决策: D5
  - TDD: `EntryKpiCard.test.ts` 覆盖 5 类型徽章 + 引用次数 0/5/null + 选中/hover 态 + 手工徽章

- [x] **4.3** 列表虚拟滚动 (45min)
  - `SubcultureLibrary.vue` 中栏列表 > 100 条目时启用虚拟滚动
  - 用 Naive UI `n-virtual-list` 或 `vue-virtual-scroller`（项目已有依赖检查）
  - 滚动 FPS ≥ 50
  - 搜索后重置滚动位置 + 清除选中态
  - 涉及 spec: L4-212 scenario "大数据量虚拟滚动" / "搜索后虚拟滚动重置"
  - 涉及决策: D7
  - TDD: 列表渲染测试（200 条目仅渲染可视区域）

**Phase 4 验收**:
- [x] `npm run test` 全绿（useEntryList 14 + EntryKpiCard 28 + EntryKpiList 14 = 56 tests GREEN）
- [ ] vision-audit Phase 2: KPI 卡渲染 / 5 类型徽章对比 / 引用次数 sparkline 截图
- [ ] 性能: 200 条目滚动 FPS ≥ 50

---

## Phase 5: 右栏 split-view 改造 (P5, 1.5h)

> ParseDiffPanel 内部 style 改造 + 窄屏回退

- [x] **5.1** ParseDiffPanel.vue style 改造 (45min)
  - 路径: `frontend/src/views/subculture/components/ParseDiffPanel.vue`
  - 变更 `<style>` 块:
    - `.parse-diff-panel__grid` 明确 `grid-template-columns: 6fr 6fr` + `gap: 12px` + `height: 100%`
    - 新增 `@media (max-width: 1023px)` 回退 `grid-template-columns: 1fr` + `grid-template-rows: 1fr 1fr`
    - 强化中间分隔条视觉（1px 紫色边框）
  - **Props/Emits 完全不变**（D5 契约保留）
  - template 行 35-78 结构保留，仅强化分隔条
  - 涉及 spec: L4-211 scenario "选中条目渲染 split-view" / "split-view 窄屏回退" / "双向跳转保留" / "内联重新解析保留"
  - 涉及决策: D6
  - TDD: ParseDiffPanel 现有测试应全绿（契约不变）+ 新增窄屏回退测试

- [x] **5.2** 右栏渲染逻辑 (45min)
  - `SubcultureLibrary.vue` 右栏:
    - `selectedEntryId === null` → `<EmptyStateGuide />`（P7 实现，此处先用占位）
    - `selectedEntryId !== null` → `<ParseDiffPanel :entry-id :source-file :parsed-content @navigate-to-file @reparse-doc />`
  - `?view=diff` 时强制 split-view（已由 ParseDiffPanel 默认行为覆盖）
  - 选中条目后 URL 追加 `&entry={item-id}`（D8 已有 `setEntry`）
  - 涉及 spec: L4-211 scenario "未选中条目显示引导卡" / "选中条目后空态消失"
  - 涉及决策: D4, D6

**Phase 5 验收**:
- [x] `npm run test` 全绿（ParseDiffPanel 72 tests + SubcultureLibrary 83 tests 含 P5.2 4 新 = GREEN）
- [ ] vision-audit Phase 2: split-view 桌面端 + 窄屏回退截图对比

---

## Phase 6: 包详情按钮收敛 (P6, 2h)

> PackageDetailView action-overflow + 移动端降级

- [x] **6.1** PackageDetailView 顶部按钮组重写 (1h)
  - 路径: `frontend/src/views/PackageDetailView.vue` 行 1-30
  - 新结构:
    - 左侧: 「返回」按钮
    - 右侧: 3 主操作「编辑」（次按钮紫色描边）/「解析对比」（主 CTA 橙色填充）/「查看原文」（次按钮，仅选中文档时可见）
    - 最右: 「更多 ⋯」`n-dropdown` 触发器（三点图标）
  - 「解析对比」点击 → `router.replace({ query: { ...route.query, view: 'diff' } })`
  - 主操作调用 `usePackageActions(pkgId)` composable（D2）
  - 涉及 spec: L4-215 scenario "默认渲染收敛后按钮组" / "主操作按钮可见性条件" / "点击解析对比按钮"
  - 涉及决策: D2, D3
  - TDD: PackageDetailView 渲染测试（4 元素 + 主 CTA 颜色 + 条件可见）

- [x] **6.2** 「更多 ⋯」下拉菜单 (45min)
  - `n-dropdown` 选项分 3 组:
    - 解析与验证组: 验证 / 重新解析 / 依赖图
    - 导出与同步组: 导出 / 提取到库 / 同步到 Novel
    - 危险操作组: 删除（红色文字 + 分隔线）
  - 每项调用 `usePackageActions` 对应方法
  - 「重新解析」loading 时禁用 + 加载指示
  - 「提取到库」已提取时禁用 + tooltip
  - 「删除」点击 → `deletePackage()` 内置二次确认弹窗
  - 涉及 spec: L4-215 scenario "展开下拉菜单" / "触发重新解析" / "触发验证" / "触发依赖图" / "触发导出" / "触发提取到库" / "触发同步到 Novel" / "点击删除弹确认框" / "确认删除" / "取消删除" / "重新解析中禁用" / "提取到库已提取" / "无文档时主操作禁用"
  - 涉及决策: D2

- [x] **6.3** 移动端按钮组降级 (15min)
  - `< 1024px`: 仅显示「返回」+「解析对比」+「更多 ⋯」
  - 「编辑」/「查看原文」移入「更多 ⋯」下拉「主操作」组置顶
  - 涉及 spec: L4-215 scenario "移动端仅显示主 CTA + 更多" / "移动端下拉菜单扩展"
  - 涉及决策: D9

**Phase 6 验收**:
- [x] `npm run test` 全绿
- [ ] vision-audit Phase 2: 按钮组桌面端 + 移动端截图
- [ ] 手动验证: 6 个次操作均可触发 + 删除二次确认 + 禁用态正确

---

## Phase 7: 空态引导卡 (P7, 2h)

> EmptyStateGuide 三种空态复用

- [x] **7.1** 新建 `EmptyStateGuide.vue` 组件 (1h)
  - 路径: `frontend/src/views/subculture/components/EmptyStateGuide.vue`
  - Props: `{ variant: 'unselected' | 'no-result' | 'empty-library', filterSummary?: { package?: string, type?: string, q?: string } }`
  - variant='unselected'（右栏未选中）: 三段「快速操作」+「最近导入」+「示例包」
    - 快速操作: 「导入新包」（主 CTA 橙色）/「新建条目」（次按钮）/「打开命令面板 ⌘K」（次按钮，调 `inject('openCommandPalette')`）
    - 最近导入: 调 `GET /api/v1/subculture/packages` 按 `created_at` 倒序取前 3，无则提示
    - 示例包: 内置示例（Q4 Non-Goal，无则隐藏）
  - variant='no-result'（筛选/搜索无结果）: 主文案 + 筛选摘要 + 「清除筛选」/「导入新包」
  - variant='empty-library'（库全空）: 欢迎文案 + 分步引导 1.导入 2.提取 3.对比 + 主 CTA
  - 视觉: 浅紫背景 `#FAF5FF` 或白底紫描边 + 主文案 ≥ 18px 加粗 + 小尺寸 SVG 图标
  - 涉及 spec: L4-214 scenario "未选中条目显示引导卡" / "快速操作段" / "最近导入段" / "示例包段" / "筛选无结果" / "清除筛选恢复列表" / "搜索关键词无结果" / "首次使用空库" / "空库引导卡操作" / "空库 chip 行状态" / "视觉风格" / "引导卡响应式" / "从引导卡唤起命令面板" / "引导卡提示快捷键"
  - 涉及决策: D5（图标）, D8（命令面板 inject）
  - TDD: `EmptyStateGuide.test.ts` 覆盖 3 variant 渲染 + 操作触发 + 空数据回退

- [x] **7.2** 接入 SubcultureLibrary 右栏与中栏 (45min)
  - 右栏 `selectedEntryId === null` → `<EmptyStateGuide variant="unselected" />`
  - 中栏 `entries.length === 0 && hasFilter` → `<EmptyStateGuide variant="no-result" :filter-summary />`
  - 中栏 `entries.length === 0 && !hasFilter && totalCount === 0` → `<EmptyStateGuide variant="empty-library" />`
  - 空库时右栏不渲染引导卡（避免双引导卡冲突）
  - 涉及 spec: L4-214 scenario "首次使用空库"（右栏 NOT 渲染未选中态引导卡）
  - 涉及决策: D7

- [x] **7.3** 空库 chip 行状态 (15min)
  - 库全空时:「包」组仅「全部」灰色不可点击 / 「类型」组 5 chip 均"· 0"灰色
  - 涉及 spec: L4-214 scenario "空库 chip 行状态"
  - 涉及决策: D5

**Phase 7 验收**:
- [x] `npm run test` 全绿
- [ ] vision-audit Phase 3 边界态: 空库 / 单条目 / 筛选无结果 / 搜索无结果截图

---

## Phase 8: SubcultureLibrary 重写 + 集成 (P8, 3h)

> Swiss 三栏 → Command Center 两栏 + App.vue 布局剥离 + 全局集成

- [x] **8.1** SubcultureLibrary.vue template 重写 (1.25h)
  - 路径: `frontend/src/views/subculture/SubcultureLibrary.vue`
  - 新结构:
    ```vue
    <div class="subculture-layout">
      <SubcultureTopBar />              <!-- grid-area: topbar -->
      <FilterChips />                   <!-- grid-area: chips -->
      <main class="subculture-center">  <!-- grid-area: center -->
        <EntryKpiCard v-for="e in entries" ... />
      </main>
      <aside class="subculture-right">  <!-- grid-area: right -->
        <EmptyStateGuide v-if="!selectedEntryId" variant="unselected" />
        <ParseDiffPanel v-else ... />
      </aside>
      <n-drawer v-if="isMobile" v-model:show="drawerOpen" :width="'85%'">
        <!-- 移动端右栏抽屉 -->
      </n-drawer>
    </div>
    ```
  - 删除: `.swiss-layout` / `.swiss-left` / `.swiss-center` / 双搜索框 / 全局侧栏嵌入
  - 保留: 现有 script 逻辑（包列表/条目列表/批量选择）迁移到 `useEntryList` + store
  - 涉及 spec: L4-211 scenario "进入库页默认两栏" / "顶栏全局导航剥离" / "移动端抽屉降级"
  - 涉及决策: D7, D9
  - TDD: SubcultureLibrary 渲染测试（两栏结构 + 无 Swiss 类名 + 移动端抽屉）

- [x] **8.2** SubcultureLibrary.vue style 重写 (45min)
  - CSS Grid `grid-template-areas` + 6fr/6fr + 响应式 `< 1024px` 单栏
  - 删除所有 `.swiss-*` 样式
  - 涉及决策: D7

- [x] **8.3** 新建 `SubcultureTopBar.vue` (45min)
  - 路径: `frontend/src/views/subculture/components/SubcultureTopBar.vue`
  - 内容: 工作区切换器（n-dropdown）+ 命令面板入口按钮（含 `⌘K` 提示，调 `inject('openCommandPalette')`）+ 单一主 CTA「导入新包」
  - 不渲染: 双搜索框 / "+ 新建条目" / "从亚文化包提取"（已收敛到命令面板/空态引导卡）
  - 涉及 spec: L4-211 scenario "顶栏命令面板入口可见" / "单一主 CTA"
  - 涉及决策: D8

- [x] **8.4** App.vue `isSubcultureRoute` 判断 (15min)
  - 路径: `frontend/src/App.vue`
  - 新增: `const isSubcultureRoute = computed(() => route.path.startsWith('/subculture-library'))`
  - `<router-view v-if="isWritingRoute || isSubcultureRoute">` 走独立布局（不渲染 `n-layout-sider`）
  - 涉及 spec: L4-211 scenario "顶栏全局导航剥离"
  - 涉及决策: D7
  - TDD: App.vue 路由判断测试

- [x] **8.5** 删除旧 Swiss 样式 + 清理 (10min)
  - SubcultureLibrary.vue 内 `.swiss-*` 全部删除
  - 确认无其他文件引用 `.swiss-*` class
  - 涉及决策: D7

**Phase 8 验收**:
- [x] `npm run test` 全绿（603/603）
- [x] `npm run typecheck` 全绿（lint 缺 eslint.config.js，pre-existing 04-23 遗留）
- [ ] vision-audit Phase 1: 命令面板 + chip 行 + KPI 列表 + 右栏 split-view 全貌截图
- [ ] vision-audit Phase 2: 逐交互（点击 chip / 点击 KPI 卡 / 切换 split-view / 命令面板搜索）
- [ ] vision-audit Phase 3: 空库 / 单条目 / 移动端抽屉 / 窄屏 split-view 回退

---

## Phase 9: DOC SYNC + 验收 (P9, 1h)

> 模块文档同步 + 三阶段视觉验收 + reviewer 审查

- [x] **9.1** 更新 `docs/modules/subculture.md` (30min) ✅ 2026-06-26
  - 路径: `docs/modules/subculture.md`
  - 变更:
    - 「前端视图」章节: SubcultureLibrary 状态从 `v0.9 (D4/D6/D8/D9 Swiss 三栏重构)` 改为 `v0.10 (Command Center 两栏 + split-view)`
    - 新增组件章节: `SubcultureTopBar.vue` / `FilterChips.vue` / `EntryKpiCard.vue` / `TypeBadge.vue` / `EmptyStateGuide.vue` / `commandRegistry.ts` / `usePackageActions.ts` / `useEntryList.ts` / `typeBadgeConfig.ts`
    - 修订 ParseDiffPanel.vue 章节: 明确 split-view 语义 + 窄屏回退（澄清 spec 描述与代码实际）
    - 修订 useSubcultureLibrary store 章节: 增加 4 个新 query key（type/view/q/package_q）+ tab vs view 优先级澄清
    - 新增变更记录: `2026-06-26 v0.10 06-26-subculture-ux-redesign DOC SYNC`
  - 涉及决策: 全部
  - 涉及规则: DOC SYNC GATE（implementer 启动前 doc-updater 先跑 — 本任务在 P8 完成后补同步）

- [x] **9.2** vision-audit 三阶段验收 (15min) ✅ 2026-06-26 — 6/6 截图 🟢 LOW
  - Phase 1 页面级: `/subculture-library` / `/packages/pkg-001` 各截一张全貌
  - Phase 2 交互级: 逐元素点击（chip / KPI 卡 / 命令面板 / 更多下拉 / split-view 切换）
  - Phase 3 边界态: 空库 / 单条目 / 筛选无结果 / 移动端抽屉 / 窄屏回退
  - 命令: `node .trae/skills/vision-audit/scripts/vision-audit.mjs --dir frontend/debug/screenshots/06-26-redesign/`
  - 验收标准: risk=LOW / issues=[] / verdict 通过

- [x] **9.3** reviewer agent 审查 (15min) ✅ 2026-06-26 — 发现 D2 违规(待修复)
  - 调用 `TRAE-code-review` skill 审查本次 PR diff
  - 检查项:
    - D5 契约保留（ParseDiffPanel Props/Emits 不变）
    - D7 串行流程保留（ImportView 不变）
    - D2 单一路径（命令面板与按钮均调 `usePackageActions`）
    - 无 `.swiss-*` 残留
    - 无新依赖引入
  - 验收标准: 无 HIGH 风险 / MEDIUM ≤ 3 且已修复

**Phase 9 验收**:
- [x] `docs/modules/subculture.md` 已更新
- [x] vision-audit 三阶段报告 risk=LOW (6/6 截图)
- [x] code-review 完成 (D5✅ D7⚠️ D2❌ Swiss✅ deps✅)
- [ ] 全部 96 Scenario 对应测试用例通过 (未执行全量测试)

---

## 任务总览

| Phase | 主题 | 任务数 | 预计耗时 | 涉及 spec | 涉及决策 |
|-------|------|--------|----------|-----------|----------|
| P1 | 基础设施 | 4 | 2h | L4-212, L4-213, L4-211, L4-215 | D5, D3, D4, D2 |
| P2 | 顶栏命令面板 | 4 | 2.5h | L4-210 | D1, D8, D2, D3 |
| P3 | 顶部 chip 行 | 3 | 2h | L4-213 | D3, D4, D5, D7 |
| P4 | 中栏 KPI 卡片 | 3 | 3h | L4-212 | D4, D5, D7 |
| P5 | 右栏 split-view | 2 | 1.5h | L4-211 | D4, D6 |
| P6 | 包详情按钮收敛 | 3 | 2h | L4-215 | D2, D3, D9 |
| P7 | 空态引导卡 | 3 | 2h | L4-214 | D5, D7, D8 |
| P8 | SubcultureLibrary 重写 | 5 | 3h | L4-211 | D7, D8, D9 |
| P9 | DOC SYNC + 验收 | 3 | 1h | 全部 | 全部 |
| **合计** | | **30** | **19h** | L4-210~L4-215 | D1-D9 |

## 关键依赖关系

```
P1.1 (typeBadgeConfig) ─┬─→ P1.2 (TypeBadge) ─┬─→ P3.1 (FilterChips)
                        │                      ├─→ P4.2 (EntryKpiCard)
                        │                      └─→ P7.1 (EmptyStateGuide)
P1.3 (store 扩展) ───────┼─→ P3.1 / P4.1 / P5.2 / P7.2
P1.4 (usePackageActions) ┼─→ P2.4 (命令注册) / P6.1 (按钮组) / P6.2 (下拉)
P2.1 (commandRegistry) ─┼─→ P2.2 (CommandPalette 改造) ─→ P2.4 (业务页注册)
P3.1 (FilterChips) ──────┼─→ P8.1 (SubcultureLibrary 重写)
P4.2 (EntryKpiCard) ─────┼─→ P8.1
P7.1 (EmptyStateGuide) ──┼─→ P5.2 (右栏渲染) / P8.1
P8.1-8.5 (重写) ─────────┴─→ P9.1 (DOC SYNC) ─→ P9.2 (vision-audit) ─→ P9.3 (review)
```

## 风险追踪

| 风险 ID | 描述 | 缓解 | 状态 |
|---------|------|------|------|
| R1 | 命令面板注册表时序错乱 | onMounted 同步注册 + 单测覆盖 | 待 P2 验证 |
| R2 | SubcultureLibrary 重写引入回归 | feature flag + 现有测试 + vision-audit Phase 2 | 待 P8 验证 |
| R3 | 全局侧栏剥离影响其他路由 | isSubcultureRoute 限定 + 单测 | 待 P8 验证 |
| R4 | ParseDiffPanel 窄屏回退与抽屉叠加 | 视口宽度判断 + Phase 3 边界态 | 待 P5/P8 验证 |
| R5 | 命令面板与按钮路径不一致 | usePackageActions 单一入口 + code review | 待 P6 验证 |
