/** 设置域 API — 索引状态等（spec §4.3-L）

后端路由：/api/settings（client.ts baseURL 已含 /api）
注意：spec 文本写作 /api/v1/settings/index/status，但后端实际前缀为 /api/settings，
以实际后端路由为准。
 */
import api from './client'
import type { AxiosResponse } from 'axios'

// ── 索引状态 ──

export interface IndexStatusPackage {
  total: number
  indexed: number
}

export interface IndexStatusUnindexedPkg {
  package_id: string
  total: number
  indexed: number
  missing: number
}

export interface IndexStatus {
  total_documents: number
  indexed_documents: number
  coverage: number
  last_indexed: string | null
  packages: Record<string, IndexStatusPackage>
  unindexed: IndexStatusUnindexedPkg[]
}

/** 获取索引状态（基于 ChromaDB 真实覆盖率） */
export function getIndexStatus(): Promise<AxiosResponse<IndexStatus>> {
  return api.get('/settings/index/status')
}
