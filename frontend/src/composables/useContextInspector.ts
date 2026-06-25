/**
 * ContextInspector composable — 双层透明化的状态与 API 封装
 *
 * 职责：
 *  1. 调用 getChapterContext 加载四层上下文（T0硬约束/T1触发角色/T2语义检索/T3伏笔）
 *  2. 维护本地干预状态：锁定/权重/移除/注入/编辑
 *  3. 调用 updateChapterContext 持久化配置
 *  4. 调用 saveContextSnapshot 保存快照
 *  5. 派生完整 Prompt 预览（实时拼接四层 + 指令）
 *
 * 后端契约：interfaces/api/v1/writing.py §api_get_chapter_context / §api_put_chapter_context_v2
 */

import { ref, computed, watch, type Ref } from 'vue'
import {
  getChapterContext,
  updateChapterContext,
  saveContextSnapshot,
  type ChapterContext,
  type ChapterContextConfig,
} from '../api/writing'

// ── Types ────────────────────────────────────────────────

/** 四层上下文条目（统一结构，便于渲染与干预） */
export interface ContextItem {
  /** 稳定 ID（用于锁定/移除/编辑的 key） */
  id: string
  /** 显示文本 */
  text: string
  /** 层级 */
  layer: 't0' | 't1' | 't2' | 't3'
  /** 是否锁定（锁定项不会被自动刷新覆盖） */
  locked: boolean
  /** 是否被临时移除 */
  removed: boolean
  /** 权重 0~1 */
  weight: number
}

/** 角色条目（characters 字段兼容结构） */
export interface CharacterItem {
  id: string
  name: string
  description?: string
  locked: boolean
  weight: number
}

/** 快照保存结果 */
export interface SnapshotResult {
  snapshot_id: string
  created_at: string
}

// ── Constants ────────────────────────────────────────────

const EMPTY_CONFIG: ChapterContextConfig = {
  locked_items: [],
  weight_overrides: {},
  removed_items: [],
  injected_rules: [],
  edited_items: {},
}

const EMPTY_CONTEXT: ChapterContext = {
  t0_hard: [],
  t1_triggered: [],
  t2_categorical: [],
  t3_dynamic: [],
  characters: [],
  rules: [],
  dimensions: [],
  full_prompt: '',
  config: { ...EMPTY_CONFIG },
}

// ── Helpers ──────────────────────────────────────────────

/** 把四层 string[] 转成 ContextItem[]，并应用 config 中的干预 */
function buildItems(
  layer: ContextItem['layer'],
  raw: string[],
  config: ChapterContextConfig,
): ContextItem[] {
  return raw.map((text, idx) => {
    const id = `${layer}-${idx}-${text.slice(0, 16)}`
    return {
      id,
      text: config.edited_items[id] ?? text,
      layer,
      locked: config.locked_items.includes(id),
      removed: config.removed_items.includes(id),
      weight: config.weight_overrides[id] ?? 1,
    }
  })
}

/** 把 characters unknown[] 转成 CharacterItem[] */
function buildCharacters(raw: unknown[], config: ChapterContextConfig): CharacterItem[] {
  return raw.map((c, idx) => {
    const obj = (c && typeof c === 'object' ? c : {}) as Record<string, unknown>
    const name = String(obj.name ?? obj.character_name ?? `角色${idx + 1}`)
    const id = String(obj.id ?? `char-${idx}-${name}`)
    return {
      id,
      name,
      description: obj.description ? String(obj.description) : undefined,
      locked: config.locked_items.includes(id),
      weight: config.weight_overrides[id] ?? 0.5,
    }
  })
}

// ── Composable ───────────────────────────────────────────

export interface UseContextInspectorOptions {
  novelId: Ref<string | undefined>
  chapterNum: Ref<number | undefined>
}

export function useContextInspector(options: UseContextInspectorOptions) {
  const { novelId, chapterNum } = options

  // ── State ──
  const loading = ref(false)
  const saving = ref(false)
  const error = ref<string | null>(null)
  const lastSnapshot = ref<SnapshotResult | null>(null)

  // 原始上下文（API 返回）
  const ctx = ref<ChapterContext>({ ...EMPTY_CONTEXT })

  // 本地干预状态（在 ctx 基础上派生，编辑后写回 config）
  const items = ref<ContextItem[]>([])
  const characters = ref<CharacterItem[]>([])
  const injectedRules = ref<string[]>([])
  const dimensions = ref<string[]>([])
  const rules = ref<string[]>([])
  // 记录被编辑过的 item（id → 新文本），用于 config.edited_items 派生
  const editedTexts = ref<Map<string, string>>(new Map())

  // ── Derived ──
  const config = computed<ChapterContextConfig>(() => ({
    locked_items: [
      ...items.value.filter(i => i.locked && !i.removed).map(i => i.id),
      ...characters.value.filter(c => c.locked).map(c => c.id),
    ],
    weight_overrides: {
      ...Object.fromEntries(items.value.filter(i => i.weight !== 1).map(i => [i.id, i.weight])),
      ...Object.fromEntries(characters.value.filter(c => c.weight !== 0.5).map(c => [c.id, c.weight])),
    },
    removed_items: items.value.filter(i => i.removed).map(i => i.id),
    injected_rules: injectedRules.value,
    edited_items: Object.fromEntries(editedTexts.value.entries()),
  }))

  const fullPrompt = computed(() => {
    // 优先使用后端返回的 full_prompt，但叠加本地干预（移除/编辑/注入）
    const activeByLayer: Record<string, string[]> = {
      t0: [],
      t1: [],
      t2: [],
      t3: [],
    }
    for (const it of items.value) {
      if (it.removed) continue
      activeByLayer[it.layer].push(it.text)
    }
    const parts: string[] = []
    if (activeByLayer.t0.length) parts.push('## 硬约束\n' + activeByLayer.t0.map(s => `- ${s}`).join('\n'))
    if (activeByLayer.t1.length) parts.push('## 触发角色\n' + activeByLayer.t1.join('\n'))
    if (activeByLayer.t2.length) parts.push('## 语义检索\n' + activeByLayer.t2.join('\n'))
    if (activeByLayer.t3.length) parts.push('## 本章伏笔\n' + activeByLayer.t3.join('\n'))

    const activeChars = characters.value.filter(c => !c.locked || c.weight > 0)
    if (activeChars.length) {
      parts.push('## 角色权重\n' + activeChars.map(c => `- ${c.name} (权重 ${c.weight.toFixed(2)})${c.locked ? ' [锁定]' : ''}`).join('\n'))
    }
    const allRules = [...rules.value, ...injectedRules.value]
    if (allRules.length) {
      parts.push('## 规则\n' + allRules.map(s => `- ${s}`).join('\n'))
    }
    if (dimensions.value.length) {
      parts.push('## 维度\n' + dimensions.value.map(s => `- ${s}`).join('\n'))
    }
    parts.push('## 当前任务\n请根据以上上下文生成本章正文内容。')
    return parts.join('\n\n')
  })

  // ── Actions ──

  async function loadContext() {
    const nid = novelId.value
    const cnum = chapterNum.value
    if (!nid || !cnum) {
      reset()
      return
    }
    loading.value = true
    error.value = null
    try {
      const res = await getChapterContext(nid, cnum)
      applyContext(res.data)
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : '加载上下文失败'
      reset()
    } finally {
      loading.value = false
    }
  }

  async function saveConfig() {
    const nid = novelId.value
    const cnum = chapterNum.value
    if (!nid || !cnum) return false
    saving.value = true
    error.value = null
    try {
      await updateChapterContext(nid, cnum, config.value)
      return true
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : '保存配置失败'
      return false
    } finally {
      saving.value = false
    }
  }

  async function saveSnapshot(label?: string) {
    const nid = novelId.value
    if (!nid) return null
    saving.value = true
    error.value = null
    try {
      const data: Record<string, unknown> = {
        label: label || `快照 ${new Date().toLocaleString('zh-CN')}`,
        novel_id: nid,
        chapter_num: chapterNum.value,
        config: config.value,
        items: items.value,
        characters: characters.value,
        full_prompt: fullPrompt.value,
      }
      const res = await saveContextSnapshot(nid, data)
      lastSnapshot.value = res.data
      return res.data
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : '保存快照失败'
      return null
    } finally {
      saving.value = false
    }
  }

  // ── Local mutations ──

  function toggleLock(item: ContextItem) {
    item.locked = !item.locked
  }
  function toggleRemove(item: ContextItem) {
    item.removed = !item.removed
  }
  function setWeight(item: ContextItem, w: number) {
    item.weight = w
  }
  function editItemText(item: ContextItem, text: string) {
    item.text = text
    editedTexts.value.set(item.id, text)
    // 触发响应式更新
    editedTexts.value = new Map(editedTexts.value)
  }
  function toggleCharLock(c: CharacterItem) {
    c.locked = !c.locked
  }
  function setCharWeight(c: CharacterItem, w: number) {
    c.weight = w
  }
  function addInjectedRule(text: string) {
    const t = text.trim()
    if (!t) return
    injectedRules.value.push(t)
  }
  function removeInjectedRule(idx: number) {
    injectedRules.value.splice(idx, 1)
  }

  function lockAllItems(layer: ContextItem['layer'], target?: boolean) {
    const list = items.value.filter(i => i.layer === layer && !i.removed)
    const t = target ?? !list.every(i => i.locked)
    list.forEach(i => { i.locked = t })
  }

  function lockAllCharacters(target?: boolean) {
    const t = target ?? !characters.value.every(c => c.locked)
    characters.value.forEach(c => { c.locked = t })
  }

  // ── Internal ──

  function applyContext(data: ChapterContext) {
    ctx.value = data
    const cfg = data.config || { ...EMPTY_CONFIG }
    items.value = [
      ...buildItems('t0', data.t0_hard || [], cfg),
      ...buildItems('t1', data.t1_triggered || [], cfg),
      ...buildItems('t2', data.t2_categorical || [], cfg),
      ...buildItems('t3', data.t3_dynamic || [], cfg),
    ]
    characters.value = buildCharacters(data.characters || [], cfg)
    rules.value = [...(data.rules || [])]
    dimensions.value = [...(data.dimensions || [])]
    injectedRules.value = [...(cfg.injected_rules || [])]
    // 从 config.edited_items 恢复编辑记录
    editedTexts.value = new Map(Object.entries(cfg.edited_items || {}))
  }

  function reset() {
    ctx.value = { ...EMPTY_CONTEXT }
    items.value = []
    characters.value = []
    rules.value = []
    dimensions.value = []
    injectedRules.value = []
    editedTexts.value = new Map()
  }

  // ── Auto reload on novel/chapter change ──
  watch([novelId, chapterNum], () => {
    loadContext()
  }, { immediate: true })

  return {
    // state
    loading,
    saving,
    error,
    lastSnapshot,
    ctx,
    items,
    characters,
    rules,
    dimensions,
    injectedRules,
    // derived
    config,
    fullPrompt,
    // actions
    loadContext,
    saveConfig,
    saveSnapshot,
    // mutations
    toggleLock,
    toggleRemove,
    setWeight,
    editItemText,
    toggleCharLock,
    setCharWeight,
    addInjectedRule,
    removeInjectedRule,
    lockAllItems,
    lockAllCharacters,
  }
}

export type UseContextInspectorReturn = ReturnType<typeof useContextInspector>
