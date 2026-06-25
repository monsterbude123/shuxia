/**
 * 健康检查 API — 获取后端状态与版本号 (F02)
 *
 * 后端路由：GET /api/health → { status: "ok", version: "0.5.0" }
 * client.ts baseURL 已含 /api，故此处用 '/health'。
 */
import api from './client'
import type { AxiosResponse } from 'axios'

export interface HealthResponse {
  status: string
  version: string
}

/** 获取后端健康状态与版本号 */
export function getHealth(): Promise<AxiosResponse<HealthResponse>> {
  return api.get<HealthResponse>('/health')
}
