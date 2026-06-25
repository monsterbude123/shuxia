/**
 * 反馈事故数据结构与诊断包
 *
 * 用于在用户遇到错误时，收集上下文信息生成可复制的诊断文本。
 */

/** 反馈事故类型 */
export type FeedbackLevel = 'error' | 'warning' | 'info'

/** 单条反馈事故 */
export interface FeedbackIncident {
  /** ISO 时间戳 */
  timestamp: string
  /** 事故级别 */
  level: FeedbackLevel
  /** 来源：api / vue / unhandledrejection / manual */
  source: string
  /** HTTP 方法（API 错误时） */
  method?: string
  /** 请求 URL（API 错误时） */
  url?: string
  /** HTTP 状态码 */
  status?: number
  /** 错误码 */
  code?: string
  /** 用户可读消息 */
  message: string
  /** 原始错误堆栈（如有） */
  stack?: string
}

/** 诊断包：包含应用版本、时间、近期事故列表 */
export interface FeedbackBundle {
  app: string
  version: string
  generated_at: string
  incident_count: number
  incidents: FeedbackIncident[]
}

const APP_NAME = 'ShuXia'
const APP_VERSION = '0.2.0'

/** 近期事故环形缓冲（最多 20 条） */
const recentIncidents: FeedbackIncident[] = []
const MAX_INCIDENTS = 20

/** 记录一条事故 */
export function recordIncident(incident: Omit<FeedbackIncident, 'timestamp'>): FeedbackIncident {
  const full: FeedbackIncident = {
    timestamp: new Date().toISOString(),
    ...incident,
  }
  recentIncidents.push(full)
  if (recentIncidents.length > MAX_INCIDENTS) {
    recentIncidents.shift()
  }
  return full
}

/** 查看近期事故（只读副本） */
export function peekRecentIncidents(): FeedbackIncident[] {
  return [...recentIncidents]
}

/** 生成诊断包 */
export function buildFeedbackBundle(): FeedbackBundle {
  return {
    app: APP_NAME,
    version: APP_VERSION,
    generated_at: new Date().toISOString(),
    incident_count: recentIncidents.length,
    incidents: [...recentIncidents],
  }
}

/** 将诊断包序列化为纯文本（便于复制到 issue） */
export function serializeBundleToText(bundle: FeedbackBundle): string {
  const lines: string[] = [
    `# ${bundle.app} v${bundle.version} 诊断包`,
    `生成时间: ${bundle.generated_at}`,
    `事故数: ${bundle.incident_count}`,
    '',
  ]
  for (const inc of bundle.incidents) {
    lines.push(`## [${inc.level.toUpperCase()}] ${inc.timestamp} — ${inc.source}`)
    if (inc.method || inc.url) {
      lines.push(`请求: ${inc.method ?? '?'} ${inc.url ?? '?'}`)
    }
    if (inc.status) lines.push(`状态码: ${inc.status}`)
    if (inc.code) lines.push(`错误码: ${inc.code}`)
    lines.push(`消息: ${inc.message}`)
    if (inc.stack) {
      lines.push('堆栈:')
      lines.push(inc.stack)
    }
    lines.push('')
  }
  return lines.join('\n')
}
