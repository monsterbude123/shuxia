/**
 * views/subculture/composables/useEntryList.ts 单元测试 (P4.1 — 4 维过滤)
 *
 * 验证：
 *  - 4 维过滤组合：packageId / type / q / sourceDocFile
 *  - packageId === MANUAL_PACKAGE_ID 时筛 source_package_id=null
 *  - q 关键词在 name / tags / content.entries 中匹配
 *  - sourceDocFile 在 entry.source_doc_file 上匹配
 *  - loading / error / refresh 状态
 *
 * 关联 spec: L4-212 scenario "搜索后虚拟滚动重置"
 * 关联决策: design.md D4
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { computed, ref } from 'vue'

// ── mocks ──
const mockState = vi.hoisted(() => ({
  listSubcultureItems: vi.fn(),
  route: { query: {} as Record<string, unknown> },
  router: { replace: vi.fn() },
}))

vi.mock('../../../api/subcultureLibrary', () => ({
  listSubcultureItems: mockState.listSubcultureItems,
}))

vi.mock('vue-router', () => ({
  useRoute: () => mockState.route,
  useRouter: () => mockState.router,
}))

import { useEntryList } from './useEntryList'
import type { SubcultureLibraryItem } from '../../../api/subcultureLibrary'

const MOCK_ITEMS: SubcultureLibraryItem[] = [
  {
    id: 'e1',
    type: 'meme',
    name: 'edgerunner',
    content: { entries: [{ key: 'aka', value: '赛博朋克边缘人' }] },
    tags: ['cyberpunk', 'future'],
    source_package_id: 'pkg-001',
    source_doc_file: 'glossary.md',
    created_at: '2026-06-01T00:00:00Z',
    updated_at: '2026-06-26T10:00:00Z',
  },
  {
    id: 'e2',
    type: 'terminology',
    name: '玄黄界',
    content: { entries: [{ key: 'def', value: '玄黄界基础设定' }] },
    tags: ['xuanhuang'],
    source_package_id: 'pkg-002',
    source_doc_file: 'intro.md',
    created_at: '2026-06-01T00:00:00Z',
    updated_at: '2026-06-26T10:00:00Z',
  },
  {
    id: 'e3',
    type: 'meme',
    name: '手工梗',
    content: { entries: [{ key: 'desc', value: '用户手工创建' }] },
    tags: [],
    source_package_id: null,
    source_doc_file: null,
    created_at: '2026-06-01T00:00:00Z',
    updated_at: '2026-06-26T10:00:00Z',
  },
]

beforeEach(() => {
  mockState.listSubcultureItems.mockReset()
  mockState.router.replace.mockReset()
  // 清空 query
  for (const k of Object.keys(mockState.route.query)) {
    delete mockState.route.query[k]
  }
})

describe('useEntryList — 4 维过滤 (P4.1, D4)', () => {
  it('packageId 过滤：仅返回 source_package_id 匹配的条目', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })
    mockState.route.query = { package: 'pkg-001' }

    const filter = computed(() => ({
      packageId: 'pkg-001',
      type: null,
      q: null,
      sourceDocFile: null,
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(1)
    expect(list.entries.value[0].id).toBe('e1')
  })

  it('packageId === __manual__ 时筛 source_package_id=null', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({
      packageId: '__manual__',
      type: null,
      q: null,
      sourceDocFile: null,
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(1)
    expect(list.entries.value[0].id).toBe('e3')
  })

  it('packageId === null 时返回全部', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({
      packageId: null,
      type: null,
      q: null,
      sourceDocFile: null,
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(3)
  })

  it('type 过滤：仅返回 type 匹配的条目', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({
      packageId: null,
      type: 'meme',
      q: null,
      sourceDocFile: null,
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(2)
    expect(list.entries.value.map((e) => e.id).sort()).toEqual(['e1', 'e3'])
  })

  it('q 过滤：在 name 中匹配', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({
      packageId: null,
      type: null,
      q: 'edgerunner',
      sourceDocFile: null,
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(1)
    expect(list.entries.value[0].id).toBe('e1')
  })

  it('q 过滤：在 tags 中匹配（大小写不敏感）', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({
      packageId: null,
      type: null,
      q: 'CYBER',
      sourceDocFile: null,
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(1)
    expect(list.entries.value[0].id).toBe('e1')
  })

  it('q 过滤：在 content.entries key/value 中匹配', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({
      packageId: null,
      type: null,
      q: '边缘人',
      sourceDocFile: null,
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(1)
    expect(list.entries.value[0].id).toBe('e1')
  })

  it('sourceDocFile 过滤：在 entry.source_doc_file 上匹配', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({
      packageId: null,
      type: null,
      q: null,
      sourceDocFile: 'glossary.md',
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(1)
    expect(list.entries.value[0].id).toBe('e1')
  })

  it('4 维组合过滤：packageId + type + q + sourceDocFile', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({
      packageId: 'pkg-001',
      type: 'meme',
      q: 'edgerunner',
      sourceDocFile: 'glossary.md',
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(1)
    expect(list.entries.value[0].id).toBe('e1')
  })

  it('4 维组合无匹配时返回空数组', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({
      packageId: 'pkg-001',
      type: 'terminology',
      q: null,
      sourceDocFile: null,
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(0)
  })
})

describe('useEntryList — 状态管理 (P4.1)', () => {
  it('初始 loading=false，refresh 期间 loading=true', async () => {
    let resolveQuery: (v: unknown) => void = () => {}
    mockState.listSubcultureItems.mockReturnValue(
      new Promise((r) => {
        resolveQuery = r
      }),
    )

    const filter = computed(() => ({ packageId: null, type: null, q: null, sourceDocFile: null }))
    const list = useEntryList(filter)

    expect(list.loading.value).toBe(false)
    const p = list.refresh()
    expect(list.loading.value).toBe(true)
    resolveQuery({ data: { items: [], total: 0 } })
    await p
    expect(list.loading.value).toBe(false)
  })

  it('API 失败时 error 有值 + loading=false', async () => {
    mockState.listSubcultureItems.mockRejectedValue(new Error('网络错误'))

    const filter = computed(() => ({ packageId: null, type: null, q: null, sourceDocFile: null }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.error.value).toBeTruthy()
    expect(list.error.value).toContain('网络错误')
    expect(list.loading.value).toBe(false)
    expect(list.entries.value).toEqual([])
  })

  it('refresh 多次取最新数据', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const filter = computed(() => ({ packageId: null, type: null, q: null, sourceDocFile: null }))
    const list = useEntryList(filter)
    await list.refresh()
    expect(list.entries.value.length).toBe(3)

    // 第二次返回空
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: [], total: 0 } })
    await list.refresh()
    expect(list.entries.value.length).toBe(0)
  })
})

describe('useEntryList — 响应式 filter 变化 (P4.1, D4)', () => {
  it('filter 是 ComputedRef 时支持响应式更新', async () => {
    mockState.listSubcultureItems.mockResolvedValue({ data: { items: MOCK_ITEMS, total: 3 } })

    const packageIdRef = ref<string | null>(null)
    const filter = computed(() => ({
      packageId: packageIdRef.value,
      type: null,
      q: null,
      sourceDocFile: null,
    }))
    const list = useEntryList(filter)
    await list.refresh()

    expect(list.entries.value.length).toBe(3)

    // 切换 packageId
    packageIdRef.value = 'pkg-001'
    // filter 变化触发 entries 重新过滤（不重新调 API，仅前端 filter）
    expect(list.entries.value.length).toBe(1)
    expect(list.entries.value[0].id).toBe('e1')
  })
})
