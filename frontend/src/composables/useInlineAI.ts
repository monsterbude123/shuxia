/** Inline AI 编辑 Composable — 选中文本 → AI 改写 → Diff 预览 → 接受/拒绝 */

import { ref, computed } from 'vue'

// ── 类型 ──

export interface DiffSuggestion {
  id: string
  originalText: string
  suggestedText: string
  instruction: string
  agentId: string | null
  agentName: string
  createdAt: string
  /** 手动编辑后标记为过期 */
  expired: boolean
}

export interface InlineAIState {
  isPending: boolean
  currentDiff: DiffSuggestion | null
  isEditing: boolean
}

// ── 常量 ──

function generateDiffId(): string {
  return `diff-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

// ponytail: 简单 sleep | 触发条件: 需要精确计时时换用 performance.now | 添加日期: 2026-06-25
function delay(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

// ── Composable ──

export function useInlineAI() {
  const isPending = ref(false)
  const currentDiff = ref<DiffSuggestion | null>(null)
  const isEditing = ref(false)
  /** Undo stack: records accepted diffs for Ctrl+Z revert */
  const undoStack = ref<DiffSuggestion[]>([])

  // ── 手动编辑检测 ──

  /** 当用户手动修改编辑器文本时调用，标记当前 diff 过期 */
  function markEditing() {
    isEditing.value = true
    if (currentDiff.value && !currentDiff.value.expired) {
      currentDiff.value = { ...currentDiff.value, expired: true }
    }
  }

  /** 重置编辑状态（接受/拒绝 diff 后调用） */
  function clearEditing() {
    isEditing.value = false
  }

  // ── Actions ──

  /**
   * 发起 AI 编辑请求
   * 单 pending diff 保护：isPending=true 时拦截新的 requestEdit
   */
  async function requestEdit(
    selectedText: string,
    instruction: string,
    agentId?: string,
  ): Promise<DiffSuggestion | null> {
    if (isPending.value) {
      // ponytail: 静默忽略并发请求 | 触发条件: 引入队列后可并发处理 | 添加日期: 2026-06-25
      return null
    }
    if (!selectedText.trim()) return null

    isPending.value = true
    currentDiff.value = null
    isEditing.value = false

    // ponytail: useInlineAI 未被 EditorView 使用（EditorView 已直连 inlineEditStream SSE）
    // 保留此 composable 用于未来独立场景引用 | 触发条件: 需要独立 inline AI 时接入真实 API | 添加日期: 2026-06-25
    await delay(600)

    const diff: DiffSuggestion = {
      id: generateDiffId(),
      originalText: selectedText,
      suggestedText: selectedText,
      instruction,
      agentId: agentId || null,
      agentName: agentId || '默认 Agent',
      createdAt: new Date().toISOString(),
      expired: false,
    }

    currentDiff.value = diff
    isPending.value = false
    return diff
  }

  /** 接受 diff 建议，返回建议文本 */
  function acceptDiff(): string | null {
    const diff = currentDiff.value
    if (!diff || diff.expired) return null
    const text = diff.suggestedText
    // Push to undo stack before clearing
    undoStack.value.push({ ...diff })
    // Limit undo stack to 50 entries
    if (undoStack.value.length > 50) undoStack.value.shift()
    currentDiff.value = null
    isPending.value = false
    isEditing.value = false
    return text
  }

  /** Undo last accepted AI diff, returns original text to restore */
  function undoLastDiff(): { originalText: string; diffId: string } | null {
    const last = undoStack.value.pop()
    if (!last) return null
    return { originalText: last.originalText, diffId: last.id }
  }

  /** Check if undo is available */
  const canUndo = computed(() => undoStack.value.length > 0)

  /** 拒绝 diff 建议 */
  function rejectDiff() {
    currentDiff.value = null
    isPending.value = false
    isEditing.value = false
  }

  /** 重置所有状态 */
  function reset() {
    isPending.value = false
    currentDiff.value = null
    isEditing.value = false
  }

  return {
    // 状态
    isPending,
    currentDiff,
    isEditing,
    undoStack,
    canUndo,
    // 编辑检测
    markEditing,
    clearEditing,
    // 操作
    requestEdit,
    acceptDiff,
    undoLastDiff,
    rejectDiff,
    reset,
  }
}
