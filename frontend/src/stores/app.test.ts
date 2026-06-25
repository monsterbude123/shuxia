/**
 * stores/app.ts 单元测试 (F02 — 版本号动态读取)
 *
 * 验证 useAppStore：
 *  - 初始 versionLabel 为 "v?"（未加载 fallback）
 *  - fetchVersion 成功 → versionLabel 为 "v{version}"
 *  - fetchVersion 失败 → versionLabel 保持 "v?"
 *  - 不重复 fetch（已加载时直接返回）
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

// ── mock api/health ──
const { getHealthMock } = vi.hoisted(() => ({
  getHealthMock: vi.fn(),
}))

vi.mock('../api/health', () => ({ getHealth: getHealthMock }))

import { useAppStore } from './app'

beforeEach(() => {
  setActivePinia(createPinia())
  getHealthMock.mockReset()
})

describe('useAppStore — 版本号 (F02)', () => {
  it('初始 versionLabel 为 "v?"（未加载 fallback）', () => {
    const store = useAppStore()
    expect(store.versionLabel).toBe('v?')
  })

  it('fetchVersion 成功时 versionLabel 为 "v{version}"', async () => {
    getHealthMock.mockResolvedValueOnce({
      data: { status: 'ok', version: '0.5.0' },
    })

    const store = useAppStore()
    await store.fetchVersion()

    expect(getHealthMock).toHaveBeenCalledTimes(1)
    expect(store.versionLabel).toBe('v0.5.0')
  })

  it('fetchVersion 失败时 versionLabel 保持 "v?"', async () => {
    getHealthMock.mockRejectedValueOnce(new Error('network down'))

    const store = useAppStore()
    await store.fetchVersion()

    expect(store.versionLabel).toBe('v?')
  })

  it('不重复 fetch（已加载时直接返回，不再次请求）', async () => {
    getHealthMock.mockResolvedValueOnce({
      data: { status: 'ok', version: '0.5.0' },
    })

    const store = useAppStore()
    await store.fetchVersion()
    await store.fetchVersion() // 第二次应跳过

    expect(getHealthMock).toHaveBeenCalledTimes(1)
  })

  it('fetchVersion(force=true) 强制重新拉取', async () => {
    getHealthMock.mockResolvedValueOnce({
      data: { status: 'ok', version: '0.5.0' },
    })
    getHealthMock.mockResolvedValueOnce({
      data: { status: 'ok', version: '0.6.0' },
    })

    const store = useAppStore()
    await store.fetchVersion()
    await store.fetchVersion(true)

    expect(getHealthMock).toHaveBeenCalledTimes(2)
    expect(store.versionLabel).toBe('v0.6.0')
  })
})
