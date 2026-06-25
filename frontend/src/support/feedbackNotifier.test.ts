/**
 * feedbackNotifier.ts 单元测试
 * 覆盖: reportApiError / reportVueError / reportUnhandledRejection / 去重
 *
 * 依赖 mock: naive-ui createDiscreteApi → notification
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'

// ---- mock naive-ui（vi.mock 会提升，需要用 vi.hoisted 绑定引用） ----
const { mockNotification } = vi.hoisted(() => {
  return {
    mockNotification: {
      error: vi.fn(),
      warning: vi.fn(),
      info: vi.fn(),
    },
  }
})

vi.mock('naive-ui', () => ({
  createDiscreteApi: () => ({ notification: mockNotification }),
}))

beforeEach(() => {
  vi.clearAllMocks()
})

import { reportApiError, reportVueError, reportUnhandledRejection } from '../support/feedbackNotifier'

describe('reportApiError', () => {
  it('5xx 错误 → notification.error', () => {
    const err = makeAxiosError(500, { code: 'INTERNAL_ERROR', message: '内部故障' })

    reportApiError(err, { method: 'GET', url: '/api/test' })

    expect(mockNotification.error).toHaveBeenCalledTimes(1)
    expect(mockNotification.warning).not.toHaveBeenCalled()

    const call = mockNotification.error.mock.calls[0][0]
    expect(call.title).toBe('请求失败')
    expect(call.content).toContain('GET /api/test')
    expect(call.content).toContain('内部故障')
    expect(call.meta).toBe('HTTP 500')
    expect(call.duration).toBe(5000)
  })

  it('4xx 错误 → notification.warning', () => {
    const err = makeAxiosError(404, { code: 'NOT_FOUND', message: '包不存在' })

    reportApiError(err, { method: 'DELETE', url: '/api/packages/123' })

    expect(mockNotification.warning).toHaveBeenCalledTimes(1)
    expect(mockNotification.error).not.toHaveBeenCalled()

    const call = mockNotification.warning.mock.calls[0][0]
    expect(call.title).toBe('操作未完成')
    expect(call.content).toContain('DELETE /api/packages/123')
  })

  it('silent: true → 不弹通知', () => {
    const err = makeAxiosError(500, { code: 'INTERNAL_ERROR', message: 'err' })

    reportApiError(err, { silent: true, method: 'GET', url: '/api/test' })

    expect(mockNotification.error).not.toHaveBeenCalled()
    expect(mockNotification.warning).not.toHaveBeenCalled()
  })

  it('去重：相同 key 3 秒内只弹一次', () => {
    const err = makeAxiosError(404, { code: 'NOT_FOUND', message: '不存在' })

    reportApiError(err, { method: 'GET', url: '/api/same' })
    reportApiError(err, { method: 'GET', url: '/api/same' })

    expect(mockNotification.warning).toHaveBeenCalledTimes(1)
  })

  it('去重：不同 url → 各弹一次', () => {
    reportApiError(makeAxiosError(500, { message: 'a' }), { method: 'GET', url: '/api/a' })
    reportApiError(makeAxiosError(500, { message: 'b' }), { method: 'GET', url: '/api/b' })

    expect(mockNotification.error).toHaveBeenCalledTimes(2)
  })
})

describe('reportVueError', () => {
  it('应弹出"界面运行异常"通知', () => {
    reportVueError(new Error('组件渲染失败'), 'at HomeView')

    expect(mockNotification.error).toHaveBeenCalledTimes(1)
    const call = mockNotification.error.mock.calls[0][0]
    expect(call.title).toBe('界面运行异常')
    expect(call.content).toContain('组件渲染失败')
  })
})

describe('reportUnhandledRejection', () => {
  it('应弹出"未处理的异步错误"通知', () => {
    reportUnhandledRejection(new Error('async boom'))

    expect(mockNotification.error).toHaveBeenCalledTimes(1)
    const call = mockNotification.error.mock.calls[0][0]
    expect(call.title).toBe('未处理的异步错误')
    expect(call.content).toContain('async boom')
  })

  it('非 Error reason → 转为字符串', () => {
    reportUnhandledRejection('字符串拒绝')
    const call = mockNotification.error.mock.calls[0][0]
    expect(call.content).toContain('字符串拒绝')
  })
})

// ---- helpers ----

function makeAxiosError(status: number, data: Record<string, unknown>) {
  const err = new Error(data.message as string) as any
  err.isAxiosError = true
  err.config = { url: '/api/test', method: 'GET' }
  err.response = { status, data }
  return err
}
