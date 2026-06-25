/** Skill v2 CRUD + 预览 API（spec §4.3-I）

后端路由：/api/v1/settings/skills（client.ts baseURL 已含 /api）
 */
import api from './client'
import type { AxiosResponse } from 'axios'

// ── 类型（与后端 skills.py 对齐，snake_case） ──

export interface SkillVariable {
  name: string
  type: string
  label?: string
  required?: boolean
  [key: string]: unknown
}

export interface SkillToolStep {
  name: string
  description?: string
  [key: string]: unknown
}

export interface SkillContext {
  characters?: string[]
  foreshadows?: string[]
  worldRules?: string[]
  chapters?: string[]
  [key: string]: unknown
}

export interface Skill {
  id: string
  name: string
  description: string
  category: string
  prompt_template: string
  variables: SkillVariable[]
  tool_chain: SkillToolStep[]
  context_selector: SkillContext
  post_process: Record<string, unknown>
  trigger_conditions: Record<string, unknown>[]
  enabled: boolean
  is_system: boolean
  created_at?: string
  updated_at?: string
}

export interface SkillCreatePayload {
  name: string
  description?: string
  category?: string
  prompt_template: string
  variables?: SkillVariable[]
  tool_chain?: SkillToolStep[]
  context_selector?: SkillContext
  post_process?: Record<string, unknown>
  trigger_conditions?: Record<string, unknown>[]
  enabled?: boolean
}

export type SkillUpdatePayload = Partial<SkillCreatePayload>

export interface SkillPreviewPayload {
  variables: Record<string, unknown>
}

export interface SkillPreviewResponse {
  prompt: string
}

// ── API ──

/** 列出全部 Skill（系统 + 用户） */
export function listSkills(): Promise<AxiosResponse<{ skills: Skill[] }>> {
  return api.get('/v1/settings/skills')
}

/** 新建 Skill */
export function createSkill(payload: SkillCreatePayload): Promise<AxiosResponse<Skill>> {
  return api.post('/v1/settings/skills', payload)
}

/** 更新 Skill */
export function updateSkill(skillId: string, payload: SkillUpdatePayload): Promise<AxiosResponse<Skill>> {
  return api.put(`/v1/settings/skills/${skillId}`, payload)
}

/** 删除 Skill（系统 Skill 不可删） */
export function deleteSkill(skillId: string): Promise<AxiosResponse<{ deleted: string }>> {
  return api.delete(`/v1/settings/skills/${skillId}`)
}

/** 预览渲染后的 Prompt（仅变量替换，不调 LLM） */
export function previewSkill(
  skillId: string,
  payload: SkillPreviewPayload,
): Promise<AxiosResponse<SkillPreviewResponse>> {
  return api.post(`/v1/settings/skills/${skillId}/preview`, payload)
}
