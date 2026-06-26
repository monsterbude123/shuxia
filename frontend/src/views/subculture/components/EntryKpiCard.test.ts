/**
 * views/subculture/components/EntryKpiCard.vue 源码级 smoke test (P4.2 — KPI 卡)
 *
 * 覆盖 spec L4-212 scenario:
 *  - 卡片完整信息展示（类型徽章 + 主标题 + 来源包徽章 + sparkline + 时间）
 *  - 高亮主指标（引用次数 ≥ 20px）
 *  - 引用次数大于 0 显示 sparkline
 *  - 引用次数为 0 显示灰色横线
 *  - 引用次数缺失回退为 0
 *  - 包来源条目显示包徽章
 *  - 手工条目显示手工徽章
 *  - 点击卡片选中
 *  - hover 高亮
 *  - 多选复选框
 *
 * 关联决策: design.md D5
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./EntryKpiCard.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./EntryKpiCard.vue'] as string

describe('EntryKpiCard — 源码已加载 (P4.2, L4-212)', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.2 Props / Emits 契约
// ════════════════════════════════════════════════════════════════

describe('EntryKpiCard — Props 契约 (P4.2)', () => {
  it('defineProps 含 entry（条目对象）', () => {
    expect(SOURCE).toMatch(/entry/)
  })

  it('defineProps 含 selected（选中态）', () => {
    expect(SOURCE).toMatch(/selected/)
  })

  it('defineProps 含 selectable（是否可多选）', () => {
    expect(SOURCE).toMatch(/selectable/)
  })
})

describe('EntryKpiCard — Emits 契约 (P4.2)', () => {
  it('defineEmits 含 click（点击卡片选中）', () => {
    expect(SOURCE).toMatch(/['"]click['"]/)
  })

  it('defineEmits 含 toggle-select（多选复选框）', () => {
    expect(SOURCE).toMatch(/toggle-select/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.2 卡片完整信息展示 — spec scenario "卡片完整信息展示"
// ════════════════════════════════════════════════════════════════

describe('EntryKpiCard — 卡片完整信息展示 (spec "卡片完整信息展示")', () => {
  it('左上角渲染 TypeBadge 组件', () => {
    expect(SOURCE).toMatch(/<TypeBadge|<type-badge/)
  })

  it('主标题渲染 entry.name（大字号加粗）', () => {
    expect(SOURCE).toMatch(/entry\.name|entry\?\.name/)
  })

  it('渲染来源包徽章（source_package_id 查包名）', () => {
    expect(SOURCE).toMatch(/source_package_id/)
  })

  it('右下角渲染 sparkline + 数字（引用次数）', () => {
    expect(SOURCE).toMatch(/sparkline|reference.*count|referenced_count|referencedCount/)
  })

  it('底栏渲染 entry.updated_at 时间', () => {
    expect(SOURCE).toMatch(/updated_at|updated_at|updatedAt/)
  })

  it('SHALL NOT 显示完整 content.entries[] JSON', () => {
    // 不应直接渲染完整 JSON
    expect(SOURCE).not.toMatch(/JSON\.stringify\(entry\.content/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.2 高亮主指标 — spec scenario "高亮主指标"
// ════════════════════════════════════════════════════════════════

describe('EntryKpiCard — 高亮主指标 (spec "高亮主指标")', () => {
  it('引用次数数字字号 ≥ 20px（kpi-card__count 大字号样式）', () => {
    expect(SOURCE).toMatch(/font-size:\s*2[0-9]px|font-size:\s*≥\s*20px|kpi-card__count/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.2 引用次数 sparkline — spec scenario "引用次数大于 0 显示 sparkline" / "引用次数为 0" / "引用次数缺失"
// ════════════════════════════════════════════════════════════════

describe('EntryKpiCard — 引用次数 sparkline (spec "引用次数大于 0/为 0/缺失")', () => {
  it('引用次数 > 0 时显示 SVG sparkline', () => {
    // 期望有 SVG 元素或 sparkline class
    expect(SOURCE).toMatch(/<svg|sparkline/)
  })

  it('引用次数 = 0 时显示灰色横线（占位 sparkline）', () => {
    // 期望有 v-if 守卫或条件渲染区分 0 与非 0
    expect(SOURCE).toMatch(/referencedCount\s*===\s*0|count\s*===\s*0|referenced_count\s*===\s*0|v-if.*count/)
  })

  it('引用次数缺失时回退为 0（不显示 NaN/undefined）', () => {
    // 期望有 ?? 0 或 || 0 兜底
    expect(SOURCE).toMatch(/\?\?\s*0|\|\|\s*0/)
  })

  it('引用次数 = 0 时鼠标悬浮显示 tooltip"该条目尚未被任何文档引用"', () => {
    expect(SOURCE).toMatch(/尚未被任何文档引用|该条目尚未被/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.2 来源包徽章 — spec scenario "包来源条目显示包徽章" / "手工条目显示手工徽章"
// ════════════════════════════════════════════════════════════════

describe('EntryKpiCard — 来源包徽章 (spec "包来源/手工条目徽章")', () => {
  it('source_package_id 非空时显示包名徽章', () => {
    expect(SOURCE).toMatch(/source_package_id/)
  })

  it('source_package_id 为 null 时显示"手工"徽章', () => {
    expect(SOURCE).toMatch(/手工/)
  })

  it('手工徽章含 Edit 图标（lucide-vue-next）', () => {
    expect(SOURCE).toMatch(/Edit|Pencil/)
  })

  it('点击徽章触发包筛选（emit 或事件）', () => {
    // 期望徽章有 @click 事件
    expect(SOURCE).toMatch(/@click.*filter-package|@click.*select-package|onPackageClick|onSelectPackage/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.2 卡片交互与选中态 — spec scenario "点击卡片选中" / "hover 高亮" / "多选复选框"
// ════════════════════════════════════════════════════════════════

describe('EntryKpiCard — 卡片交互与选中态 (spec "点击选中/hover/多选")', () => {
  it('点击卡片触发 click emit', () => {
    expect(SOURCE).toMatch(/emit\(['"]click['"]/)
  })

  it('选中态：紫色左边框 + 浅紫背景（kpi-card--selected class）', () => {
    expect(SOURCE).toMatch(/kpi-card--selected|kpi-card--active/)
  })

  it('hover 态：浅灰背景（kpi-card:hover 或 kpi-card--hover）', () => {
    expect(SOURCE).toMatch(/kpi-card:hover|kpi-card--hover/)
  })

  it('selectable=true 时渲染复选框（n-checkbox）', () => {
    expect(SOURCE).toMatch(/<n-checkbox/)
  })

  it('复选框 toggle 触发 toggle-select emit', () => {
    expect(SOURCE).toMatch(/emit\(['"]toggle-select['"]/)
  })

  it('复选框 @click.stop 阻止冒泡（避免触发卡片点击）', () => {
    expect(SOURCE).toMatch(/@click\.stop/)
  })
})

// ════════════════════════════════════════════════════════════════
// P4.2 复用 TypeBadge / typeBadgeConfig — D5 单一来源
// ════════════════════════════════════════════════════════════════

describe('EntryKpiCard — 复用 TypeBadge (D5 单一来源)', () => {
  it('导入 TypeBadge 组件', () => {
    expect(SOURCE).toMatch(/from\s+['"][^'"]*TypeBadge(\.vue)?['"]/)
  })
})
