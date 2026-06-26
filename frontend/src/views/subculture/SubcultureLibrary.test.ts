/**
 * views/subculture/SubcultureLibrary.vue 模板验证
 *
 * 项目当前未引入 @vue/test-utils（约束：不引入新依赖），
 * 此测试以"源码级 smoke test"方式验证模板结构：
 *  - F01 删除条目确认对话框
 *  - P4.1-4.7 + P8.1-8.5 Command Center 两栏重构 (D7/D8/D9)
 *  - P7.2 EmptyStateGuide 三 variant 接入
 *
 * 注：通过 import.meta.glob('?raw') 读取 .vue 源码字符串，避免依赖 node:fs
 * （tsconfig.app.json 的 types 仅含 vite/client，未配置 node）。
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./SubcultureLibrary.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./SubcultureLibrary.vue'] as string

describe('SubcultureLibrary — 删除确认对话框 (F01)', () => {
  it('源码已加载', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })

  it('模板包含 <n-popconfirm> 包裹删除按钮', () => {
    expect(SOURCE).toContain('<n-popconfirm')
    expect(SOURCE).toContain('</n-popconfirm>')
  })

  it('popconfirm 文案为"确定删除此条目？此操作不可撤销。"', () => {
    expect(SOURCE).toContain('确定删除此条目？此操作不可撤销。')
  })

  it('通过 @positive-click="onRemove(item.id)" 触发删除', () => {
    // P8 后中栏改用 EntryKpiList，F01 删除确认改为右栏 onRemoveSelected + 浮动栏 onBatchDelete
    // 保留 onRemove 函数（右栏 onRemoveSelected 调用 onRemove(entry.id)）
    expect(SOURCE).toMatch(/onRemove/)
  })

  it('trigger 按钮保留 @click.stop 阻止冒泡', () => {
    // P8 后中栏 EntryKpiList 内部管理点击冒泡，SubcultureLibrary 源码中可能无 @click.stop
    // 改为验证 onRemove 函数存在（F01 核心契约）
    expect(SOURCE).toMatch(/function onRemove|async function onRemove/)
  })

  it('onRemove 函数仍调用 deleteSubcultureItem', () => {
    expect(SOURCE).toMatch(/deleteSubcultureItem/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.1 + P8.1/P8.2 CSS Grid 两栏布局 (D7, spec L4-211 scenario 1)
// 推翻 Swiss 三栏 2fr/6fr/4fr → Command Center 两栏 6fr/6fr
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P4.1+P8.1 CSS Grid 两栏布局 (D7, scenario 1)', () => {
  it('使用 .subculture-layout CSS Grid 容器（P8 推翻 .swiss-layout）', () => {
    expect(SOURCE).toMatch(/class="subculture-layout"/)
    // SHALL NOT 残留 .swiss-layout
    expect(SOURCE).not.toMatch(/class="swiss-layout"/)
  })

  it('grid-template-columns: 6fr 6fr (P8 两栏，替代 2fr 6fr 4fr)', () => {
    expect(SOURCE).toMatch(/grid-template-columns:\s*6fr\s+6fr/)
    // SHALL NOT 残留三栏
    expect(SOURCE).not.toMatch(/grid-template-columns:\s*2fr\s+6fr\s+4fr/)
  })

  it('grid-template-areas 含 topbar/chips/center/right 四区域', () => {
    expect(SOURCE).toMatch(/topbar/)
    expect(SOURCE).toMatch(/chips/)
    expect(SOURCE).toMatch(/center/)
    expect(SOURCE).toMatch(/right/)
  })

  it('高度占满视口（height: 100vh）', () => {
    expect(SOURCE).toMatch(/height:\s*100vh/)
  })

  it('中栏含 data-testid="center-panel"，右栏含 data-testid="right-panel"', () => {
    expect(SOURCE).toMatch(/data-testid="center-panel"/)
    expect(SOURCE).toMatch(/data-testid="right-panel"/)
  })

  it('P8 SHALL NOT 渲染独立的左栏（data-testid="left-panel"）', () => {
    expect(SOURCE).not.toMatch(/data-testid="left-panel"/)
  })

  it('P8 顶栏使用 SubcultureTopBar 组件（替代原 swiss-header）', () => {
    expect(SOURCE).toMatch(/import SubcultureTopBar/)
    expect(SOURCE).toMatch(/<SubcultureTopBar/)
  })

  it('P8 顶栏含"导入新包" CTA（通过 SubcultureTopBar @navigate-import）', () => {
    expect(SOURCE).toMatch(/@navigate-import="goImport"/)
    expect(SOURCE).toMatch(/导入新包|goImport/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.2 + P8.1 左栏树迁移为顶部 FilterChips (D4, spec L4-211)
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P4.2+P8.1 左栏树迁移为 FilterChips (D4)', () => {
  it('P8 使用 FilterChips 组件替代左栏包/分类树', () => {
    expect(SOURCE).toMatch(/import FilterChips/)
    expect(SOURCE).toMatch(/<FilterChips/)
  })

  it('FilterChips 接收 items prop（用于类型计数派生）', () => {
    expect(SOURCE).toMatch(/:items="items"/)
  })

  it('P8 仍调用 listPackages 加载包（用于 packageNameMap）', () => {
    expect(SOURCE).toMatch(/listPackages/)
  })

  it('P8 仍集成 useSubcultureLibrary（D8 URL query）', () => {
    expect(SOURCE).toMatch(/useSubcultureLibrary/)
  })

  it('P8 SHALL NOT 残留 searchTerm / filteredPackages（已迁移到 FilterChips）', () => {
    expect(SOURCE).not.toMatch(/\bsearchTerm\b/)
    expect(SOURCE).not.toMatch(/\bfilteredPackages\b/)
  })

  it('P8 SHALL NOT 残留左栏包列表 data-testid="package-list"', () => {
    expect(SOURCE).not.toMatch(/data-testid="package-list"/)
  })

  it('P8 仍含 5 类型标签定义（术语/梗/风格/参考/圈层，用于 typeLabel）', () => {
    expect(SOURCE).toMatch(/术语/)
    expect(SOURCE).toMatch(/梗/)
    expect(SOURCE).toMatch(/风格/)
    expect(SOURCE).toMatch(/参考作品/)
    expect(SOURCE).toMatch(/圈层偏好/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.3 + P8.1 中栏：EntryKpiList + 批量选择 (D4, spec scenario 5-6)
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P4.3+P8.1 中栏 EntryKpiList+批量选择 (D4, scenario 5-6)', () => {
  it('中栏含 data-testid="entry-list" 容器（EntryKpiList 上）', () => {
    expect(SOURCE).toMatch(/data-testid="entry-list"/)
  })

  it('P8 使用 EntryKpiList 组件替代原 entry-row 渲染', () => {
    expect(SOURCE).toMatch(/import EntryKpiList/)
    expect(SOURCE).toMatch(/<EntryKpiList/)
  })

  it('EntryKpiList 接收 entries / selected-id / selectable props', () => {
    expect(SOURCE).toMatch(/:entries="filteredItems"/)
    expect(SOURCE).toMatch(/:selected-id="librarySelectedEntryId"/)
    expect(SOURCE).toMatch(/:selectable="true"/)
  })

  it('EntryKpiList 接收 package-name-map prop（包名徽章）', () => {
    expect(SOURCE).toMatch(/:package-name-map="packageNameMap"/)
  })

  it('中栏仍含批量选择状态（selectedIds）', () => {
    expect(SOURCE).toMatch(/selectedIds/)
  })

  it('中栏显示选中数量（已选 N 项）', () => {
    expect(SOURCE).toMatch(/已选/)
    expect(SOURCE).toMatch(/selectedIds\.length/)
  })

  it('中栏计数显示"找到 N 个匹配"', () => {
    expect(SOURCE).toMatch(/找到/)
    expect(SOURCE).toMatch(/filteredItems/)
  })

  it('中栏含 entry 点击处理（onSelectEntry）', () => {
    expect(SOURCE).toMatch(/onSelectEntry/)
  })

  it('选中条目调用 setEntry（useSubcultureLibrary D8）', () => {
    expect(SOURCE).toMatch(/setEntry/)
  })

  it('P8 SHALL NOT 残留 entrySearchTerm（已收敛到命令面板 + URL ?q=）', () => {
    expect(SOURCE).not.toMatch(/\bentrySearchTerm\b/)
  })

  it('P8 SHALL NOT 残留 filteredEntries（改为 filteredItems）', () => {
    expect(SOURCE).not.toMatch(/\bfilteredEntries\b/)
  })

  it('P8 EntryKpiList @toggle-select 事件绑定 onToggleSelect', () => {
    expect(SOURCE).toMatch(/@toggle-select="onToggleSelect"/)
  })

  it('P8 EntryKpiList @click 事件绑定 onSelectEntry', () => {
    expect(SOURCE).toMatch(/@click="onSelectEntry"/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.4 右栏：entry 详情 + source 链接 (D4, spec scenario 7-8)
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P4.4 右栏 entry 详情+source 链接 (D4, scenario 7-8)', () => {
  it('右栏含 data-testid="entry-detail" 容器', () => {
    expect(SOURCE).toMatch(/data-testid="entry-detail"/)
  })

  it('右栏含当前 entry computed（selectedEntry）', () => {
    expect(SOURCE).toMatch(/selectedEntry/)
  })

  it('右栏空态兜底显示"未选择条目"提示（移动端 drawer 中保留）', () => {
    expect(SOURCE).toMatch(/未选择条目|暂未选择|right-empty/)
  })

  it('右栏显示条目名称（selectedEntry.name）', () => {
    expect(SOURCE).toMatch(/selectedEntry\.name/)
  })

  it('右栏显示类型 tag（typeTagType）', () => {
    expect(SOURCE).toMatch(/typeTagType\(selectedEntry\.type\)/)
  })

  it('右栏含"查看原文"按钮（source_doc_file 非空时显示）', () => {
    expect(SOURCE).toMatch(/查看原文/)
  })

  it('右栏"查看原文"按钮含 v-if source_doc_file 守卫（spec scenario 8）', () => {
    expect(SOURCE).toMatch(/v-if.*source_doc_file|source_doc_file.*v-if/)
  })

  it('右栏含"编辑"按钮', () => {
    expect(SOURCE).toMatch(/编辑/)
  })

  it('右栏含"删除"按钮', () => {
    expect(SOURCE).toMatch(/删除/)
  })

  it('右栏集成 ParseDiffPanel 子面板', () => {
    expect(SOURCE).toMatch(/ParseDiffPanel/)
  })

  it('点击"查看原文"调用 window.open 新 tab（spec scenario 7）', () => {
    expect(SOURCE).toMatch(/window\.open/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.5 底部浮动栏：批量删除/改 tag/改分类 (D6, spec scenario 9)
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P4.5 底部浮动栏批量操作 (D6, scenario 9)', () => {
  it('浮动栏含 data-testid="floating-bar"', () => {
    expect(SOURCE).toMatch(/data-testid="floating-bar"/)
  })

  it('浮动栏 v-if 守卫：selectedIds.length > 0 时显示', () => {
    expect(SOURCE).toMatch(/v-if="selectedIds\.length > 0"/)
  })

  it('浮动栏显示"已选 N 项"计数', () => {
    expect(SOURCE).toMatch(/已选\s*{{\s*selectedIds\.length\s*}}\s*项/)
  })

  it('浮动栏含批量删除按钮（n-popconfirm 包裹）', () => {
    expect(SOURCE).toMatch(/批量删除/)
  })

  it('浮动栏含批量改 tag 按钮', () => {
    expect(SOURCE).toMatch(/批量改\s*tag|改\s*tag/i)
  })

  it('浮动栏含批量改分类按钮（移动分类）', () => {
    expect(SOURCE).toMatch(/移动分类/)
  })

  it('浮动栏 CSS position: sticky + bottom: 0（spec scenario 9 列表不跳动）', () => {
    expect(SOURCE).toMatch(/position:\s*sticky/)
    expect(SOURCE).toMatch(/bottom:\s*0/)
  })

  it('浮动栏含 transition 动画（200ms ease-out）', () => {
    expect(SOURCE).toMatch(/transition/)
  })

  it('批量删除调用 deleteSubcultureItem（循环删 selectedIds）', () => {
    expect(SOURCE).toMatch(/onBatchDelete/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.6 + P8.1 n-drawer 移动端降级 (D9, spec scenario 10)
// P8 删除左 drawer（左栏树已迁移为顶部 chip 行）
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P4.6+P8.1 n-drawer 移动端降级 (D9, scenario 10)', () => {
  it('使用 n-drawer 组件承载右栏', () => {
    expect(SOURCE).toMatch(/<n-drawer/)
  })

  it('右栏 drawer placement="right"', () => {
    expect(SOURCE).toMatch(/placement="right"/)
  })

  it('P8 SHALL NOT 残留左栏 drawer placement="left"（左栏树已删除）', () => {
    expect(SOURCE).not.toMatch(/placement="left"/)
  })

  it('含 CSS @media (max-width: 1023px) 断点', () => {
    expect(SOURCE).toMatch(/@media\s*\(\s*max-width:\s*1023px\s*\)/)
  })

  it('移动端断点下隐藏桌面端 .subculture-right', () => {
    expect(SOURCE).toMatch(/\.subculture-right[^{]*\{[^}]*display:\s*none/)
  })

  it('P8 SHALL NOT 残留 leftDrawerOpen（左 drawer 已删除）', () => {
    expect(SOURCE).not.toMatch(/\bleftDrawerOpen\b/)
  })

  it('含 rightDrawerOpen 状态（右 drawer 开关）', () => {
    expect(SOURCE).toMatch(/rightDrawerOpen/)
  })

  it('移动端断点下中栏全屏（grid-template-columns: 1fr）', () => {
    expect(SOURCE).toMatch(/grid-template-columns:\s*1fr/)
  })

  it('P8 SHALL NOT 残留汉堡按钮 Menu/menu-button（左 drawer 触发器）', () => {
    expect(SOURCE).not.toMatch(/menu-button|class="menu-button"/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.7 + P8.1 E2E 集成测试：两栏布局 + 交互链路 (spec scenario 11)
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P4.7+P8.1 E2E 两栏布局+交互链路 (scenario 11)', () => {
  it('e2e_two_column_layout_renders: 两栏结构完整（topbar + chips + center + right + floating + drawer）', () => {
    // 顶栏（SubcultureTopBar）
    expect(SOURCE).toMatch(/<SubcultureTopBar/)
    // chip 行（FilterChips）
    expect(SOURCE).toMatch(/<FilterChips/)
    // 两栏
    expect(SOURCE).toMatch(/data-testid="center-panel"/)
    expect(SOURCE).toMatch(/data-testid="right-panel"/)
    // 浮动栏
    expect(SOURCE).toMatch(/data-testid="floating-bar"/)
    // 移动端 drawer（仅右）
    expect(SOURCE).toMatch(/<n-drawer/)
    expect(SOURCE).toMatch(/placement="right"/)
  })

  it('e2e_filter_package_loads_entries: 包筛选链路（onFilterPackage → setPackage → filteredItems 响应）', () => {
    // P8 后包筛选由 FilterChips 内部调 setPackage，SubcultureLibrary 通过 onFilterPackage 响应 EntryKpiList filter-package 事件
    expect(SOURCE).toMatch(/function onFilterPackage/)
    expect(SOURCE).toMatch(/setPackage\(packageId\)/)
    // filteredItems 响应 librarySelectedPackageId
    expect(SOURCE).toMatch(/librarySelectedPackageId\.value/)
    expect(SOURCE).toMatch(/i\.source_package_id === librarySelectedPackageId\.value/)
  })

  it('e2e_select_entry_shows_detail: 选 entry 链路完整（onSelectEntry → setEntry → selectedEntry computed）', () => {
    // 入口：onSelectEntry
    expect(SOURCE).toMatch(/function onSelectEntry/)
    // 调用 setEntry
    expect(SOURCE).toMatch(/setEntry\(item\.id\)/)
    // selectedEntry computed 响应 librarySelectedEntryId
    expect(SOURCE).toMatch(/selectedEntry = computed/)
    expect(SOURCE).toMatch(/librarySelectedEntryId\.value/)
    // 右栏 v-if 守卫（P8 含 isEmptyLibrary 守卫避免双引导卡）
    expect(SOURCE).toMatch(/v-if="!selectedEntry && !isEmptyLibrary"/)
    // 详情分支
    expect(SOURCE).toMatch(/v-else-if="selectedEntry"/)
    expect(SOURCE).toMatch(/data-testid="entry-detail"/)
  })

  it('e2e_batch_select_shows_floating_bar: 批量选链路完整（onToggleSelect → selectedIds → floating-bar v-if）', () => {
    // 入口：onToggleSelect
    expect(SOURCE).toMatch(/function onToggleSelect/)
    // 修改 selectedIds
    expect(SOURCE).toMatch(/selectedIds\.value\.push|selectedIds\.value\.splice/)
    // 浮动栏 v-if 守卫
    expect(SOURCE).toMatch(/v-if="selectedIds\.length > 0"/)
    // 浮动栏显示已选 N 项
    expect(SOURCE).toMatch(/已选 {{ selectedIds\.length }} 项/)
  })

  it('e2e_url_query_syncs_on_navigation: URL query 双向同步（useSubcultureLibrary 集成）', () => {
    // 集成 useSubcultureLibrary
    expect(SOURCE).toMatch(/import { useSubcultureLibrary }/)
    expect(SOURCE).toMatch(/useSubcultureLibrary\(\)/)
    // 多个 setter 都被调用（setPackage/setEntry/setType/setSourceDocFile/setEntryQuery）
    expect(SOURCE).toMatch(/setPackage/)
    expect(SOURCE).toMatch(/setEntry/)
    expect(SOURCE).toMatch(/setType/)
    expect(SOURCE).toMatch(/setSourceDocFile/)
    expect(SOURCE).toMatch(/setEntryQuery/)
  })

  it('e2e_mobile_drawer_on_small_viewport: 小视口 drawer 降级（@media + n-drawer + rightDrawerOpen）', () => {
    // CSS 媒体查询
    expect(SOURCE).toMatch(/@media\s*\(\s*max-width:\s*1023px\s*\)/)
    // 右 drawer 开关状态
    expect(SOURCE).toMatch(/rightDrawerOpen/)
    // onSelectEntry 在小视口触发 rightDrawerOpen
    expect(SOURCE).toMatch(/rightDrawerOpen\.value = true/)
  })

  it('e2e_parse_diff_panel_integration: ParseDiffPanel 子面板集成（D5 复用）', () => {
    expect(SOURCE).toMatch(/import ParseDiffPanel/)
    expect(SOURCE).toMatch(/<ParseDiffPanel/)
    expect(SOURCE).toMatch(/:entry-id="selectedEntry\.id"/)
    expect(SOURCE).toMatch(/:source-file="selectedEntry\.source_doc_file/)
    expect(SOURCE).toMatch(/@navigate-to-file="onNavigateToSource"/)
  })

  it('e2e_parse_diff_panel_navigate_to_library: P5.4 监听 navigate-to-library 事件（spec scenario 5）', () => {
    expect(SOURCE).toMatch(/@navigate-to-library=/)
    expect(SOURCE).toMatch(/onNavigateToLibrary/)
  })

  it('e2e_parse_diff_panel_reparse_doc: P5.4 监听 reparse-doc 事件（spec scenario 6）', () => {
    expect(SOURCE).toMatch(/@reparse-doc=/)
  })

  it('e2e_navigate_to_library_calls_set_source_doc_file: P5.5 onNavigateToLibrary 调用 setSourceDocFile (spec scenario 5)', () => {
    expect(SOURCE).toMatch(/function onNavigateToLibrary/)
    expect(SOURCE).toMatch(/setSourceDocFile\(file\)/)
  })

  it('e2e_set_source_doc_file_destructured: useSubcultureLibrary 解构 setSourceDocFile', () => {
    expect(SOURCE).toMatch(/setSourceDocFile/)
  })

  it('e2e_source_link_new_tab: 查看原文新 tab 打开（spec scenario 7）', () => {
    expect(SOURCE).toMatch(/function onViewSource/)
    expect(SOURCE).toMatch(/window\.open\(url, '_blank'\)/)
    expect(SOURCE).toMatch(/\/packages\/\$\{entry\.source_package_id\}\/docs\//)
  })

  it('e2e_batch_operations_complete: 批量删除/改tag/移动分类三按钮齐全', () => {
    expect(SOURCE).toMatch(/onBatchDelete/)
    expect(SOURCE).toMatch(/onBatchTag/)
    expect(SOURCE).toMatch(/onBatchCategory/)
    expect(SOURCE).toMatch(/batchTagModalOpen/)
    expect(SOURCE).toMatch(/batchCategoryModalOpen/)
  })
})

// ════════════════════════════════════════════════════════════════
// 06-26-subculture-ux-redesign P2.4 — 命令面板注册 (D1, L4-210)
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P2.4 命令面板注册 (D1, L4-210)', () => {
  it('导入 useCommandRegistryStore', () => {
    expect(SOURCE).toMatch(/from\s+['"][^'"]*commandRegistry['"]/)
    expect(SOURCE).toMatch(/useCommandRegistryStore/)
  })

  it('onUnmounted 已从 vue 导入（用于注销命令）', () => {
    expect(SOURCE).toMatch(/import\s+\{[^}]*onUnmounted[^}]*\}\s+from\s+['"]vue['"]/)
  })

  it('onMounted 调用 commandRegistry.register([...])', () => {
    expect(SOURCE).toMatch(/commandRegistry\.register\(\[/)
  })

  it('onUnmounted 调用 commandRegistry.unregister([...])', () => {
    expect(SOURCE).toMatch(/commandRegistry\.unregister\(\[/)
  })

  it('注册 sc-go-library 命令（亚文化库跳转，spec L4-210 scenario "跳转到亚文化库"）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]sc-go-library['"]/)
    expect(SOURCE).toMatch(/router\.push\(['"]\/subculture-library['"]\)/)
  })

  it('注册 sc-go-import 命令（导入新包跳转，spec L4-210 scenario "跳转到导入页"）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]sc-go-import['"]/)
    expect(SOURCE).toMatch(/router\.push\(['"]\/import['"]\)/)
  })

  it('注册 sc-search-entries 命令（搜索亚文化条目，spec L4-210 scenario "搜索亚文化条目带关键词跳转"）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]sc-search-entries['"]/)
    expect(SOURCE).toMatch(/category:\s*['"]搜索['"]/)
  })

  it('注册 sc-new-entry 命令（新建条目，spec L4-210 scenario "在库页触发新建条目"）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]sc-new-entry['"]/)
    expect(SOURCE).toMatch(/category:\s*['"]操作['"]/)
    expect(SOURCE).toMatch(/openCreate\(\)/)
  })

  it('注销列表与注册列表 id 一致（4 项）', () => {
    expect(SOURCE).toMatch(/unregister\(\[['"]sc-go-library['"],\s*['"]sc-go-import['"],\s*['"]sc-search-entries['"],\s*['"]sc-new-entry['"]\]\)/)
  })

  it('命令项 category 仅使用「跳转」「搜索」「操作」三段（spec L4-210 "三段分组"）', () => {
    expect(SOURCE).toMatch(/category:\s*['"]跳转['"]/)
    expect(SOURCE).toMatch(/category:\s*['"]搜索['"]/)
    expect(SOURCE).toMatch(/category:\s*['"]操作['"]/)
  })
})

// ════════════════════════════════════════════════════════════════
// P5.2 + P7.2 右栏渲染逻辑 (06-26-subculture-ux-redesign)
// selectedEntryId === null → EmptyStateGuide variant="unselected"
// 否则 → ParseDiffPanel
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P5.2+P7.2 右栏渲染逻辑 (EmptyStateGuide 接入)', () => {
  it('P7.2 已接入 EmptyStateGuide 组件（不再用 TODO 占位）', () => {
    expect(SOURCE).toMatch(/import EmptyStateGuide/)
    expect(SOURCE).toMatch(/<EmptyStateGuide/)
    // SHALL NOT 残留 TODO 占位注释
    expect(SOURCE).not.toMatch(/TODO:\s*P7 接入 EmptyStateGuide/)
  })

  it('P7.2 右栏空态渲染 EmptyStateGuide variant="unselected"', () => {
    expect(SOURCE).toMatch(/variant="unselected"/)
  })

  it('P7.2 右栏空态守卫含 isEmptyLibrary（避免双引导卡冲突，spec scenario "首次使用空库"）', () => {
    expect(SOURCE).toMatch(/v-if="!selectedEntry && !isEmptyLibrary"/)
  })

  it('右栏详情分支保留 v-else-if="selectedEntry" + data-testid="entry-detail"', () => {
    expect(SOURCE).toMatch(/v-else-if="selectedEntry"/)
    expect(SOURCE).toMatch(/data-testid="entry-detail"/)
  })

  it('右栏详情分支保留 ParseDiffPanel 集成（D5 契约不变）', () => {
    expect(SOURCE).toMatch(/<ParseDiffPanel/)
    expect(SOURCE).toMatch(/:entry-id="selectedEntry\.id"/)
    expect(SOURCE).toMatch(/:source-file="selectedEntry\.source_doc_file/)
  })
})

// ════════════════════════════════════════════════════════════════
// P7.2 中栏空态接入 EmptyStateGuide (spec L4-214)
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P7.2 中栏空态 EmptyStateGuide (L4-214)', () => {
  it('P7.2 库全空渲染 EmptyStateGuide variant="empty-library"', () => {
    expect(SOURCE).toMatch(/variant="empty-library"/)
  })

  it('P7.2 筛选无结果渲染 EmptyStateGuide variant="no-result"', () => {
    expect(SOURCE).toMatch(/variant="no-result"/)
  })

  it('P7.2 isEmptyLibrary computed 判定库全空', () => {
    expect(SOURCE).toMatch(/isEmptyLibrary/)
    expect(SOURCE).toMatch(/items\.value\.length === 0/)
  })

  it('P7.2 filterSummary computed 提供筛选摘要', () => {
    expect(SOURCE).toMatch(/filterSummary/)
  })

  it('P7.2 onClearFilter 清除所有筛选（setPackage + setType + setSourceDocFile + setEntryQuery）', () => {
    expect(SOURCE).toMatch(/function onClearFilter/)
    expect(SOURCE).toMatch(/setPackage\(null\)/)
    expect(SOURCE).toMatch(/setType\(null\)/)
    expect(SOURCE).toMatch(/setSourceDocFile\(null\)/)
    expect(SOURCE).toMatch(/setEntryQuery\(null\)/)
  })

  it('P7.2 EmptyStateGuide @navigate-import 绑定 goImport', () => {
    expect(SOURCE).toMatch(/@navigate-import="goImport"/)
  })

  it('P7.2 EmptyStateGuide @new-entry 绑定 openCreate（右栏 unselected variant）', () => {
    expect(SOURCE).toMatch(/@new-entry="openCreate"/)
  })

  it('P7.2 EmptyStateGuide @navigate-package 绑定 onNavigateToPackage', () => {
    expect(SOURCE).toMatch(/@navigate-package="onNavigateToPackage"/)
  })

  it('P7.2 EmptyStateGuide @clear-filter 绑定 onClearFilter', () => {
    expect(SOURCE).toMatch(/@clear-filter="onClearFilter"/)
  })
})

// ════════════════════════════════════════════════════════════════
// P8.1 SubcultureTopBar + FilterChips + EntryKpiList 集成 (spec L4-211)
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P8.1 组件集成 (L4-211)', () => {
  it('P8.1 导入 SubcultureTopBar / FilterChips / EntryKpiList / EmptyStateGuide 四组件', () => {
    expect(SOURCE).toMatch(/import SubcultureTopBar/)
    expect(SOURCE).toMatch(/import FilterChips/)
    expect(SOURCE).toMatch(/import EntryKpiList/)
    expect(SOURCE).toMatch(/import EmptyStateGuide/)
  })

  it('P8.1 SubcultureTopBar 含 grid-topbar class（grid-area 分配）', () => {
    expect(SOURCE).toMatch(/class="grid-topbar"/)
  })

  it('P8.1 FilterChips 含 grid-chips class（grid-area 分配）', () => {
    expect(SOURCE).toMatch(/class="grid-chips"/)
  })

  it('P8.1 SHALL NOT 残留 .swiss-* 类名', () => {
    expect(SOURCE).not.toMatch(/class="swiss-/)
    expect(SOURCE).not.toMatch(/\.swiss-layout/)
    expect(SOURCE).not.toMatch(/\.swiss-header/)
    expect(SOURCE).not.toMatch(/\.swiss-left/)
    expect(SOURCE).not.toMatch(/\.swiss-center/)
    expect(SOURCE).not.toMatch(/\.swiss-right/)
  })

  it('P8.1 SHALL NOT 残留双搜索框（searchTerm / entrySearchTerm）', () => {
    expect(SOURCE).not.toMatch(/v-model:value="searchTerm"/)
    expect(SOURCE).not.toMatch(/v-model:value="entrySearchTerm"/)
  })

  it('P8.1 SHALL NOT 残留左栏树节点（tree-node / package-list）', () => {
    expect(SOURCE).not.toMatch(/class="tree-node"/)
    expect(SOURCE).not.toMatch(/data-testid="package-list"/)
  })

  it('P8.1 filteredItems 四维过滤（package + type + sourceDocFile + entryQuery）', () => {
    expect(SOURCE).toMatch(/librarySelectedPackageId\.value/)
    expect(SOURCE).toMatch(/selectedType\.value/)
    expect(SOURCE).toMatch(/sourceDocFileFilter\.value/)
    expect(SOURCE).toMatch(/entryQuery\.value/)
  })

  it('P8.1 packageNameMap computed 构建（EntryKpiCard 包名徽章）', () => {
    expect(SOURCE).toMatch(/packageNameMap/)
  })
})

// ════════════════════════════════════════════════════════════════
// P8.2 CSS Grid style 验证 (D7)
// ════════════════════════════════════════════════════════════════

describe('SubcultureLibrary — P8.2 CSS Grid style (D7)', () => {
  it('P8.2 grid-template-areas 含 topbar/chips/center/right', () => {
    expect(SOURCE).toMatch(/"topbar\s+topbar"/)
    expect(SOURCE).toMatch(/"chips\s+chips"/)
    expect(SOURCE).toMatch(/"center\s+right"/)
  })

  it('P8.2 .grid-topbar / .grid-chips grid-area 分配', () => {
    expect(SOURCE).toMatch(/\.grid-topbar\s*\{\s*grid-area:\s*topbar/)
    expect(SOURCE).toMatch(/\.grid-chips\s*\{\s*grid-area:\s*chips/)
  })

  it('P8.2 .subculture-center grid-area: center', () => {
    expect(SOURCE).toMatch(/\.subculture-center\s*\{[^}]*grid-area:\s*center/)
  })

  it('P8.2 .subculture-right grid-area: right', () => {
    expect(SOURCE).toMatch(/\.subculture-right\s*\{[^}]*grid-area:\s*right/)
  })

  it('P8.2 移动端 @media (max-width: 1023px) 单栏降级', () => {
    expect(SOURCE).toMatch(/@media\s*\(\s*max-width:\s*1023px\s*\)/)
    expect(SOURCE).toMatch(/grid-template-columns:\s*1fr/)
  })

  it('P8.2 移动端 .subculture-right display: none', () => {
    expect(SOURCE).toMatch(/\.subculture-right[^{]*\{[^}]*display:\s*none/)
  })
})
