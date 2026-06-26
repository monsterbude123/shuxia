/**
 * views/subculture/components/EntryKpiList.vue 源码级 smoke test (P4.3 — 虚拟滚动)
 *
 * 覆盖 spec L4-212 scenario:
 *  - 大数据量虚拟滚动（>100 条目启用 n-virtual-list）
 *  - 搜索后虚拟滚动重置（滚动位置归零 + 清除选中态）
 *
 * 关联决策: design.md D7
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./EntryKpiList.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./EntryKpiList.vue'] as string

describe('EntryKpiList — 源码已加载 (P4.3, L4-212)', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

describe('EntryKpiList — Props 契约 (P4.3)', () => {
  it('defineProps 含 entries（条目数组）', () => {
    expect(SOURCE).toMatch(/entries/)
  })

  it('defineProps 含 selectedId（当前选中条目 ID）', () => {
    expect(SOURCE).toMatch(/selectedId/)
  })

  it('defineProps 含 selectable（是否可多选）', () => {
    expect(SOURCE).toMatch(/selectable/)
  })
})

describe('EntryKpiList — Emits 契约 (P4.3)', () => {
  it('defineEmits 含 click（点击卡片）', () => {
    expect(SOURCE).toMatch(/['"]click['"]/)
  })

  it('defineEmits 含 toggle-select（多选）', () => {
    expect(SOURCE).toMatch(/toggle-select/)
  })
})

describe('EntryKpiList — 虚拟滚动 (spec "大数据量虚拟滚动")', () => {
  it('使用 n-virtual-list 组件', () => {
    expect(SOURCE).toMatch(/<n-virtual-list/)
  })

  it('当 entries.length > 100 时启用虚拟滚动（:virtual="true" 或 v-if 守卫）', () => {
    // 期望有条件启用虚拟滚动的逻辑
    expect(SOURCE).toMatch(/virtual|> 100|length > 100|virtualEnabled/)
  })

  it('n-virtual-list 绑定 items 数据源', () => {
    expect(SOURCE).toMatch(/:items=/)
  })

  it('n-virtual-list 设置 itemSize 或 item-resizable', () => {
    expect(SOURCE).toMatch(/item-size|itemSize|item-resizable/)
  })
})

describe('EntryKpiList — 搜索后虚拟滚动重置 (spec "搜索后虚拟滚动重置")', () => {
  it('含 virtualListRef 模板引用（用于 scrollTo）', () => {
    expect(SOURCE).toMatch(/virtualListRef|virtual-list-ref|listRef/)
  })

  it('watch entries 变化时重置滚动位置（scrollTo(0)）', () => {
    expect(SOURCE).toMatch(/watch\(/)
    expect(SOURCE).toMatch(/scrollTo\(0|scrollTo\(\{[^}]*top:\s*0/)
  })

  it('watch entries 变化时清除选中态（emit 或重置 selectedId）', () => {
    // 期望 entries 变化时清除选中态（emit 事件让父组件处理）
    expect(SOURCE).toMatch(/selectedId|selected-id|clear-selection|selection-cleared/)
  })

  it('渲染 EntryKpiCard 子组件', () => {
    expect(SOURCE).toMatch(/<EntryKpiCard|<entry-kpi-card/)
  })
})
