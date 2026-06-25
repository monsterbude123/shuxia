/** 写作引擎 API 客户端 */

import api from './client'
import type { AxiosResponse } from 'axios'
import { reportApiError } from '../support/feedbackNotifier'

// ── 类型 ──

export interface Novel {
  id: string
  title: string
  subculture_package_id: string
  genre_pack_id: string | null
  status: string
  created_at: string
  updated_at: string
  chapter_count: number
  completed_chapters: number
  total_words: number
}

export interface CreateNovelParams {
  title: string
  package_id: string
  novel_id?: string
}

export interface ChapterWriteParams {
  novel_id: string
  chapter_number: number
  chapter_title?: string
  scene_description: string
  characters_in_scene: string[]
}

export interface WritingResponse {
  success: boolean
  graph_used: string
  thread_id: string
  status: string
  result: any
  error?: string
}

export interface ChapterDetail {
  chapter: any
  drafts: any[]
  reviews: any[]
  beat_sheet: any | null
  title?: string
  content?: string
  word_count?: number
}

/** 章节规划 8 维模板 */
export interface ChapterPlan {
  chapter_title?: string
  scene_description: string
  beats: BeatItem[]
  characters_in_scene: string[]
  foreshadow_ids: string[]
  emotional_temperature: number
  is_action: boolean
  pacing_density: number
  notes: string
  positioning: string
  spacetime: { time: string; location: string; atmosphere: string }
  world_deps: string[]
  plot: { core_event: string; conflict: string; twist: string }
  bridges: { from_prev: string; to_next: string }
  tech_tree: string
  synopsis?: string
  key_events?: string[]
  foreshadow_progress?: string[]
  world_points?: string[]
  pacing?: string
}

export interface BeatItem {
  beat_number: number
  type: string
  description: string
  pov: string
}

// ── API ──

/** 创建 Novel */
export function createNovel(params: CreateNovelParams): Promise<AxiosResponse<any>> {
  return api.post('/writing/novels', params)
}

/** 列出所有 Novel */
export function listNovels(): Promise<AxiosResponse<{ total: number; novels: Novel[] }>> {
  return api.get('/writing/novels')
}

/** 触发剧情设计 */
export function triggerPlotDesign(novelId: string): Promise<AxiosResponse<WritingResponse>> {
  return api.post('/writing/design', { novel_id: novelId, confirmed: true })
}

/** 确认剧情设计 */
export function confirmPlotDesign(novelId: string, confirmed: boolean, feedback?: string): Promise<AxiosResponse<WritingResponse>> {
  return api.post(`/writing/design/${novelId}/confirm`, { novel_id: novelId, confirmed, feedback })
}

/** 触发章节写作 */
export function writeChapter(params: ChapterWriteParams): Promise<AxiosResponse<any>> {
  return api.post('/writing/chapters', params)
}

/** 查询章节详情 */
export function getChapter(novelId: string, chapterNumber: number): Promise<AxiosResponse<ChapterDetail>> {
  return api.get(`/writing/chapters/${novelId}/${chapterNumber}`)
}

/** 更新章节内容 */
export function updateChapter(novelId: string, chapterNumber: number, params: { content: string; title?: string }): Promise<AxiosResponse<{ success: boolean; word_count: number; updated_at: string }>> {
  return api.patch(`/writing/chapters/${novelId}/${chapterNumber}`, params)
}

/** 查询管线状态 */
/** 获取全局统计 */
export function getGlobalStats(): Promise<AxiosResponse<{
  total_novels: number
  total_packages: number
  total_chapters: number
  completed_chapters: number
  total_words: number
}>> {
  return api.get('/stats')
}


// ── 角色 & 伏笔 ──

export interface CastRelation {
  id: string
  novel_id: string
  character_name: string
  relations: string  // JSON array
  created_at: string
  updated_at: string
}

export interface Foreshadow {
  id: string
  novel_id: string
  description: string
  category: string
  planted_chapter: number
  trigger_chapter: number | null
  resolved_chapter: number | null
  status: string
  created_at: string
}

export interface ForeshadowStats {
  total: number
  by_status: Record<string, number>
  by_category: Record<string, number>
  by_volume: Record<string, number>
  unresolved_ratio: number
  coverage_pct: number
}

export interface SeedingPlanItem {
  volume: number
  target: number
  existing: number
  needed: number
  category_targets: Record<string, number>
}

export function getCharacters(novelId: string): Promise<AxiosResponse<{ novel_id: string; characters: CastRelation[]; cast_relations?: CastRelation[] }>> {
  return api.get('/writing/novels/' + novelId + '/characters')
}

export function getForeshadows(novelId: string): Promise<AxiosResponse<{ novel_id: string; foreshadows: Foreshadow[] }>> {
  return api.get('/writing/novels/' + novelId + '/foreshadows')
}
/** 获取设计管线提示词 */
export function getDesignPrompts(): Promise<AxiosResponse<{ steps: { id: string; title: string; system_prompt: string }[] }>> {
  return api.get('/writing/design/prompts')
}

export function getPipelineState(novelId: string): Promise<AxiosResponse<any>> {
  return api.get(`/writing/pipeline/${novelId}/state`)
}

/** 删除 Novel */


/** 获取 Novel 上下文（标题、章节、宪法、文风、伏笔等） */
export interface NovelContext {
  title: string
  subculture_package_id: string | null
  chapters: any[]
  taboos: string[]
  style_convention: Record<string, string>
  characters: { name: string; description: string; traits: string[]; source: string }[]
  world_info: Record<string, { title: string; category: string; summary: string; keywords: string[] }[]>
  foreshadows: any[]
  review_results?: any[]
}
export function getNovelContext(novelId: string): Promise<AxiosResponse<NovelContext>> {
  return api.get('/writing/novels/' + novelId + '/context')
}

/** 保存章节级上下文快照（旧端点：/chapter/{n}/context/snapshot） */
export function saveChapterContextSnapshot(novelId: string, chapterNum: number, data: {
  characters: any[]; foreshadows: any[]; world_rules: any[]; references: any[];
}): Promise<AxiosResponse<{ snapshot_id: string; created_at: string }>> {
  return api.post('/writing/' + novelId + '/chapter/' + chapterNum + '/context/snapshot', data)
}

/** 获取上下文快照列表 */
export function listContextSnapshots(novelId: string): Promise<AxiosResponse<{ snapshots: any[] }>> {
  return api.get('/writing/' + novelId + '/context/snapshots')
}

// ponytail: updateChapterContext 已迁移到下方 Chapter Context API 区块，与后端 ChapterContextConfigRequest 对齐
// 触发条件: 旧调用方迁移完成后可删除此注释 | 添加日期: 2026-06-25

/** 获取亚文化包详情 */
export function getPackage(packageId: string): Promise<AxiosResponse<any>> {
  return api.get('/packages/' + packageId)
}

export function deleteNovel(novelId: string): Promise<AxiosResponse<{ success: boolean }>> {
  return api.delete('/writing/novels/' + novelId)
}

// ═══════════════════════════════════════════════════════════════
// 维度映射预览
// ═══════════════════════════════════════════════════════════════
export function previewMapping(packageId: string): Promise<AxiosResponse<{
  taboo_count: number
  style_keys: string[]
  characters: { name: string; role: string }[]
  dimensions: Record<string, number>
  foreshadow_count: number
}>> {
  return api.get(`/packages/${packageId}/preview`)
}

// ═══════════════════════════════════════════════════════════════
// 大纲 CRUD
// ═══════════════════════════════════════════════════════════════
export function getOutline(novelId: string): Promise<AxiosResponse<any>> {
  return api.get(`/writing/${novelId}/outline`)
}

export function saveOutline(novelId: string, data: any): Promise<AxiosResponse<any>> {
  return api.put(`/writing/${novelId}/outline`, data)
}

// ═══════════════════════════════════════════════════════════════
// 分卷骨架
// ═══════════════════════════════════════════════════════════════
export function getVolume(novelId: string, volNum: number): Promise<AxiosResponse<any>> {
  return api.get(`/writing/${novelId}/volume/${volNum}`)
}

export function saveVolume(novelId: string, volNum: number, data: any): Promise<AxiosResponse<any>> {
  return api.put(`/writing/${novelId}/volume/${volNum}`, data)
}

export function generateVolume(novelId: string, volNum: number): Promise<AxiosResponse<WritingResponse>> {
  return api.post(`/writing/${novelId}/volume/${volNum}/generate`)
}

export function castAssign(novelId: string, volNum: number, data: any): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/volume/${volNum}/cast-assign`, data)
}

// 列表 & 排序
export function listVolumes(novelId: string): Promise<AxiosResponse<{ volumes: any[]; total: number }>> {
  return api.get(`/writing/${novelId}/volumes`)
}

export function reorderVolumes(novelId: string, volumeIds: string[]): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/volume/reorder`, { volume_ids: volumeIds })
}


// ═══════════════════════════════════════════════════════════════
// 弧光 CRUD
// ═══════════════════════════════════════════════════════════════
export function getArcs(novelId: string): Promise<AxiosResponse<{ arcs: any[] }>> {
  return api.get(`/writing/${novelId}/arcs`)
}

export function createArc(novelId: string, data: any): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/arcs`, data)
}

export function updateArc(novelId: string, arcId: string, data: any): Promise<AxiosResponse<any>> {
  return api.put(`/writing/${novelId}/arcs/${arcId}`, data)
}

export function deleteArc(novelId: string, arcId: string): Promise<AxiosResponse<any>> {
  return api.delete(`/writing/${novelId}/arcs/${arcId}`)
}

export function suggestArc(novelId: string, arcId: string): Promise<AxiosResponse<{ events: { chapter: number; event: string; emotional_shift: number }[] }>> {
  return api.post(`/writing/${novelId}/arcs/${arcId}/suggest`)
}

// ═══════════════════════════════════════════════════════════════════
// 章节计划（beat sheet 扩展）
// ═══════════════════════════════════════════════════════════════════
export function getChapterPlan(novelId: string, chapterNum: number): Promise<AxiosResponse<ChapterPlan>> {
  return api.get(`/writing/${novelId}/chapter/${chapterNum}/plan`)
}

export function saveChapterPlan(novelId: string, chapterNum: number, data: Partial<ChapterPlan>): Promise<AxiosResponse<{ success: boolean; chapter_number: number }>> {
  return api.put(`/writing/${novelId}/chapter/${chapterNum}/plan`, data)
}

// ═══════════════════════════════════════════════════════════════
// 动线
// ═══════════════════════════════════════════════════════════════
export function getTrails(novelId: string, params?: { volume?: number; character?: string }): Promise<AxiosResponse<{ trails: any[] }>> {
  return api.get(`/writing/${novelId}/trails`, { params })
}

export function generateTrails(novelId: string): Promise<AxiosResponse<{ success: boolean }>> {
  return api.post(`/writing/${novelId}/trails/generate`)
}

// ═══════════════════════════════════════════════════════════════
// 搜索
// ═══════════════════════════════════════════════════════════════
export function searchNovel(novelId: string, q: string): Promise<AxiosResponse<{ results: any[] }>> {
  return api.get(`/writing/novels/${novelId}/search`, { params: { q } })
}

/** 管线节点重试 — POST /api/writing/pipeline/{novelId}/nodes/{nodeId}/retry */
export function retryPipelineNode(novelId: string, nodeId: string): Promise<AxiosResponse<any>> {
  return api.post(`/writing/pipeline/${novelId}/nodes/${nodeId}/retry`)
}

// ═══════════════════════════════════════════════════════════════
// 一致性检查
// ═══════════════════════════════════════════════════════════════
export function consistencyCheck(novelId: string): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/consistency-check`)
}

// ═══════════════════════════════════════════════════════════════
// 世界观导出
// ═══════════════════════════════════════════════════════════════
export function exportWorldBuilder(data: {
  name: string
  axioms: { name: string; statement: string }[]
  constants: { name: string; symbol: string; value: string; unit: string }[]
  factions: { name: string; goal: string; resources: string }[]
  characters: { name: string; role: string; methods: string }[]
}): Promise<AxiosResponse<Blob>> {
  return api.post('/v1/world-builder/export', data, { responseType: 'blob' })
}
// ═══════════════════════════════════════════════════════════════
// 节拍与设置 PATCH
// ═══════════════════════════════════════════════════════════════
export function patchBeatSheet(novelId: string, chapterId: string | number, beats: any[]): Promise<AxiosResponse<any>> {
  return api.patch(`/writing/${novelId}/chapter/${chapterId}/beats`, { beats })
}

export function patchNovelSettings(novelId: string, settings: Record<string, any>): Promise<AxiosResponse<any>> {
  return api.patch(`/writing/${novelId}/settings`, settings)
}
// ═══════════════════════════════════════════════════════════════
// 评分与检查
// ═══════════════════════════════════════════════════════════════
export function combatScore(text: string): Promise<AxiosResponse<any>> {
  return api.post('/writing/score/combat', { text })
}

export function dramaScore(text: string): Promise<AxiosResponse<any>> {
  return api.post('/writing/score/drama', { text })
}

export function themeCheck(text: string): Promise<AxiosResponse<any>> {
  return api.post('/writing/check/theme', { text })
}

// ═══════════════════════════════════════════════════════════════
// 角色关系
// ═══════════════════════════════════════════════════════════════
export function deleteCastRelation(novelId: string, rid: string): Promise<AxiosResponse<any>> {
  return api.delete(`/writing/${novelId}/cast-relations/${rid}`)
}
// ═══════════════════════════════════════════════════════════════
// 大纲/故事线/伏笔/角色关系 CRUD
// ═══════════════════════════════════════════════════════════════
export function patchOutline(novelId: string, data: any): Promise<AxiosResponse<any>> {
  return api.patch(`/writing/${novelId}/outline`, data)
}

export function createStoryline(novelId: string, data: any): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/storylines`, data)
}
export function patchStoryline(novelId: string, sid: string, data: any): Promise<AxiosResponse<any>> {
  return api.patch(`/writing/${novelId}/storylines/${sid}`, data)
}
export function deleteStoryline(novelId: string, sid: string): Promise<AxiosResponse<any>> {
  return api.delete(`/writing/${novelId}/storylines/${sid}`)
}

export function createForeshadow(novelId: string, data: any): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/foreshadows`, data)
}
export function patchForeshadow(novelId: string, fid: string, data: any): Promise<AxiosResponse<any>> {
  return api.patch(`/writing/${novelId}/foreshadows/${fid}`, data)
}
export function deleteForeshadow(novelId: string, fid: string): Promise<AxiosResponse<any>> {
  return api.delete(`/writing/${novelId}/foreshadows/${fid}`)
}
export function getForeshadowStats(novelId: string): Promise<AxiosResponse<ForeshadowStats & { novel_id: string }>> {
  return api.get(`/writing/${novelId}/foreshadows/stats`)
}
export function generateSeedingPlan(novelId: string): Promise<AxiosResponse<{ novel_id: string; plan: SeedingPlanItem[] }>> {
  return api.post(`/writing/${novelId}/foreshadows/seeding-plan`)
}

export function createCastRelation(novelId: string, data: any): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/cast-relations`, data)
}
export function patchCastRelation(novelId: string, rid: string, data: any): Promise<AxiosResponse<any>> {
  return api.patch(`/writing/${novelId}/cast-relations/${rid}`, data)
}

// ═══════════════════════════════════════════════════════════════
// 审计
// ═══════════════════════════════════════════════════════════════
export function auditForeshadows(novelId: string): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/audit/foreshadows`)
}
export function auditRhythm(novelId: string): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/audit/rhythm`)
}
export function auditRipple(novelId: string, body?: Record<string, any>): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/audit/ripple`, body || {})
}
export function auditConstitution(novelId: string): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/audit/constitution`)
}
export function auditCreative(novelId: string): Promise<AxiosResponse<any>> {
  return api.post(`/writing/${novelId}/audit/creative`)
}

// ═══════════════════════════════════════════════════════════════
// Chat Log 分页查询
// ═══════════════════════════════════════════════════════════════

export interface ChatLogItem {
  id: string
  novel_id: string
  session_id: string
  role: string
  content: string
  node_name: string
  created_at: string
}

export interface ChatLogPage {
  novel_id: string
  total: number
  page: number
  page_size: number
  items: ChatLogItem[]
}

export interface ChatLogSession {
  session_id: string
  msg_count: number
  started_at: string
  last_at: string
}

export function getChatLogs(novelId: string, page = 1, pageSize = 20, sessionId = ""): Promise<AxiosResponse<ChatLogPage>> {
  return api.get(`/writing/${novelId}/chat-logs`, { params: { page, page_size: pageSize, session_id: sessionId } })
}

export function getChatLogSessions(novelId: string): Promise<AxiosResponse<{ novel_id: string; sessions: ChatLogSession[] }>> {
  return api.get(`/writing/${novelId}/chat-logs/sessions`)
}

// ═══════════════════════════════════════════════════════════════
// 全局搜索
// ═══════════════════════════════════════════════════════════════

export interface SearchResult {
  query: string
  chapters: Array<{ chapter_id: string; chapter_number: number; chapter_title: string; snippet: string }>
  documents: Array<{ id: string; title: string; file: string; snippet: string }>
  storylines: Array<{ id: string; name: string; arc_type: string; snippet: string }>
  character_arcs: Array<{ id: string; character_name: string; arc_type: string; volume: number; snippet: string }>
}

export function globalSearch(novelId: string, q: string): Promise<AxiosResponse<SearchResult>> {
  return api.get(`/writing/${novelId}/search`, { params: { q } })
}

// ═══════════════════════════════════════════════════════════════
// SSE 流式处理（fetch + ReadableStream，复用 client baseURL 与错误上报）
// ═══════════════════════════════════════════════════════════════

/** SSE 事件 */
export interface SSEEvent {
  event: string
  data: string
  id?: string
  retry?: number
}

/**
 * 解析 SSE 缓冲区：按空行（\n\n）切分事件，未完成部分保留在 rest。
 * 支持 event/data/id/retry 字段，多行 data 用 \n 拼接，忽略注释行（以:开头）。
 */
export function parseSSEBuffer(buffer: string): { events: SSEEvent[]; rest: string } {
  const events: SSEEvent[] = []
  const normalized = buffer.replace(/\r\n/g, '\n')
  const parts = normalized.split('\n\n')
  const rest = parts.pop() ?? ''

  for (const part of parts) {
    if (!part.trim()) continue
    const ev: SSEEvent = { event: 'message', data: '' }
    const dataLines: string[] = []
    let hasField = false

    for (const rawLine of part.split('\n')) {
      if (rawLine.startsWith(':')) continue // 注释/keepalive
      const colonIdx = rawLine.indexOf(':')
      if (colonIdx < 0) continue
      const field = rawLine.slice(0, colonIdx)
      let value = rawLine.slice(colonIdx + 1)
      if (value.startsWith(' ')) value = value.slice(1)

      if (field === 'event') { ev.event = value; hasField = true }
      else if (field === 'data') { dataLines.push(value); hasField = true }
      else if (field === 'id') { ev.id = value }
      else if (field === 'retry') { ev.retry = Number(value) }
    }

    if (hasField) {
      ev.data = dataLines.join('\n')
      events.push(ev)
    }
  }

  return { events, rest }
}

/** 从 Response.body 读取并 yield SSE 事件 */
async function* streamSSE(response: Response): AsyncGenerator<SSEEvent> {
  if (!response.body) throw new Error('SSE response has no body')
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const { events, rest } = parseSSEBuffer(buffer)
      buffer = rest
      for (const ev of events) yield ev
    }
    // flush 残留缓冲（补一个空行触发最后事件）
    if (buffer.trim()) {
      const { events } = parseSSEBuffer(buffer + '\n\n')
      for (const ev of events) yield ev
    }
  } finally {
    reader.releaseLock()
  }
}

/** 发起 SSE POST 请求，复用 client baseURL；失败时复用 reportApiError 上报 */
async function* postSSE(url: string, body: unknown): AsyncGenerator<SSEEvent> {
  let res: Response
  try {
    res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'text/event-stream' },
      body: JSON.stringify(body),
    })
  } catch (err) {
    reportApiError(err, { method: 'POST', url })
    throw err
  }
  if (!res.ok) {
    const err = new Error(`SSE request failed: HTTP ${res.status}`)
    reportApiError(err, { method: 'POST', url })
    throw err
  }
  yield* streamSSE(res)
}

// ═══════════════════════════════════════════════════════════════
// 章节写作 SSE 流（LangGraph ChapterWritingGraph）
// ═══════════════════════════════════════════════════════════════

/** 章节写作 SSE 流式 — POST /api/writing/chapters/stream */
export function streamChapterWrite(params: {
  novel_id: string
  chapter_number: number
  chapter_title?: string
  scene_description?: string
  characters_in_scene?: string[]
}): AsyncGenerator<SSEEvent> {
  const url = `${api.defaults.baseURL}/writing/chapters/stream`
  return postSSE(url, {
    novel_id: params.novel_id,
    chapter_number: params.chapter_number,
    chapter_title: params.chapter_title || '',
    scene_description: params.scene_description || '',
    characters_in_scene: params.characters_in_scene || [],
  })
}

/** 剧情设计 SSE 流式 — POST /api/writing/design/stream */
export function streamPlotDesign(novelId: string): AsyncGenerator<SSEEvent> {
  const url = `${api.defaults.baseURL}/writing/design/stream`
  return postSSE(url, { novel_id: novelId, confirmed: true })
}

// ═══════════════════════════════════════════════════════════════
// Task API（编排闭环）
// ═══════════════════════════════════════════════════════════════

/** Builder 任务载荷（与后端对齐：snake_case） */
export interface BuilderTaskPayload {
  id: string
  label: string
  agent_id: string
  instruction: string
  depends_on: string[]
  status: string
  on_failure: 'stop_all' | 'skip_continue'
}

/** task/plan 返回 */
export interface TaskPlanResult {
  tasks: BuilderTaskPayload[]
  plan_summary: string
}

/** 任务规划：将自然语言指令拆解为任务 DAG */
export function planTask(
  novelId: string,
  instruction: string,
  context?: Record<string, unknown>,
): Promise<AxiosResponse<TaskPlanResult>> {
  return api.post(`/writing/${novelId}/task/plan`, { instruction, context })
}

/** Builder 模式执行：提交任务 DAG，后端调度执行，SSE 流式反馈进度 */
export function runTaskBuilder(
  novelId: string,
  tasks: BuilderTaskPayload[],
): AsyncGenerator<SSEEvent> {
  const url = `${api.defaults.baseURL}/writing/${novelId}/task/builder/run`
  return postSSE(url, { tasks })
}

/** 执行已保存的任务模板，SSE 流式反馈 */
export function executeTemplate(
  novelId: string,
  templateId: string,
): AsyncGenerator<SSEEvent> {
  const url = `${api.defaults.baseURL}/writing/${novelId}/task/templates/${templateId}/execute`
  return postSSE(url, {})
}

// ═══════════════════════════════════════════════════════════════
// Inline Edit API（行内 AI 协作编辑 — SSE 流式 diff）
// ═══════════════════════════════════════════════════════════════

/** inline-edit 请求参数（与后端 InlineEditRequest 对齐） */
export interface InlineEditParams {
  selected_text: string
  instruction: string
  agent_id?: string | null
  skill_id?: string | null
}

/**
 * 行内编辑 SSE — 选中文本 + 指令 → 流式 diff 响应
 * 后端事件：thinking / diff_chunk(content,index) / complete / error
 */
export function inlineEditStream(
  novelId: string,
  chapterNum: number,
  params: InlineEditParams,
): AsyncGenerator<SSEEvent> {
  const url = `${api.defaults.baseURL}/writing/${novelId}/chapter/${chapterNum}/inline-edit`
  return postSSE(url, params)
}

// ═══════════════════════════════════════════════════════════════
// Chapter Context API（双层透明化）
// ═══════════════════════════════════════════════════════════════

/** 章节上下文配置（与后端 ChapterContextConfigRequest 对齐） */
export interface ChapterContextConfig {
  locked_items: string[]
  weight_overrides: Record<string, number>
  removed_items: string[]
  injected_rules: string[]
  edited_items: Record<string, string>
}

/** 章节上下文（4 层 + 角色/规则/维度/完整 prompt/配置） */
export interface ChapterContext {
  t0_hard: string[]
  t1_triggered: string[]
  t2_categorical: string[]
  t3_dynamic: string[]
  characters: unknown[]
  rules: string[]
  dimensions: string[]
  full_prompt: string
  config: ChapterContextConfig
}

/** 获取章节上下文（4 层透明化） */
export function getChapterContext(novelId: string, chapterNum: number): Promise<AxiosResponse<ChapterContext>> {
  return api.get(`/writing/${novelId}/chapter/${chapterNum}/context`)
}

/** 保存 novel 级上下文快照（新端点：/context/snapshots） */
export function saveContextSnapshot(
  novelId: string,
  data: Record<string, unknown>,
): Promise<AxiosResponse<{ snapshot_id: string; created_at: string }>> {
  return api.post(`/writing/${novelId}/context/snapshots`, data)
}

/** 更新章节上下文配置（五种干预手段：锁定/权重/移除/注入/编辑） */
export function updateChapterContext(
  novelId: string,
  chapterNum: number,
  data: ChapterContextConfig,
): Promise<AxiosResponse<{ success: boolean; novel_id: string; chapter_num: number; config: ChapterContextConfig }>> {
  return api.put(`/writing/${novelId}/chapter/${chapterNum}/context`, data)
}

// ═══════════════════════════════════════════════════════════════
// AI 主动建议（spec §4.3-M）
// ═══════════════════════════════════════════════════════════════

/** 建议类型：伏笔未回收 / 角色长期未出场 / 上下文空洞 / 词频异常 / 世界观违反 */
export type SuggestionType =
  | 'foreshadow_stale'
  | 'character_absent'
  | 'context_hole'
  | 'word_frequency'
  | 'world_violation'
  | string

export interface WritingSuggestion {
  type: SuggestionType
  message: string
  [key: string]: unknown
}

/** 获取 AI 主动建议（基于真实数据规则分析） */
export function getSuggestions(novelId: string): Promise<AxiosResponse<{ suggestions: WritingSuggestion[] }>> {
  return api.get(`/writing/${novelId}/suggestions`)
}

// ═══════════════════════════════════════════════════════════════
// File Tree API（归档文件树）
// ═══════════════════════════════════════════════════════════════

/** 文件树节点 */
export interface FileNode {
  id: string
  name: string
  parent_id: string | null
  kind: 'file' | 'folder'
  novel_id?: string
  chapter_id?: string | null
  sort_order?: number
  meta?: Record<string, unknown>
  children?: FileNode[]
}

/** 新建文件节点参数 */
export interface CreateFileNodeParams {
  name: string
  parent_id: string | null
  kind: 'file' | 'folder'
  chapter_id?: string | null
  sort_order?: number
  meta?: Record<string, unknown>
}

/** 获取文件树 */
export function getFileTree(novelId: string): Promise<AxiosResponse<FileNode[]>> {
  return api.get(`/writing/${novelId}/files/tree`)
}

/** 新建文件节点 */
export function createFileNode(
  novelId: string,
  data: CreateFileNodeParams,
): Promise<AxiosResponse<FileNode>> {
  return api.post(`/writing/${novelId}/files`, data)
}

/** 更新文件节点 */
export function updateFileNode(
  novelId: string,
  id: string,
  data: Partial<CreateFileNodeParams>,
): Promise<AxiosResponse<FileNode>> {
  return api.put(`/writing/${novelId}/files/${id}`, data)
}

/** 删除文件节点 */
export function deleteFileNode(novelId: string, id: string): Promise<AxiosResponse<{ success: boolean }>> {
  return api.delete(`/writing/${novelId}/files/${id}`)
}

/** 移动文件节点到新父节点 */
export function moveFileNode(
  novelId: string,
  id: string,
  newParentId: string | null,
): Promise<AxiosResponse<{ success: boolean }>> {
  return api.post(`/writing/${novelId}/files/${id}/move`, { new_parent_id: newParentId })
}

// ═══════════════════════════════════════════════════════════════
// Agent API（Agent Builder CRUD + 测试运行）
// ═══════════════════════════════════════════════════════════════

/** 创建 Agent 请求参数（与后端 AgentCreate 对齐） */
export interface AgentCreateParams {
  name: string
  persona: string
  context_config: Record<string, unknown>
  default_model: string
  skill_ids: string[]
  tool_names: string[]
  rule_ids: string[]
}

/** Agent 响应（与后端 AgentResponse 对齐） */
export interface AgentResponse {
  id: string
  name: string
  persona: string
  context_config: Record<string, unknown>
  default_model: string
  is_system: boolean
  skill_ids: string[]
  tool_names: string[]
  rule_ids: string[]
  created_at: string
  updated_at: string
}

/** Agent 测试结果（与后端 test_agent 返回对齐） */
export interface AgentTestResult {
  agent_id: string
  agent_name: string
  instruction: string
  response: string
}

/** 创建 Agent — POST /api/v1/settings/agents */
export function createAgent(params: AgentCreateParams): Promise<AxiosResponse<AgentResponse>> {
  return api.post('/v1/settings/agents', params)
}

/** 测试运行 Agent — POST /api/v1/settings/agents/{id}/test（调用真实 LLM） */
export function testAgent(agentId: string, instruction?: string): Promise<AxiosResponse<AgentTestResult>> {
  return api.post(`/v1/settings/agents/${agentId}/test`, {
    instruction: instruction || '你好，请介绍一下你自己。',
  })
}