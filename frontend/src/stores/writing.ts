/** 写作引擎状态管理 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as writingApi from '../api/writing'
import type { Novel, ChapterDetail, WritingResponse } from '../api/writing'
import { reportApiError } from '../support/feedbackNotifier'

export const useWritingStore = defineStore('writing', () => {
  // ── 状态 ──
  const novels = ref<Novel[]>([])
  const novelsLoading = ref(false)

  const designResult = ref<WritingResponse | null>(null)
  const designLoading = ref(false)

  const chapterDetail = ref<ChapterDetail | null>(null)
  const chapterLoading = ref(false)

  // IDE 布局状态
  const currentNovelId = ref<string | null>(null)
  const currentVolume = ref<number | null>(null)
  const rightPanelVisible = ref(false)

  // ── BottomBar 状态 ──
  const currentChapterWordCount = ref(0)
  const saveStatus = ref<'saved' | 'saving' | 'unsaved'>('saved')
  const lastSavedAt = ref<number | null>(null)
  const llmStatus = ref<'online' | 'busy' | 'offline' | 'error'>('offline')
  const llmProvider = ref<string>('AI')
  const unreadNotifications = ref(0)

  // ── 计算 ──
  const latestNovel = computed(() => novels.value[0] || null)

  // ── IDE 布局 actions ──
  function setCurrentNovel(id: string) { currentNovelId.value = id }
  function setCurrentVolume(n: number) { currentVolume.value = n }
  function toggleRightPanel() { rightPanelVisible.value = !rightPanelVisible.value }

  // ── BottomBar actions ──
  function setChapterWordCount(n: number) { currentChapterWordCount.value = Math.max(0, n) }
  function setSaveStatus(s: 'saved' | 'saving' | 'unsaved') {
    saveStatus.value = s
    if (s === 'saved') lastSavedAt.value = Date.now()
  }
  function setLlmStatus(s: 'online' | 'busy' | 'offline' | 'error', provider?: string) {
    llmStatus.value = s
    if (provider) llmProvider.value = provider
  }
  function setUnreadNotifications(n: number) { unreadNotifications.value = Math.max(0, n) }

  // ── Novel ──
  async function fetchNovels() {
    novelsLoading.value = true
    try {
      const res = await writingApi.listNovels()
      novels.value = res.data.novels
    } catch (e) {
      reportApiError(e, { method: 'GET', url: '/writing/novels' })
    } finally {
      novelsLoading.value = false
    }
  }

  async function createNovel(params: writingApi.CreateNovelParams) {
    try {
      const res = await writingApi.createNovel(params)
      await fetchNovels()
      return res.data
    } catch (e) {
      reportApiError(e, { method: 'POST', url: '/writing/novels' })
      throw e
    }
  }

  // ── 剧情设计 ──
  async function runPlotDesign(novelId: string) {
    designLoading.value = true
    try {
      const res = await writingApi.triggerPlotDesign(novelId)
      designResult.value = res.data
      return res.data
    } catch (e) {
      reportApiError(e, { method: 'POST', url: '/writing/design' })
      throw e
    } finally {
      designLoading.value = false
    }
  }

  async function confirmDesign(novelId: string, confirmed: boolean, feedback?: string) {
    try {
      const res = await writingApi.confirmPlotDesign(novelId, confirmed, feedback)
      designResult.value = res.data
      return res.data
    } catch (e) {
      reportApiError(e, { method: 'POST', url: `/writing/design/${novelId}/confirm` })
      throw e
    }
  }

  // ── 章节写作 ──
  async function writeChapter(params: writingApi.ChapterWriteParams) {
    chapterLoading.value = true
    try {
      const res = await writingApi.writeChapter(params)
      return res.data
    } catch (e) {
      reportApiError(e, { method: 'POST', url: '/writing/chapters' })
      throw e
    } finally {
      chapterLoading.value = false
    }
  }

  async function fetchChapter(novelId: string, chapterNumber: number) {
    chapterLoading.value = true
    try {
      const res = await writingApi.getChapter(novelId, chapterNumber)
      chapterDetail.value = res.data
      return res.data
    } catch (e) {
      reportApiError(e, { method: 'GET', url: `/writing/chapters/${novelId}/${chapterNumber}` })
      throw e
    } finally {
      chapterLoading.value = false
    }
  }

  // ── 本地编辑状态（乐观更新）──

  const outlineLocal = ref<any>(null)
  const storylinesLocal = ref<any[]>([])
  const foreshadowsLocal = ref<any[]>([])
  const castRelationsLocal = ref<any[]>([])
  const beatSheetsLocal = ref<Record<string, any[]>>({})
  const novelSettingsLocal = ref<{ taboos?: string[]; style_convention?: Record<string, string>; world_info?: Record<string, any> }>({})

  function setOutlineLocal(data: any) { outlineLocal.value = data }
  function setStorylinesLocal(data: any[]) { storylinesLocal.value = [...data] }
  function setForeshadowsLocal(data: any[]) { foreshadowsLocal.value = [...data] }
  function setCastRelationsLocal(data: any[]) { castRelationsLocal.value = [...data] }
  function setBeatSheetsLocal(data: Record<string, any[]>) { beatSheetsLocal.value = { ...data } }
  function setNovelSettingsLocal(data: any) { novelSettingsLocal.value = { ...data } }

  async function saveOutline(novelId: string) {
    if (!outlineLocal.value) return
    await writingApi.patchOutline(novelId, outlineLocal.value)
  }
  async function saveStorylineCreate(novelId: string, params: any) {
    const res = await writingApi.createStoryline(novelId, params)
    storylinesLocal.value.push({ ...params, id: res.data.id })
    return res.data
  }
  async function saveStorylinePatch(novelId: string, id: string, params: Record<string, any>) {
    const idx = storylinesLocal.value.findIndex((s: any) => s.id === id)
    const prev = idx >= 0 ? { ...storylinesLocal.value[idx] } : null
    if (idx >= 0) Object.assign(storylinesLocal.value[idx], params)
    try { await writingApi.patchStoryline(novelId, id, params) }
    catch (e) { if (idx >= 0 && prev) storylinesLocal.value[idx] = prev; throw e }
  }
  async function saveStorylineDelete(novelId: string, id: string) {
    const idx = storylinesLocal.value.findIndex((s: any) => s.id === id)
    const prev = idx >= 0 ? storylinesLocal.value[idx] : null
    if (idx >= 0) storylinesLocal.value.splice(idx, 1)
    try { await writingApi.deleteStoryline(novelId, id) }
    catch (e) { if (idx >= 0 && prev) storylinesLocal.value.splice(idx, 0, prev); throw e }
  }
  async function saveForeshadowCreate(novelId: string, params: any) {
    const res = await writingApi.createForeshadow(novelId, params)
    foreshadowsLocal.value.push({ ...params, id: res.data.id })
    return res.data
  }
  async function saveForeshadowPatch(novelId: string, id: string, params: Record<string, any>) {
    const idx = foreshadowsLocal.value.findIndex((f: any) => f.id === id)
    const prev = idx >= 0 ? { ...foreshadowsLocal.value[idx] } : null
    if (idx >= 0) Object.assign(foreshadowsLocal.value[idx], params)
    try { await writingApi.patchForeshadow(novelId, id, params) }
    catch (e) { if (idx >= 0 && prev) foreshadowsLocal.value[idx] = prev; throw e }
  }
  async function saveForeshadowDelete(novelId: string, id: string) {
    const idx = foreshadowsLocal.value.findIndex((f: any) => f.id === id)
    const prev = idx >= 0 ? foreshadowsLocal.value[idx] : null
    if (idx >= 0) foreshadowsLocal.value.splice(idx, 1)
    try { await writingApi.deleteForeshadow(novelId, id) }
    catch (e) { if (idx >= 0 && prev) foreshadowsLocal.value.splice(idx, 0, prev); throw e }
  }
  async function saveCastRelationCreate(novelId: string, params: any) {
    const res = await writingApi.createCastRelation(novelId, params)
    castRelationsLocal.value.push({ ...params, id: res.data.id })
    return res.data
  }
  async function saveCastRelationPatch(novelId: string, id: string, params: Record<string, any>) {
    const idx = castRelationsLocal.value.findIndex((c: any) => c.id === id)
    const prev = idx >= 0 ? { ...castRelationsLocal.value[idx] } : null
    if (idx >= 0) Object.assign(castRelationsLocal.value[idx], params)
    try { await writingApi.patchCastRelation(novelId, id, params) }
    catch (e) { if (idx >= 0 && prev) castRelationsLocal.value[idx] = prev; throw e }
  }
  async function saveCastRelationDelete(novelId: string, id: string) {
    const idx = castRelationsLocal.value.findIndex((c: any) => c.id === id)
    const prev = idx >= 0 ? castRelationsLocal.value[idx] : null
    if (idx >= 0) castRelationsLocal.value.splice(idx, 1)
    try { await writingApi.deleteCastRelation(novelId, id) }
    catch (e) { if (idx >= 0 && prev) castRelationsLocal.value.splice(idx, 0, prev); throw e }
  }
  async function saveBeatSheet(novelId: string, chapterId: string, beats: any[]) {
    beatSheetsLocal.value[chapterId] = [...beats]
    await writingApi.patchBeatSheet(novelId, chapterId, beats)
  }
  async function saveNovelSettings(novelId: string) {
    await writingApi.patchNovelSettings(novelId, novelSettingsLocal.value)
  }

  // ── 评估结果缓存 ──
  const evaluationResult = ref<any>(null)
  const combatScoreResult = ref<any>(null)
  const dramaScoreResult = ref<any>(null)
  const themeCheckResult = ref<any>(null)
  const globalAuditData = ref<any>(null)

  function setEvaluationResult(data: any) { evaluationResult.value = data }
  function setCombatScoreResult(data: any) { combatScoreResult.value = data }
  function setDramaScoreResult(data: any) { dramaScoreResult.value = data }
  function setThemeCheckResult(data: any) { themeCheckResult.value = data }
  function setGlobalAuditData(data: any) { globalAuditData.value = data }

  return {
    novels,
    novelsLoading,
    designResult,
    designLoading,
    chapterDetail,
    chapterLoading,
    latestNovel,
    // IDE 布局
    currentNovelId,
    currentVolume,
    rightPanelVisible,
    setCurrentNovel,
    setCurrentVolume,
    toggleRightPanel,
    // BottomBar 状态
    currentChapterWordCount,
    saveStatus,
    lastSavedAt,
    llmStatus,
    llmProvider,
    unreadNotifications,
    setChapterWordCount,
    setSaveStatus,
    setLlmStatus,
    setUnreadNotifications,
    // actions
    fetchNovels,
    createNovel,
    runPlotDesign,
    confirmDesign,
    writeChapter,
    fetchChapter,
    // local edit state
    outlineLocal, storylinesLocal, foreshadowsLocal, castRelationsLocal, beatSheetsLocal, novelSettingsLocal,
    setOutlineLocal, setStorylinesLocal, setForeshadowsLocal, setCastRelationsLocal, setBeatSheetsLocal, setNovelSettingsLocal,
    saveOutline,
    saveStorylineCreate, saveStorylinePatch, saveStorylineDelete,
    saveForeshadowCreate, saveForeshadowPatch, saveForeshadowDelete,
    saveCastRelationCreate, saveCastRelationPatch, saveCastRelationDelete,
    saveBeatSheet, saveNovelSettings,
    evaluationResult, combatScoreResult, dramaScoreResult, themeCheckResult, globalAuditData,
    setEvaluationResult, setCombatScoreResult, setDramaScoreResult, setThemeCheckResult, setGlobalAuditData,
  };
});
