/**
 * feedback.ts 纯函数单元测试
 * 覆盖: recordIncident, buildFeedbackBundle, serializeBundleToText, peekRecentIncidents
 */
import { describe, it, expect } from 'vitest'
import {
  recordIncident,
  buildFeedbackBundle,
  serializeBundleToText,
  peekRecentIncidents,
} from '../support/feedback'

describe('recordIncident', () => {
  it('应返回带时间戳的事故记录', () => {
    const inc = recordIncident({
      level: 'error',
      source: 'api',
      method: 'GET',
      url: '/api/test',
      status: 500,
      code: 'INTERNAL_ERROR',
      message: '服务端错误',
    })

    expect(inc.timestamp).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/)
    expect(inc.level).toBe('error')
    expect(inc.source).toBe('api')
    expect(inc.message).toBe('服务端错误')
  })

  it('应填充默认字段', () => {
    const inc = recordIncident({
      level: 'info',
      source: 'manual',
      message: 'test',
    })

    expect(inc.method).toBeUndefined()
    expect(inc.url).toBeUndefined()
    expect(inc.status).toBeUndefined()
  })
})

describe('环形缓冲淘汰', () => {
  it('第 21 条事故应淘汰最早一条（容≥20）', () => {
    // 先填满 20 条
    for (let i = 0; i < 20; i++) {
      recordIncident({
        level: 'info',
        source: 'api',
        message: `incident-${i}`,
      })
    }
    const firstId = peekRecentIncidents()[0].message

    // 写入第 21 条
    recordIncident({
      level: 'error',
      source: 'vue',
      message: 'incident-20',
    })

    const all = peekRecentIncidents()
    expect(all.length).toBe(20)
    // 最早一条被淘汰
    expect(all[0].message).not.toBe(firstId)
    // 最新一条在末尾
    expect(all[19].message).toBe('incident-20')
  })
})

describe('peekRecentIncidents', () => {
  it('应返回只读副本（修改不影响原始数据）', () => {
    const copy = peekRecentIncidents()
    const lenBefore = copy.length
    copy.push({} as any)
    expect(peekRecentIncidents().length).toBe(lenBefore)
  })
})

describe('buildFeedbackBundle', () => {
  it('应返回完整诊断包结构', () => {
    // 清空后添加已知事故
    for (let i = 0; i < 5; i++) {
      recordIncident({
        level: 'error',
        source: 'api',
        message: `test-${i}`,
        status: 500,
      })
    }

    const bundle = buildFeedbackBundle()
    expect(bundle.app).toBe('ShuXia')
    expect(bundle.version).toBe('0.2.0')
    expect(bundle.generated_at).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/)
    expect(bundle.incident_count).toBeGreaterThanOrEqual(5)
    expect(Array.isArray(bundle.incidents)).toBe(true)
    expect(bundle.incidents.length).toBeGreaterThanOrEqual(5)
  })

  it('每个事故应包含必要字段', () => {
    const bundle = buildFeedbackBundle()
    for (const inc of bundle.incidents) {
      expect(inc.timestamp).toBeTruthy()
      expect(['error', 'warning', 'info']).toContain(inc.level)
      expect(inc.source).toBeTruthy()
      expect(inc.message).toBeTruthy()
    }
  })
})

describe('serializeBundleToText', () => {
  it('应生成与诊断包示例一致的文本格式', () => {
    const bundle = {
      app: 'ShuXia',
      version: '0.2.0',
      generated_at: '2026-06-24T00:00:00.000Z',
      incident_count: 1,
      incidents: [{
        timestamp: '2026-06-24T00:00:00.000Z',
        level: 'warning' as const,
        source: 'api',
        method: 'DELETE',
        url: '/writing/novels/test-id',
        status: 405,
        code: 'HTTP_405',
        message: 'Method Not Allowed',
        stack: 'Error: test\n    at test.ts:1',
      }],
    }

    const text = serializeBundleToText(bundle)

    expect(text).toContain('# ShuXia v0.2.0 诊断包')
    expect(text).toContain('生成时间: 2026-06-24T00:00:00.000Z')
    expect(text).toContain('事故数: 1')
    expect(text).toContain('## [WARNING]')
    expect(text).toContain('— api')
    expect(text).toContain('请求: DELETE /writing/novels/test-id')
    expect(text).toContain('状态码: 405')
    expect(text).toContain('错误码: HTTP_405')
    expect(text).toContain('消息: Method Not Allowed')
    expect(text).toContain('堆栈:')
    expect(text).toContain('Error: test')
  })

  it('无堆栈的事故不输出堆栈行', () => {
    const bundle = {
      app: 'ShuXia',
      version: '0.2.0',
      generated_at: '2026-06-24T00:00:00.000Z',
      incident_count: 1,
      incidents: [{
        timestamp: '2026-06-24T00:00:00.000Z',
        level: 'info' as const,
        source: 'manual',
        message: '无堆栈消息',
      }],
    }

    const text = serializeBundleToText(bundle)
    expect(text).not.toContain('堆栈:')
  })
})
