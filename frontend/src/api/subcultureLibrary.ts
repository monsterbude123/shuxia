/** 亚文化库 API（spec §4.3-II, BE-INFRA-03/04）

后端路由：/api/v1/subculture-library（client.ts baseURL 已含 /api）
 */
import api from './client'
import type { AxiosResponse } from 'axios'

// ── 类型（与后端 subculture_library 表 + LibraryItemCreate/Update 对齐） ──

export type SubcultureType = 'terminology' | 'meme' | 'style' | 'reference' | 'preference'

export interface SubcultureLibraryItem {
  id: string
  type: SubcultureType
  name: string
  content: { entries: Array<{ key: string; value: string; tags?: string[]; examples?: string; source_doc_file?: string }> }
  tags: string[]
  source_package_id: string | null
  /**
   * 表级 source_doc_file（D2 双层存储）。
   * 历史条目为 null（D1 迁移留 NULL），前端"查看原文"按钮需 v-if 守卫。
   * P2 后端 API 已返回此字段。
   */
  source_doc_file?: string | null
  created_at: string
  updated_at: string
}

export interface SubcultureCreatePayload {
  type: SubcultureType
  name: string
  content?: Record<string, unknown>
  tags?: string[]
  source_package_id?: string | null
}

export type SubcultureUpdatePayload = Partial<SubcultureCreatePayload>

export interface ExtractRequest {
  package_id: string
}

// ── API ──

/** 列表（支持按 type 筛选） */
export function listSubcultureItems(type?: SubcultureType): Promise<AxiosResponse<{ items: SubcultureLibraryItem[]; total: number }>> {
  return api.get('/v1/subculture-library', { params: type ? { type } : undefined })
}

/** 创建 */
export function createSubcultureItem(payload: SubcultureCreatePayload): Promise<AxiosResponse<SubcultureLibraryItem>> {
  return api.post('/v1/subculture-library', payload)
}

/** 获取单个 */
export function getSubcultureItem(itemId: string): Promise<AxiosResponse<SubcultureLibraryItem>> {
  return api.get(`/v1/subculture-library/${itemId}`)
}

/** 更新 */
export function updateSubcultureItem(itemId: string, payload: SubcultureUpdatePayload): Promise<AxiosResponse<SubcultureLibraryItem>> {
  return api.put(`/v1/subculture-library/${itemId}`, payload)
}

/** 删除 */
export function deleteSubcultureItem(itemId: string): Promise<AxiosResponse<{ deleted: string }>> {
  return api.delete(`/v1/subculture-library/${itemId}`)
}

/** 从亚文化包提取 */
export function extractFromPackage(payload: ExtractRequest): Promise<AxiosResponse<{ items: SubcultureLibraryItem[]; count: number }>> {
  return api.post('/v1/subculture-library/extract', payload)
}
