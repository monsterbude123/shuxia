/**
 * api/error.ts 纯函数单元测试
 * 覆盖: normalizeApiError 三类归一化（网络错误/超时/HTTP 错误）
 */
import { describe, it, expect } from 'vitest'
import { normalizeApiError } from '../api/error'

describe('normalizeApiError — 网络错误', () => {
  it('ERR_NETWORK → NETWORK_ERROR', () => {
    const err = makeAxiosError({
      code: 'ERR_NETWORK',
      response: undefined,
    })
    const result = normalizeApiError(err)
    expect(result.status).toBe(0)
    expect(result.code).toBe('NETWORK_ERROR')
    expect(result.message).toBe('无法连接后端服务，请确认后端已启动')
    expect(result.isNetworkError).toBe(true)
    expect(result.isTimeout).toBe(false)
  })

  it('response status === 0 → NETWORK_ERROR', () => {
    const err = makeAxiosError({
      code: 'ERR_BAD_REQUEST',
      response: { status: 0, data: {} },
    })
    const result = normalizeApiError(err)
    expect(result.code).toBe('NETWORK_ERROR')
    expect(result.isNetworkError).toBe(true)
  })
})

describe('normalizeApiError — 超时', () => {
  it('ECONNABORTED → TIMEOUT', () => {
    const err = makeAxiosError({
      code: 'ECONNABORTED',
      message: 'timeout of 30000ms exceeded',
      response: undefined,
    })
    const result = normalizeApiError(err)
    expect(result.status).toBe(0)
    expect(result.code).toBe('TIMEOUT')
    expect(result.message).toBe('请求超时，请稍后重试')
    expect(result.isNetworkError).toBe(false)
    expect(result.isTimeout).toBe(true)
  })

  it('消息含 timeout → TIMEOUT（非 ECONNABORTED 码）', () => {
    const err = makeAxiosError({
      code: 'ERR_CANCELED',
      message: 'timeout',
      response: undefined,
    })
    const result = normalizeApiError(err)
    expect(result.code).toBe('TIMEOUT')
    expect(result.isTimeout).toBe(true)
  })
})

describe('normalizeApiError — HTTP 错误', () => {
  it('有后端 body.code → 使用后端错误码', () => {
    const err = makeAxiosError({
      response: {
        status: 404,
        data: { success: false, code: 'NOT_FOUND', message: '包不存在' },
      },
    })
    const result = normalizeApiError(err)
    expect(result.status).toBe(404)
    expect(result.code).toBe('NOT_FOUND')
    expect(result.message).toBe('包不存在')
    expect(result.isNetworkError).toBe(false)
  })

  it('无 body.code → 使用 HTTP_{status} 作为 fallback', () => {
    const err = makeAxiosError({
      response: { status: 405, data: {} },
    })
    const result = normalizeApiError(err)
    expect(result.status).toBe(405)
    expect(result.code).toBe('HTTP_405')
  })

  it('body.detail 作为消息（字符串）', () => {
    const err = makeAxiosError({
      response: {
        status: 500,
        data: { detail: '内部错误详情' },
      },
    })
    const result = normalizeApiError(err)
    expect(result.message).toBe('内部错误详情')
  })

  it('无 body.message → 使用通用 fallback', () => {
    const err = makeAxiosError({
      response: { status: 500, data: {} },
    })
    const result = normalizeApiError(err)
    expect(result.message).toBe('服务器错误 (500)')
  })

  it('details 数组 → 拼接字段消息', () => {
    const err = makeAxiosError({
      response: {
        status: 422,
        data: {
          details: [
            { field: 'name', message: '名称不能为空' },
            { field: 'email', msg: '邮箱格式错误' },
          ],
        },
      },
    })
    const result = normalizeApiError(err)
    expect(result.message).toContain('name')
    expect(result.message).toContain('名称不能为空')
    expect(result.message).toContain('email')
    expect(result.message).toContain('邮箱格式错误')
  })
})

describe('normalizeApiError — 非 axios 错误', () => {
  it('原生 Error → UNKNOWN', () => {
    const result = normalizeApiError(new Error('原生错误'))
    expect(result.status).toBe(0)
    expect(result.code).toBe('UNKNOWN')
    expect(result.message).toBe('原生错误')
    expect(result.isNetworkError).toBe(false)
    expect(result.isTimeout).toBe(false)
  })

  it('非 Error 非 axios → UNKNOWN', () => {
    const result = normalizeApiError('字符串错误')
    expect(result.code).toBe('UNKNOWN')
    expect(result.message).toBe('未知错误')
  })
})

// ---- helpers ----

/** 构造最小 axios 错误对象 */
function makeAxiosError(overrides: {
  code?: string
  message?: string
  response?: { status?: number; data?: Record<string, unknown> }
}): { config: Record<string, unknown> } & typeof overrides {
  return {
    config: {},
    ...overrides,
  }
}
