/**
 * api/health.ts 单元测试 (F02 — 版本号动态读取)
 *
 * 验证：
 *  - getHealth() 调用 GET /health
 *  - 返回 { status, version } 结构
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'

// ── mock axios client ──
const { apiMock } = vi.hoisted(() => ({
  apiMock: {
    get: vi.fn(),
  },
}))

vi.mock('./client', () => ({ default: apiMock }))

import { getHealth, type HealthResponse } from './health'

beforeEach(() => {
  apiMock.get.mockReset()
})

describe('health API (F02)', () => {
  it('GET /health 返回 { status, version }', async () => {
    apiMock.get.mockResolvedValueOnce({
      data: { status: 'ok', version: '0.5.0' },
    })

    const res = await getHealth()

    expect(apiMock.get).toHaveBeenCalledWith('/health')
    expect(res.data.status).toBe('ok')
    expect(res.data.version).toBe('0.5.0')
  })

  it('类型上为 HealthResponse（编译期保障，运行期仅校验字段存在）', async () => {
    apiMock.get.mockResolvedValueOnce({
      data: { status: 'ok', version: '0.5.0' },
    })
    const res = await getHealth()
    const _typed: HealthResponse = res.data
    expect(_typed).toBeDefined()
    expect(typeof _typed.version).toBe('string')
  })
})
