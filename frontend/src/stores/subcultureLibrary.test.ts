/**
 * stores/subcultureLibrary.ts 单元测试 (D8 — URL query 双向同步)
 *
 * 验证 useSubcultureLibrary composable：
 *  - 从 URL query 初始化（package / entry / tab / source_doc_file）
 *  - setX 方法调用 router.replace 更新 URL
 *  - 默认值（tab='list'）
 *  - 保留其他 query 参数（不污染 history）
 *
 * 关联 spec: subculture-library-browse scenario 11
 * 关联决策: design.md D8
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'

// ── mock vue-router ──
// 用 vi.hoisted 提升可变 mock 状态，避免 vi.mock 工厂引用外部变量的 TDZ 问题
const mockState = vi.hoisted(() => ({
  route: { query: {} as Record<string, unknown> },
  router: {
    replace: vi.fn(),
    push: vi.fn(),
  },
}))

vi.mock('vue-router', () => ({
  useRoute: () => mockState.route,
  useRouter: () => mockState.router,
}))

import { useSubcultureLibrary } from './subcultureLibrary'

beforeEach(() => {
  // 清空 query
  for (const k of Object.keys(mockState.route.query)) {
    delete mockState.route.query[k]
  }
  mockState.router.replace.mockReset()
  mockState.router.push.mockReset()
})

describe('useSubcultureLibrary — 从 URL query 初始化 (D8)', () => {
  it('从 ?package=pkg1&entry=ent1&tab=diff 初始化', () => {
    mockState.route.query = { package: 'pkg1', entry: 'ent1', tab: 'diff' }

    const { selectedPackageId, selectedEntryId, selectedTab } = useSubcultureLibrary()

    expect(selectedPackageId.value).toBe('pkg1')
    expect(selectedEntryId.value).toBe('ent1')
    expect(selectedTab.value).toBe('diff')
  })

  it('无 query 参数时 tab 默认 "list"', () => {
    mockState.route.query = {}

    const { selectedTab } = useSubcultureLibrary()

    expect(selectedTab.value).toBe('list')
  })

  it('无 query 参数时 selectedPackageId / selectedEntryId 为 null', () => {
    mockState.route.query = {}

    const { selectedPackageId, selectedEntryId } = useSubcultureLibrary()

    expect(selectedPackageId.value).toBeNull()
    expect(selectedEntryId.value).toBeNull()
  })

  it('sourceDocFileFilter 从 URL ?source_doc_file 读取', () => {
    mockState.route.query = { source_doc_file: 'yiuti.md' }

    const { sourceDocFileFilter } = useSubcultureLibrary()

    expect(sourceDocFileFilter.value).toBe('yiuti.md')
  })
})

describe('useSubcultureLibrary — setX 更新 URL query (D8)', () => {
  it('setPackage 后 router.replace 更新 query.package', () => {
    mockState.route.query = {}

    const { setPackage } = useSubcultureLibrary()
    setPackage('pkg1')

    expect(mockState.router.replace).toHaveBeenCalledTimes(1)
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ package: 'pkg1' })
  })

  it('setEntry 后 router.replace 更新 query.entry', () => {
    mockState.route.query = {}

    const { setEntry } = useSubcultureLibrary()
    setEntry('ent1')

    expect(mockState.router.replace).toHaveBeenCalledTimes(1)
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ entry: 'ent1' })
  })

  it('setTab 后 router.replace 更新 query.tab', () => {
    mockState.route.query = {}

    const { setTab } = useSubcultureLibrary()
    setTab('diff')

    expect(mockState.router.replace).toHaveBeenCalledTimes(1)
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ tab: 'diff' })
  })

  it('setSourceDocFile 后 router.replace 更新 query.source_doc_file', () => {
    mockState.route.query = {}

    const { setSourceDocFile } = useSubcultureLibrary()
    setSourceDocFile('glossary.md')

    expect(mockState.router.replace).toHaveBeenCalledTimes(1)
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ source_doc_file: 'glossary.md' })
  })
})

describe('useSubcultureLibrary — 保留其他 query 参数 (D8)', () => {
  it('setPackage 时保留已有的其他 query 参数', () => {
    mockState.route.query = { foo: 'bar', baz: 'qux' }

    const { setPackage } = useSubcultureLibrary()
    setPackage('pkg1')

    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ foo: 'bar', baz: 'qux', package: 'pkg1' })
  })

  it('setEntry 时保留已有的 package query 参数', () => {
    mockState.route.query = { package: 'pkg1' }

    const { setEntry } = useSubcultureLibrary()
    setEntry('ent1')

    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ package: 'pkg1', entry: 'ent1' })
  })
})

describe('useSubcultureLibrary — 清除 query 参数 (D8)', () => {
  it('setPackage(null) 移除 query.package', () => {
    mockState.route.query = { package: 'pkg1' }

    const { setPackage } = useSubcultureLibrary()
    setPackage(null)

    const arg = mockState.router.replace.mock.calls[0][0]
    // package 应为 undefined（router 会移除 undefined 的 query）
    expect(arg.query.package).toBeUndefined()
  })

  it('setEntry(null) 移除 query.entry', () => {
    mockState.route.query = { entry: 'ent1' }

    const { setEntry } = useSubcultureLibrary()
    setEntry(null)

    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query.entry).toBeUndefined()
  })
})

describe('useSubcultureLibrary — 用 replace 不污染 history (D8)', () => {
  it('setPackage 调用 router.replace 而非 router.push', () => {
    mockState.route.query = {}

    const { setPackage } = useSubcultureLibrary()
    setPackage('pkg1')

    expect(mockState.router.replace).toHaveBeenCalledTimes(1)
    expect(mockState.router.push).not.toHaveBeenCalled()
  })
})

// ════════════════════════════════════════════════════════════════
// P1.3 扩展：selectedType / viewMode / entryQuery / packageQuery (D3, D4)
// 06-26-subculture-ux-redesign
// ════════════════════════════════════════════════════════════════

describe('useSubcultureLibrary — selectedType (D3, ?type=)', () => {
  it('从 ?type=meme 初始化', () => {
    mockState.route.query = { type: 'meme' }
    const { selectedType } = useSubcultureLibrary()
    expect(selectedType.value).toBe('meme')
  })

  it('无 query 时 selectedType 为 null', () => {
    mockState.route.query = {}
    const { selectedType } = useSubcultureLibrary()
    expect(selectedType.value).toBeNull()
  })

  it('setType 后 router.replace 更新 query.type', () => {
    mockState.route.query = {}
    const { setType } = useSubcultureLibrary()
    setType('terminology')
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ type: 'terminology' })
  })

  it('setType(null) 移除 query.type', () => {
    mockState.route.query = { type: 'meme' }
    const { setType } = useSubcultureLibrary()
    setType(null)
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query.type).toBeUndefined()
  })
})

describe('useSubcultureLibrary — viewMode (D3, ?view=)', () => {
  it('从 ?view=diff 初始化', () => {
    mockState.route.query = { view: 'diff' }
    const { viewMode } = useSubcultureLibrary()
    expect(viewMode.value).toBe('diff')
  })

  it('无 query 时 viewMode 为 null', () => {
    mockState.route.query = {}
    const { viewMode } = useSubcultureLibrary()
    expect(viewMode.value).toBeNull()
  })

  it('setView 后 router.replace 更新 query.view', () => {
    mockState.route.query = {}
    const { setView } = useSubcultureLibrary()
    setView('diff')
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ view: 'diff' })
  })

  it('setView(null) 移除 query.view', () => {
    mockState.route.query = { view: 'diff' }
    const { setView } = useSubcultureLibrary()
    setView(null)
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query.view).toBeUndefined()
  })
})

describe('useSubcultureLibrary — entryQuery (D3, ?q=)', () => {
  it('从 ?q=edgerunner 初始化', () => {
    mockState.route.query = { q: 'edgerunner' }
    const { entryQuery } = useSubcultureLibrary()
    expect(entryQuery.value).toBe('edgerunner')
  })

  it('无 query 时 entryQuery 为 null', () => {
    mockState.route.query = {}
    const { entryQuery } = useSubcultureLibrary()
    expect(entryQuery.value).toBeNull()
  })

  it('setEntryQuery 后 router.replace 更新 query.q', () => {
    mockState.route.query = {}
    const { setEntryQuery } = useSubcultureLibrary()
    setEntryQuery('edgerunner')
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ q: 'edgerunner' })
  })

  it('setEntryQuery(null) 移除 query.q', () => {
    mockState.route.query = { q: 'edge' }
    const { setEntryQuery } = useSubcultureLibrary()
    setEntryQuery(null)
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query.q).toBeUndefined()
  })
})

describe('useSubcultureLibrary — packageQuery (D3, ?package_q=)', () => {
  it('从 ?package_q=玄黄 初始化', () => {
    mockState.route.query = { package_q: '玄黄' }
    const { packageQuery } = useSubcultureLibrary()
    expect(packageQuery.value).toBe('玄黄')
  })

  it('无 query 时 packageQuery 为 null', () => {
    mockState.route.query = {}
    const { packageQuery } = useSubcultureLibrary()
    expect(packageQuery.value).toBeNull()
  })

  it('setPackageQuery 后 router.replace 更新 query.package_q', () => {
    mockState.route.query = {}
    const { setPackageQuery } = useSubcultureLibrary()
    setPackageQuery('玄黄')
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({ package_q: '玄黄' })
  })

  it('setPackageQuery(null) 移除 query.package_q', () => {
    mockState.route.query = { package_q: '玄黄' }
    const { setPackageQuery } = useSubcultureLibrary()
    setPackageQuery(null)
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query.package_q).toBeUndefined()
  })
})

describe('useSubcultureLibrary — 新旧 query key 共存 (D3 + D8)', () => {
  it('新旧 key 同时存在时各 computed 独立读取', () => {
    mockState.route.query = {
      package: 'pkg-001',
      entry: 'item-abc',
      tab: 'diff',
      source_doc_file: 'glossary.md',
      type: 'meme',
      view: 'diff',
      q: 'edge',
      package_q: '玄黄',
    }
    const s = useSubcultureLibrary()
    expect(s.selectedPackageId.value).toBe('pkg-001')
    expect(s.selectedEntryId.value).toBe('item-abc')
    expect(s.selectedTab.value).toBe('diff')
    expect(s.sourceDocFileFilter.value).toBe('glossary.md')
    expect(s.selectedType.value).toBe('meme')
    expect(s.viewMode.value).toBe('diff')
    expect(s.entryQuery.value).toBe('edge')
    expect(s.packageQuery.value).toBe('玄黄')
  })

  it('setType 时保留旧 key（package/entry/tab/source_doc_file）', () => {
    mockState.route.query = { package: 'pkg-001', entry: 'item-abc', tab: 'list' }
    const { setType } = useSubcultureLibrary()
    setType('meme')
    const arg = mockState.router.replace.mock.calls[0][0]
    expect(arg.query).toMatchObject({
      package: 'pkg-001',
      entry: 'item-abc',
      tab: 'list',
      type: 'meme',
    })
  })
})
