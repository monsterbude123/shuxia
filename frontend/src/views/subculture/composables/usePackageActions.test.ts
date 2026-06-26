/**
 * views/subculture/composables/usePackageActions.ts 单元测试 (D2 — 包操作统一入口)
 *
 * 验证：
 *  - reparse: 调用 POST /packages/{id}/reparse + states.reparse 状态机
 *  - validate: 调用 POST /packages/{id}/validate + states.validate 状态机
 *  - extractToLibrary: 调用 extractFromPackage + router.push 到库
 *  - exportPackage: 调用 GET /packages/{id}/export (blob)
 *  - deletePackage: 返回 { confirm, cancel } 二次确认 hook
 *  - syncToNovel: 调用 POST /packages/{id}/sync-to-novel/{novelId}
 *  - viewGraph: 调用 router.push 到 graph 页
 *  - packageId 为 null 时所有操作 disabled
 *
 * 关联 spec: L4-215 scenario "触发重新解析" / "触发删除包" / "重新解析中禁用" / "提取到库已提取"
 * 关联决策: design.md D2
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { ref, nextTick } from 'vue'

// ── mocks ──
const mockState = vi.hoisted(() => ({
  router: { push: vi.fn(), replace: vi.fn() },
  message: { success: vi.fn(), error: vi.fn(), info: vi.fn() },
  api: {
    post: vi.fn(),
    get: vi.fn(),
    delete: vi.fn(),
  },
  extractFromPackage: vi.fn(),
  store: { deletePackage: vi.fn() },
}))

vi.mock('vue-router', () => ({
  useRouter: () => mockState.router,
}))

vi.mock('naive-ui', () => ({
  useMessage: () => mockState.message,
}))

vi.mock('../../../api/client', () => ({
  default: mockState.api,
}))

vi.mock('../../../api/subcultureLibrary', () => ({
  extractFromPackage: mockState.extractFromPackage,
}))

vi.mock('../../../stores/packages', () => ({
  usePackagesStore: () => mockState.store,
}))

import { usePackageActions } from './usePackageActions'

beforeEach(() => {
  mockState.router.push.mockReset()
  mockState.router.replace.mockReset()
  mockState.message.success.mockReset()
  mockState.message.error.mockReset()
  mockState.message.info.mockReset()
  mockState.api.post.mockReset()
  mockState.api.get.mockReset()
  mockState.api.delete.mockReset()
  mockState.extractFromPackage.mockReset()
  mockState.store.deletePackage.mockReset()
})

describe('usePackageActions — reparse (D2, L4-215 "触发重新解析")', () => {
  it('调用 POST /packages/{id}/reparse + 成功 toast', async () => {
    mockState.api.post.mockResolvedValue({ data: { reclassified: 3, deleted_items: 1, created_items: 1 } })
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    expect(actions.states.reparse).toBe('idle')
    const p = actions.reparse()
    expect(actions.states.reparse).toBe('loading')
    await p

    expect(mockState.api.post).toHaveBeenCalledWith('/packages/pkg-001/reparse')
    expect(mockState.message.success).toHaveBeenCalled()
    expect(actions.states.reparse).toBe('idle')
  })

  it('失败时 states.reparse 回到 idle + error toast', async () => {
    mockState.api.post.mockRejectedValue({ response: { data: { detail: '失败' } } })
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    await actions.reparse()
    expect(actions.states.reparse).toBe('idle')
    expect(mockState.message.error).toHaveBeenCalled()
  })

  it('packageId 为 null 时 reparse 状态为 disabled 且不调用 API', async () => {
    const pkgId = ref<string | null>(null)
    const actions = usePackageActions(pkgId)
    expect(actions.states.reparse).toBe('disabled')

    await actions.reparse()
    expect(mockState.api.post).not.toHaveBeenCalled()
  })
})

describe('usePackageActions — validate (D2, L4-215 "触发验证")', () => {
  it('调用 POST /packages/{id}/validate + 返回 report', async () => {
    const report = { total_score: 80, dimensions: {}, term_violations: [] }
    mockState.api.post.mockResolvedValue({ data: { report } })
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    const result = await actions.validate()
    expect(mockState.api.post).toHaveBeenCalledWith('/packages/pkg-001/validate')
    expect(result).toEqual(report)
    expect(actions.states.validate).toBe('idle')
  })

  it('validate 中 states.validate = loading', async () => {
    let resolvePost: (v: any) => void = () => {}
    mockState.api.post.mockReturnValue(new Promise(r => { resolvePost = r }))
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    const p = actions.validate()
    expect(actions.states.validate).toBe('loading')
    resolvePost({ data: { report: {} } })
    await p
    expect(actions.states.validate).toBe('idle')
  })
})

describe('usePackageActions — extractToLibrary (D2, D7 兜底入口)', () => {
  it('调用 extractFromPackage + 跳库 + 成功 toast', async () => {
    mockState.extractFromPackage.mockResolvedValue({ data: { count: 5 } })
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    await actions.extractToLibrary()
    expect(mockState.extractFromPackage).toHaveBeenCalledWith({ package_id: 'pkg-001' })
    expect(mockState.message.success).toHaveBeenCalledWith(expect.stringContaining('5'))
    expect(mockState.router.push).toHaveBeenCalledWith('/subculture-library?package=pkg-001')
  })

  it('created_count=0 幂等场景仍跳库 + info toast', async () => {
    mockState.extractFromPackage.mockResolvedValue({ data: { count: 0 } })
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    await actions.extractToLibrary()
    expect(mockState.message.info).toHaveBeenCalled()
    expect(mockState.router.push).toHaveBeenCalledWith('/subculture-library?package=pkg-001')
  })

  it('失败时不跳转 + error toast', async () => {
    mockState.extractFromPackage.mockRejectedValue({ response: { data: { detail: '提取失败' } } })
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    await actions.extractToLibrary()
    expect(mockState.router.push).not.toHaveBeenCalled()
    expect(mockState.message.error).toHaveBeenCalledWith(expect.stringContaining('提取失败'))
    expect(actions.states.extract).toBe('idle')
  })
})

describe('usePackageActions — exportPackage (D2, L4-215 "触发导出")', () => {
  it('调用 GET /packages/{id}/export (blob) + 触发下载', async () => {
    const blob = new Blob(['x'], { type: 'application/zip' })
    mockState.api.get.mockResolvedValue({ data: blob })
    const createObjectURL = vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:url')
    const revokeObjectURL = vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {})
    // node 环境无 document，stub 一个 anchor 元素
    const fakeAnchor = { href: '', download: '', click: vi.fn() }
    vi.stubGlobal('document', {
      createElement: vi.fn(() => fakeAnchor),
    })
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    await actions.exportPackage()
    expect(mockState.api.get).toHaveBeenCalledWith('/packages/pkg-001/export', { responseType: 'blob' })
    expect(createObjectURL).toHaveBeenCalled()
    expect(fakeAnchor.click).toHaveBeenCalled()
    expect(revokeObjectURL).toHaveBeenCalled()
    expect(actions.states.export).toBe('idle')
    createObjectURL.mockRestore()
    revokeObjectURL.mockRestore()
    vi.unstubAllGlobals()
  })
})

describe('usePackageActions — deletePackage 二次确认 (D2, L4-215 "点击删除弹确认框")', () => {
  it('deletePackage() 返回 { confirm, cancel } 且打开确认弹窗', () => {
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    const handle = actions.deletePackage()
    expect(typeof handle.confirm).toBe('function')
    expect(typeof handle.cancel).toBe('function')
    expect(actions.states.deleteConfirmOpen).toBe(true)
  })

  it('confirm() 调用 store.deletePackage + 跳转 + 关闭弹窗', async () => {
    mockState.store.deletePackage.mockResolvedValue(undefined)
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    const handle = actions.deletePackage()
    await handle.confirm()
    expect(mockState.store.deletePackage).toHaveBeenCalledWith('pkg-001')
    expect(mockState.router.push).toHaveBeenCalledWith('/')
    expect(actions.states.deleteConfirmOpen).toBe(false)
  })

  it('cancel() 仅关闭弹窗，不调 DELETE', () => {
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    const handle = actions.deletePackage()
    handle.cancel()
    expect(actions.states.deleteConfirmOpen).toBe(false)
    expect(mockState.store.deletePackage).not.toHaveBeenCalled()
  })
})

describe('usePackageActions — syncToNovel (D2, L4-215 "触发同步到 Novel")', () => {
  it('调用 POST /packages/{id}/sync-to-novel/{novelId} + 成功 toast', async () => {
    mockState.api.post.mockResolvedValue({ data: { package_name: '玄黄界' } })
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)

    await actions.syncToNovel('novel-1')
    expect(mockState.api.post).toHaveBeenCalledWith('/packages/pkg-001/sync-to-novel/novel-1')
    expect(mockState.message.success).toHaveBeenCalled()
    expect(actions.states.syncNovel).toBe('idle')
  })
})

describe('usePackageActions — viewGraph (D2, L4-215 "触发依赖图")', () => {
  it('router.push 到 /packages/{id}/graph', () => {
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)
    actions.viewGraph()
    expect(mockState.router.push).toHaveBeenCalledWith('/packages/pkg-001/graph')
  })
})

describe('usePackageActions — packageId 响应式 (D2)', () => {
  it('packageId 从 null 变为有效值时 states 从 disabled 变为 idle', async () => {
    const pkgId = ref<string | null>(null)
    const actions = usePackageActions(pkgId)
    expect(actions.states.reparse).toBe('disabled')

    pkgId.value = 'pkg-002'
    await nextTick()
    expect(actions.states.reparse).toBe('idle')
  })
})

describe('usePackageActions — states 结构 (D2)', () => {
  it('states 含 7 个 action 字段 + deleteConfirmOpen', () => {
    const pkgId = ref<string | null>('pkg-001')
    const actions = usePackageActions(pkgId)
    expect(actions.states).toHaveProperty('reparse')
    expect(actions.states).toHaveProperty('validate')
    expect(actions.states).toHaveProperty('extract')
    expect(actions.states).toHaveProperty('export')
    expect(actions.states).toHaveProperty('delete')
    expect(actions.states).toHaveProperty('syncNovel')
    expect(actions.states).toHaveProperty('viewGraph')
    expect(actions.states).toHaveProperty('deleteConfirmOpen')
  })
})
