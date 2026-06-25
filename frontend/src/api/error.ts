/**
 * API 错误解析与用户可读摘要生成
 *
 * 统一从 axios 错误对象中提取可读信息，识别超时/网络/HTTP 错误。
 * 后端统一错误体: { success: false, message, code, details?, detail? }
 */

/** 后端统一错误响应体 */
export interface ApiErrorBody {
  success?: false
  message?: string
  code?: string
  details?: unknown
  /** 兼容旧客户端字段 */
  detail?: string | Array<{ msg?: string; message?: string }>
}

/** 标准化的 API 错误 */
export interface NormalizedApiError {
  /** HTTP 状态码，网络错误时为 0 */
  status: number
  /** 机器可读错误码 */
  code: string
  /** 用户可读消息 */
  message: string
  /** 原始错误对象，用于调试 */
  raw: unknown
  /** 是否为网络层错误（无法连接） */
  isNetworkError: boolean
  /** 是否为超时 */
  isTimeout: boolean
}

/** 判断是否为 axios 错误（带 response/config） */
function isAxiosError(e: unknown): e is {
  response?: { status?: number; data?: ApiErrorBody }
  config?: { url?: string; method?: string }
  code?: string
  message?: string
} {
  return typeof e === 'object' && e !== null && 'config' in e
}

/** 从后端 details 数组中提取字段级错误文本 */
function formatDetails(details: unknown): string | null {
  if (!Array.isArray(details) || details.length === 0) return null
  const parts = details
    .map((d) => {
      if (typeof d === 'object' && d !== null) {
        const field = (d as { field?: string }).field
        const msg = (d as { message?: string }).message ?? (d as { msg?: string }).msg
        return field ? `${field}: ${msg ?? '无效'}` : msg
      }
      return String(d)
    })
    .filter(Boolean)
  return parts.length > 0 ? parts.join('; ') : null
}

/**
 * 将任意错误归一化为 NormalizedApiError
 */
export function normalizeApiError(e: unknown): NormalizedApiError {
  // 非 axios 错误（如原生 Error）
  if (!isAxiosError(e)) {
    const message = e instanceof Error ? e.message : '未知错误'
    return {
      status: 0,
      code: 'UNKNOWN',
      message,
      raw: e,
      isNetworkError: false,
      isTimeout: false,
    }
  }

  const status = e.response?.status ?? 0
  const body = e.response?.data ?? {}

  // 超时
  if (e.code === 'ECONNABORTED' || /timeout/i.test(e.message ?? '')) {
    return {
      status,
      code: 'TIMEOUT',
      message: '请求超时，请稍后重试',
      raw: e,
      isNetworkError: false,
      isTimeout: true,
    }
  }

  // 网络错误（无法连接）
  if (e.code === 'ERR_NETWORK' || status === 0) {
    return {
      status: 0,
      code: 'NETWORK_ERROR',
      message: '无法连接后端服务，请确认后端已启动',
      raw: e,
      isNetworkError: true,
      isTimeout: false,
    }
  }

  // HTTP 错误：优先取后端统一错误体的 message
  const message =
    body.message ??
    (typeof body.detail === 'string' ? body.detail : null) ??
    formatDetails(body.details) ??
    (Array.isArray(body.detail) ? formatDetails(body.detail) : null) ??
    `服务器错误 (${status})`

  return {
    status,
    code: body.code ?? `HTTP_${status}`,
    message,
    raw: e,
    isNetworkError: false,
    isTimeout: false,
  }
}

/**
 * 快速获取用户可读消息（不关心其他字段时使用）
 */

/** 获取后端返回的原始错误体（含 details 数组） */
export function getApiErrorBody(e: unknown): ApiErrorBody | null {
  if (!isAxiosError(e)) return null
  return (e.response?.data as ApiErrorBody) ?? null
}

/** 从后端错误响应中提取 details 数组（字段级错误详情） */
export function getApiErrorDetails(e: unknown): Array<Record<string, unknown>> | null {
  const body = getApiErrorBody(e)
  if (!body) return null
  const details = body.details ?? body.detail
  if (Array.isArray(details) && details.length > 0) return details as Array<Record<string, unknown>>
  return null
}

export function getApiErrorMessage(e: unknown): string {
  return normalizeApiError(e).message
}
