/** 上下文配置状态管理 — 角色锁定 + 权重 + 伏笔移除 + 规则注入 + 快照 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

// ── 类型 ──

export interface ContextSnapshot {
  id: string
  name: string
  createdAt: string
  lockedCharacters: Record<string, boolean>
  weights: Record<string, number>
  removedForeshadows: string[]
  injectedRules: string[]
  manualDocs: string[]
}

// ── 空初始化（数据由 ContextInspector API 加载） ──
// ponytail: 角色锁定和权重数据应从 getChapterContext API 加载 | 触发条件: 接入 ContextInspector 后 populate | 添加日期: 2026-06-25

function defaultLockedCharacters(): Record<string, boolean> {
  return {}
}

function defaultWeights(): Record<string, number> {
  return {}
}

// ── Store ──

export const useContextStore = defineStore('context', () => {
  // ── 状态 ──

  const lockedCharacters = ref<Record<string, boolean>>(defaultLockedCharacters())
  const weights = ref<Record<string, number>>(defaultWeights())
  const removedForeshadows = ref<string[]>([])
  const injectedRules = ref<string[]>([])
  const manualDocs = ref<string[]>([])
  const snapshots = ref<ContextSnapshot[]>([])

  // ── 计算 ──

  const lockedList = computed(() =>
    Object.entries(lockedCharacters.value)
      .filter(([, locked]) => locked)
      .map(([name]) => name),
  )

  const activeInjections = computed(() => injectedRules.value)

  // ── Actions ──

  function toggleLock(characterName: string) {
    lockedCharacters.value[characterName] = !lockedCharacters.value[characterName]
  }

  function setWeight(key: string, value: number) {
    weights.value[key] = Math.max(0, Math.min(1, value))
  }

  function removeItem(type: 'foreshadow' | 'injection' | 'doc', id: string) {
    switch (type) {
      case 'foreshadow':
        removedForeshadows.value = removedForeshadows.value.filter(f => f !== id)
        break
      case 'injection':
        injectedRules.value = injectedRules.value.filter(r => r !== id)
        break
      case 'doc':
        manualDocs.value = manualDocs.value.filter(d => d !== id)
        break
    }
  }

  function addInjection(injectType: 'rule' | 'doc', value: string) {
    if (!value.trim()) return
    if (injectType === 'rule') {
      if (!injectedRules.value.includes(value)) {
        injectedRules.value.push(value)
      }
    } else {
      if (!manualDocs.value.includes(value)) {
        manualDocs.value.push(value)
      }
    }
  }

  function removeInjection(injectType: 'rule' | 'doc', index: number) {
    if (injectType === 'rule') {
      injectedRules.value.splice(index, 1)
    } else {
      manualDocs.value.splice(index, 1)
    }
  }

  function saveSnapshot(name: string): ContextSnapshot {
    const snapshot: ContextSnapshot = {
      id: `snap-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      name,
      createdAt: new Date().toISOString(),
      lockedCharacters: { ...lockedCharacters.value },
      weights: { ...weights.value },
      removedForeshadows: [...removedForeshadows.value],
      injectedRules: [...injectedRules.value],
      manualDocs: [...manualDocs.value],
    }
    snapshots.value.push(snapshot)
    return snapshot
  }

  function loadSnapshot(id: string): boolean {
    const snap = snapshots.value.find(s => s.id === id)
    if (!snap) return false
    lockedCharacters.value = { ...snap.lockedCharacters }
    weights.value = { ...snap.weights }
    removedForeshadows.value = [...snap.removedForeshadows]
    injectedRules.value = [...snap.injectedRules]
    manualDocs.value = [...snap.manualDocs]
    return true
  }

  function deleteSnapshot(id: string) {
    snapshots.value = snapshots.value.filter(s => s.id !== id)
  }

  function resetToDefaults() {
    lockedCharacters.value = defaultLockedCharacters()
    weights.value = defaultWeights()
    removedForeshadows.value = []
    injectedRules.value = []
    manualDocs.value = []
  }

  return {
    lockedCharacters,
    weights,
    removedForeshadows,
    injectedRules,
    manualDocs,
    snapshots,
    lockedList,
    activeInjections,
    toggleLock,
    setWeight,
    removeItem,
    addInjection,
    removeInjection,
    saveSnapshot,
    loadSnapshot,
    deleteSnapshot,
    resetToDefaults,
  }
})
