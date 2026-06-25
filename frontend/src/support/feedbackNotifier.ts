/**
 * 反馈通知器：基于 Naive UI 的错误通知展示
 *
 * 功能：
 * - API 错误自动弹出 notification
 * - 相同接口+状态码在去重窗口内只提示一次
 * - 并发失败聚合为一条通知
 * - 支持一键复制诊断信息
 */
import { h, type App } from 'vue'
import { createDiscreteApi } from 'naive-ui'
import { normalizeApiError, type NormalizedApiError } from '../api/error'
import {
  recordIncident,
  buildFeedbackBundle,
  serializeBundleToText,
} from './feedback'

const { notification } = createDiscreteApi(['notification'])

/** 去重窗口（毫秒） */
const DEDUP_WINDOW_MS = 3000
/** 去重键 → 最近展示时间 */
const recentShown = new Map<string, number>()

/** 生成去重键 */
function dedupKey(method: string, url: string, status: number | string): string {
  return `${method}:${url}:${status}`
}

/** 判断是否在去重窗口内 */
function isRecentlyShown(key: string): boolean {
  const now = Date.now()
  const last = recentShown.get(key)
  if (last && now - last < DEDUP_WINDOW_MS) {
    return true
  }
  recentShown.set(key, now)
  // 清理过期条目（防止内存泄漏）
  if (recentShown.size > 50) {
    for (const [k, t] of recentShown) {
      if (now - t > DEDUP_WINDOW_MS) recentShown.delete(k)
    }
  }
  return false
}

/** 复制诊断包到剪贴板 */
async function copyDiagnosticBundle(): Promise<void> {
  const bundle = buildFeedbackBundle()
  const text = serializeBundleToText(bundle)
  try {
    await navigator.clipboard.writeText(text)
  } catch {
    // 剪贴板不可用时静默失败（Tauri 环境可能受限）
  }
}

/**
 * 上报 API 错误并展示通知
 * @param error 原始错误对象
 * @param options 可选配置
 */
export function reportApiError(
  error: unknown,
  options: { silent?: boolean; method?: string; url?: string } = {},
): NormalizedApiError {
  const normalized = normalizeApiError(error)
  const method = (options.method ?? '?').toUpperCase()
  const url = options.url ?? 'unknown'

  // 记录事故
  recordIncident({
    level: normalized.isNetworkError || normalized.status >= 500 ? 'error' : 'warning',
    source: 'api',
    method,
    url,
    status: normalized.status || undefined,
    code: normalized.code,
    message: normalized.message,
    stack: error instanceof Error ? error.stack : undefined,
  })

  // 静默模式：只记录不通知
  if (options.silent) return normalized

  // 去重
  const key = dedupKey(method, url, normalized.status || normalized.code)
  if (isRecentlyShown(key)) return normalized

  // 展示通知
  const isError = normalized.isNetworkError || normalized.status >= 500
  notification[isError ? 'error' : 'warning']({
    title: isError ? '请求失败' : '操作未完成',
    content: `${method} ${url}\n${normalized.message}`,
    meta: normalized.status ? `HTTP ${normalized.status}` : normalized.code,
    duration: 5000,
    keepAliveOnHover: true,
    action: () => h('span', { style: { cursor: 'pointer', textDecoration: 'underline' }, onClick: copyDiagnosticBundle }, '复制诊断'),
  })

  return normalized
}

/**
 * 上报 Vue 运行时错误
 */
export function reportVueError(error: unknown, info: string): void {
  const message = error instanceof Error ? error.message : String(error)
  recordIncident({
    level: 'error',
    source: 'vue',
    message: `${message}\n组件信息: ${info}`,
    stack: error instanceof Error ? error.stack : undefined,
  })

  notification.error({
    title: '界面运行异常',
    content: message,
    duration: 5000,
    keepAliveOnHover: true,
  })
}

/**
 * 上报未处理的 Promise 拒绝
 */
export function reportUnhandledRejection(reason: unknown): void {
  const message = reason instanceof Error ? reason.message : String(reason)
  recordIncident({
    level: 'error',
    source: 'unhandledrejection',
    message,
    stack: reason instanceof Error ? reason.stack : undefined,
  })

  notification.error({
    title: '未处理的异步错误',
    content: message,
    duration: 5000,
    keepAliveOnHover: true,
  })
}

/**
 * 安装全局错误捕获（Vue errorHandler + unhandledrejection）
 * 必须在 app.mount 前调用。
 */
export function installGlobalErrorCapture(app: App): void {
  app.config.errorHandler = (err, _instance, info) => {
    reportVueError(err, info)
  }

  window.addEventListener('unhandledrejection', (event) => {
    reportUnhandledRejection(event.reason)
  })
}
