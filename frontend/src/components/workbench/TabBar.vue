<template>
  <div class="tb-root">
    <div ref="tabsWrapRef" class="tb-tabs">
      <div
        v-for="tab in effectiveTabs"
        :key="tab.id"
        class="tb-tab"
        :class="{
          'tb-tab--active': tab.id === effectiveActiveId,
          'tb-tab--drag-over': dragOverId === tab.id && dragOverId !== dragSrcId,
        }"
        :draggable="true"
        @click="emit('select', tab.id)"
        @contextmenu.prevent="onContextMenu($event, tab)"
        @dragstart="onDragStart($event, tab)"
        @dragover.prevent="onDragOver($event, tab)"
        @dragenter.prevent
        @dragleave="onDragLeave"
        @drop="onDrop($event, tab)"
        @dragend="onDragEnd"
      >
        <span class="tb-tab-type">{{ typeIcon(tab.type) }}</span>
        <span class="tb-tab-title">{{ tab.title }}</span>
        <span v-if="tab.dirty" class="tb-tab-dot" title="未保存" />
        <button
          class="tb-tab-close"
          @click.stop="handleClose(tab.id)"
          title="关闭"
        >&times;</button>
      </div>
    </div>

    <div class="tb-actions">
      <!-- 视图切换按钮组 -->
      <div v-if="activeTab" class="tb-view-switch">
        <button
          v-for="vt in viewTypes"
          :key="vt.type"
          class="tb-action-btn"
          :class="{ 'tb-action-btn--active': activeTab.type === vt.type }"
          :title="vt.label"
          @click.stop="emit('switch-view', { tabId: activeTab.id, type: vt.type })"
        >{{ vt.icon }}</button>
      </div>
      <span v-if="activeTab" class="tb-actions-divider" />
      <button
        class="tb-action-btn"
        title="分屏 (Ctrl+\\)"
        @click="emit('split')"
      >⬜</button>
    </div>

    <n-dropdown
      trigger="manual"
      :show="ctxMenu.show"
      :options="ctxMenu.options"
      :x="ctxMenu.x"
      :y="ctxMenu.y"
      @select="onCtxMenuSelect"
      @clickoutside="ctxMenu.show = false"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from "vue"
import { NDropdown } from "naive-ui"

// ── Types ──
export interface Tab {
  id: string
  title: string
  type: "editor" | "graph" | "table" | "pipeline"
  filePath?: string
  dirty: boolean
  viewState?: any
}

// ── Store ──
import { useTabStore } from "@/stores/tabStore"
const tabStore = useTabStore()

// ── Props ──
const props = withDefaults(
  defineProps<{
    tabs?: Tab[]
    activeId?: string | null
    splitMode?: boolean
  }>(),
  {
    tabs: () => [],
    activeId: () => null,
    splitMode: false,
  },
)

// ── Emits ──
const emit = defineEmits<{
  (e: "select", id: string): void
  (e: "close", id: string): void
  (e: "close-others", id: string): void
  (e: "close-right", id: string): void
  (e: "split"): void
  (e: "close-split"): void
  (e: "reorder", payload: { fromIndex: number; toIndex: number }): void
  (e: "switch-view", payload: { tabId: string; type: Tab["type"] }): void
}>()

// ── View switch types ──
const viewTypes: Array<{ type: Tab["type"]; icon: string; label: string }> = [
  { type: "editor", icon: "📝", label: "编辑视图" },
  { type: "graph", icon: "🔗", label: "关系图视图" },
  { type: "table", icon: "📊", label: "数据表视图" },
  { type: "pipeline", icon: "🔧", label: "管线视图" },
]

// ── Effective values (fallback to store when props not passed) ──
const effectiveTabs = computed(() =>
  props.tabs && props.tabs.length > 0 ? props.tabs : tabStore.tabs,
)
const effectiveActiveId = computed(() =>
  props.activeId ?? tabStore.activeTabId,
)

// ── Active tab computed ──
const activeTab = computed(() =>
  effectiveTabs.value.find((t) => t.id === effectiveActiveId.value) ?? null,
)

// ── Type icon ──
function typeIcon(type: Tab["type"]): string {
  const map: Record<Tab["type"], string> = {
    editor: "📝",
    graph: "🔗",
    table: "📊",
    pipeline: "🔧",
  }
  return map[type] || "📄"
}

// ── Close ──
function handleClose(id: string) {
  emit("close", id)
}

// ── Context menu ──
const ctxMenu = reactive<{
  show: boolean
  x: number
  y: number
  options: Array<{ label: string; key: string }>
  tabId: string | null
}>({
  show: false,
  x: 0,
  y: 0,
  options: [],
  tabId: null,
})

function onContextMenu(e: MouseEvent, tab: Tab) {
  ctxMenu.show = false
  ctxMenu.tabId = tab.id
  ctxMenu.x = e.clientX
  ctxMenu.y = e.clientY

  const items: Array<{ label: string; key: string }> = [
    { label: "关闭", key: "close" },
    { label: "关闭其他", key: "close-others" },
    { label: "关闭右侧", key: "close-right" },
    { label: "分屏（左右）", key: "split" },
  ]

  if (props.splitMode) {
    items.push({ label: "关闭分屏", key: "close-split" })
  }

  // 使用 nextTick 延迟显示，避免 clickoutside 立即关闭
  void Promise.resolve().then(() => {
    ctxMenu.options = items
    ctxMenu.show = true
  })
}

function onCtxMenuSelect(key: string) {
  ctxMenu.show = false
  const tabId = ctxMenu.tabId
  if (!tabId) return

  switch (key) {
    case "close":
      emit("close", tabId)
      break
    case "close-others":
      emit("close-others", tabId)
      break
    case "close-right":
      emit("close-right", tabId)
      break
    case "split":
      emit("split")
      break
    case "close-split":
      emit("close-split")
      break
  }
}

// ── Drag & Drop ──
const tabsWrapRef = ref<HTMLElement | null>(null)
const dragSrcId = ref<string | null>(null)
const dragSrcIndex = ref(-1)
const dragOverId = ref<string | null>(null)

function onDragStart(e: DragEvent, tab: Tab) {
  dragSrcId.value = tab.id
  dragSrcIndex.value = effectiveTabs.value.findIndex((t) => t.id === tab.id)
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = "move"
    e.dataTransfer.setData("text/plain", tab.id)
  }
}

function onDragOver(_e: DragEvent, tab: Tab) {
  if (dragSrcId.value === null) return
  if (tab.id !== dragSrcId.value) {
    dragOverId.value = tab.id
  }
}

function onDragLeave() {
  dragOverId.value = null
}

function onDrop(_e: DragEvent, tab: Tab) {
  if (dragSrcId.value === null || dragSrcIndex.value === -1) return
  const toIndex = effectiveTabs.value.findIndex((t) => t.id === tab.id)
  if (toIndex === -1 || toIndex === dragSrcIndex.value) return

  emit("reorder", {
    fromIndex: dragSrcIndex.value,
    toIndex,
  })
}

function onDragEnd() {
  dragSrcId.value = null
  dragSrcIndex.value = -1
  dragOverId.value = null
}
</script>

<style scoped>
.tb-root {
  height: 36px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  background: var(--shuxia-bg-elevated);
  border-bottom: 1px solid var(--shuxia-border);
  padding: 0 6px;
  user-select: none;
}

/* ── Tabs ── */
.tb-tabs {
  display: flex;
  align-items: center;
  gap: 2px;
  overflow-x: auto;
  flex: 1;
  min-width: 0;
  height: 100%;
}
.tb-tabs::-webkit-scrollbar {
  height: 0;
}

.tb-tab {
  height: 30px;
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 0 8px;
  font-size: var(--font-sm, 12px);
  color: var(--shuxia-text-secondary);
  background: transparent;
  border: none;
  border-radius: var(--shuxia-radius-sm, 6px);
  cursor: pointer;
  white-space: nowrap;
  transition:
    background var(--shuxia-transition-fast, 150ms ease),
    color var(--shuxia-transition-fast, 150ms ease);
  position: relative;
  /* ponytail: bottom border for active via pseudo-element, VS Code style | 触发条件: 需要更多 active 装饰时改用 Box 组件 | 添加日期: 2026-06-24 */
}

.tb-tab:hover {
  background: var(--shuxia-bg-hover);
}

.tb-tab--active {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-surface);
}
.tb-tab--active::after {
  content: "";
  position: absolute;
  bottom: -1px;
  left: 8px;
  right: 8px;
  height: 2px;
  background: var(--shuxia-accent);
  border-radius: 1px 1px 0 0;
}

.tb-tab--drag-over {
  background: var(--shuxia-accent-soft);
}

.tb-tab-type {
  font-size: 13px;
  line-height: 1;
  flex-shrink: 0;
}

.tb-tab-title {
  overflow: hidden;
  text-overflow: ellipsis;
}

.tb-tab-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--shuxia-warning, #f59e0b);
  flex-shrink: 0;
}

.tb-tab-close {
  width: 16px;
  height: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: 3px;
  color: var(--shuxia-text-muted);
  font-size: 14px;
  cursor: pointer;
  line-height: 1;
  flex-shrink: 0;
  opacity: 0;
  transition:
    opacity var(--shuxia-transition-fast, 150ms ease),
    color var(--shuxia-transition-fast, 150ms ease);
}

.tb-tab:hover .tb-tab-close,
.tb-tab--active .tb-tab-close {
  opacity: 1;
}

.tb-tab-close:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
}

/* ── Actions ── */
.tb-actions {
  display: flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
  margin-left: 4px;
}

.tb-action-btn {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--shuxia-radius-xs, 4px);
  color: var(--shuxia-text-muted);
  font-size: 13px;
  cursor: pointer;
}

.tb-action-btn:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
}

.tb-action-btn--active {
  color: var(--shuxia-accent);
  background: var(--shuxia-accent-soft);
}

.tb-view-switch {
  display: flex;
  align-items: center;
  gap: 1px;
}

.tb-actions-divider {
  width: 1px;
  height: 16px;
  background: var(--shuxia-border);
  margin: 0 4px;
  flex-shrink: 0;
}
</style>
