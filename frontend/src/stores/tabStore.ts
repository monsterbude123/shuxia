/** 标签页状态管理 — 多文档编辑 tab 栏 + localStorage 会话恢复 */

import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'

// ── 类型 ──

export interface Tab {
  id: string
  title: string
  path: string
  type: 'editor' | 'graph' | 'table' | 'pipeline'
  dirty: boolean
  content: string
  filePath: string | null
  icon?: string
}

// ── 常量 ──

const LS_KEY = 'shuxia-tabs-session'

function generateTabId(): string {
  return `tab-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

function createDefaultTab(): Tab {
  return {
    id: 'tab-default-ch01',
    title: '第1章.md',
    path: '/chapter/1',
    type: 'editor',
    dirty: false,
    content: '',
    filePath: '/chapters/第1章.md',
    icon: 'file-text',
  }
}

function loadSession(): { tabs: Tab[]; activeTabId: string } | null {
  try {
    const raw = localStorage.getItem(LS_KEY)
    if (!raw) return null
    const data = JSON.parse(raw)
    if (data.tabs?.length) return data
    return null
  } catch {
    return null
  }
}

function saveSession(tabs: Tab[], activeTabId: string) {
  try {
    localStorage.setItem(LS_KEY, JSON.stringify({ tabs, activeTabId }))
  } catch {
    // ponytail: localStorage 满时静默失败 | 触发条件: 项目使用 IndexedDB 后再处理
  }
}

// ── Store ──

export const useTabStore = defineStore('tab', () => {
  const session = loadSession()
  const tabs = ref<Tab[]>(session?.tabs ?? [createDefaultTab()])
  const activeTabId = ref<string>(session?.activeTabId ?? tabs.value[0]?.id ?? '')

  const activeTab = computed(() =>
    tabs.value.find(t => t.id === activeTabId.value) || null,
  )

  const dirtyCount = computed(() => tabs.value.filter(t => t.dirty).length)

  // ── 持久化 ──

  watch([tabs, activeTabId], () => {
    saveSession(tabs.value, activeTabId.value)
  }, { deep: true })

  // ── Actions ──

  function openTab(params: {
    title: string
    path: string
    type?: Tab['type']
    content?: string
    filePath?: string
    icon?: string
  }): Tab {
    const existing = tabs.value.find(t => t.path === params.path)
    if (existing) {
      activeTabId.value = existing.id
      return existing
    }
    const tab: Tab = {
      id: generateTabId(),
      title: params.title,
      path: params.path,
      type: params.type || 'editor',
      dirty: false,
      content: params.content || '',
      filePath: params.filePath || null,
      icon: params.icon || 'file-text',
    }
    tabs.value.push(tab)
    activeTabId.value = tab.id
    return tab
  }

  function closeTab(id: string) {
    const idx = tabs.value.findIndex(t => t.id === id)
    if (idx === -1) return
    tabs.value.splice(idx, 1)
    if (activeTabId.value === id) {
      // 优先切到右边，否则左边
      activeTabId.value = tabs.value[Math.min(idx, tabs.value.length - 1)]?.id ?? ''
    }
  }

  function closeOthers(id: string) {
    const keep = tabs.value.find(t => t.id === id)
    if (!keep) return
    tabs.value = [keep]
    activeTabId.value = id
  }

  function closeRight(id: string) {
    const idx = tabs.value.findIndex(t => t.id === id)
    if (idx === -1) return
    tabs.value = tabs.value.slice(0, idx + 1)
    activeTabId.value = id
  }

  function reorderTabs(newOrder: string[]) {
    const map = new Map(tabs.value.map(t => [t.id, t]))
    tabs.value = newOrder
      .map(id => map.get(id))
      .filter((t): t is Tab => !!t)
    // 保留不在 newOrder 中的 tab（追加到末尾）
    for (const tab of map.values()) {
      if (!newOrder.includes(tab.id)) tabs.value.push(tab)
    }
  }

  function markDirty(id: string, dirty = true) {
    const tab = tabs.value.find(t => t.id === id)
    if (tab) tab.dirty = dirty
  }

  function updateContent(id: string, content: string) {
    const tab = tabs.value.find(t => t.id === id)
    if (tab) {
      tab.content = content
      tab.dirty = true
    }
  }

  function setActiveTab(id: string) {
    if (tabs.value.find(t => t.id === id)) {
      activeTabId.value = id
    }
  }

  return {
    tabs,
    activeTabId,
    activeTab,
    dirtyCount,
    openTab,
    closeTab,
    closeOthers,
    closeRight,
    reorderTabs,
    markDirty,
    updateContent,
    setActiveTab,
  }
})
