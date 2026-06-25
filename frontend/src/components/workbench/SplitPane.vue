<template>
  <div class="sp-root" ref="rootRef">
    <!-- Left Pane -->
    <div
      class="sp-pane sp-pane--left"
      :style="{ flex: `0 0 ${leftPercent}%` }"
    >
      <TabBar
        :tabs="leftTabs"
        :active-id="leftActiveId"
        :split-mode="true"
        @select="(id) => emit('left-select', id)"
        @close="(id) => emit('left-close', id)"
        @close-others="(id) => emit('left-close-others', id)"
        @close-right="(id) => emit('left-close-right', id)"
        @split="emit('close-split')"
        @close-split="emit('close-split')"
        @reorder="(p) => emit('left-reorder', p)"
      />
      <div class="sp-pane-content">
        <slot name="left" />
        <div v-if="!$slots.left" class="sp-pane-empty">
          <span class="sp-pane-empty-text">左侧面板 — 拖拽文件至此打开</span>
        </div>
      </div>
    </div>

    <!-- Divider -->
    <div
      class="sp-divider"
      :class="{ 'sp-divider--active': dragging }"
      @mousedown="onDividerMouseDown"
    >
      <div class="sp-divider-line" />
    </div>

    <!-- Right Pane -->
    <div
      class="sp-pane sp-pane--right"
      :style="{ flex: `0 0 ${100 - leftPercent}%` }"
    >
      <TabBar
        :tabs="rightTabs"
        :active-id="rightActiveId"
        :split-mode="true"
        @select="(id) => emit('right-select', id)"
        @close="(id) => emit('right-close', id)"
        @close-others="(id) => emit('right-close-others', id)"
        @close-right="(id) => emit('right-close-right', id)"
        @split="emit('close-split')"
        @close-split="emit('close-split')"
        @reorder="(p) => emit('right-reorder', p)"
      />
      <div class="sp-pane-content">
        <slot name="right" />
        <div v-if="!$slots.right" class="sp-pane-empty">
          <span class="sp-pane-empty-text">右侧面板 — 拖拽文件至此打开</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onUnmounted } from "vue"
import TabBar from "./TabBar.vue"
import type { Tab } from "./TabBar.vue"

// ── Props ──
const props = withDefaults(
  defineProps<{
    leftTabs: Tab[]
    rightTabs: Tab[]
    leftActiveId: string | null
    rightActiveId: string | null
    splitRatio?: number
  }>(),
  {
    leftActiveId: null,
    rightActiveId: null,
    splitRatio: 0.5,
  },
)

// ── Emits ──
const emit = defineEmits<{
  // Left pane events
  (e: "left-select", id: string): void
  (e: "left-close", id: string): void
  (e: "left-close-others", id: string): void
  (e: "left-close-right", id: string): void
  (e: "left-reorder", payload: { fromIndex: number; toIndex: number }): void
  // Right pane events
  (e: "right-select", id: string): void
  (e: "right-close", id: string): void
  (e: "right-close-others", id: string): void
  (e: "right-close-right", id: string): void
  (e: "right-reorder", payload: { fromIndex: number; toIndex: number }): void
  // Split control
  (e: "close-split"): void
}>()

// ── Split ratio state ──
const rootRef = ref<HTMLElement | null>(null)
const dragging = ref(false)
const _splitRatio = ref(props.splitRatio)

const leftPercent = computed(() => {
  // Clamp to 0-100
  return Math.max(0, Math.min(100, _splitRatio.value * 100))
})

// ── Divider drag ──
const EDGE_THRESHOLD = 0.08 // 8% — close split if dragged past this

function onDividerMouseDown(e: MouseEvent) {
  e.preventDefault()
  dragging.value = true

  const root = rootRef.value
  if (!root) return
  const rootRect = root.getBoundingClientRect()
  const rootWidth = rootRect.width

  const onMove = (ev: MouseEvent) => {
    if (!dragging.value) return
    const offsetX = ev.clientX - rootRect.left
    let ratio = offsetX / rootWidth

    // Auto-close at edges
    if (ratio < EDGE_THRESHOLD || ratio > 1 - EDGE_THRESHOLD) {
      stopDrag()
      emit("close-split")
      return
    }

    _splitRatio.value = Math.max(0.1, Math.min(0.9, ratio))
  }

  const onUp = () => {
    stopDrag()
  }

  function stopDrag() {
    dragging.value = false
    document.removeEventListener("mousemove", onMove)
    document.removeEventListener("mouseup", onUp)
  }

  document.addEventListener("mousemove", onMove)
  document.addEventListener("mouseup", onUp)
}

onUnmounted(() => {
  dragging.value = false
})
</script>

<style scoped>
.sp-root {
  display: flex;
  height: 100%;
  overflow: hidden;
  position: relative;
}

/* ── Panes ── */
.sp-pane {
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
  background: var(--shuxia-bg-surface);
}

.sp-pane--left {
  border-right: 1px solid var(--shuxia-border);
}

.sp-pane--right {
  border-left: 1px solid var(--shuxia-border);
}

.sp-pane-content {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
}

.sp-pane-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 120px;
}

.sp-pane-empty-text {
  font-size: var(--font-sm, 12px);
  color: var(--shuxia-text-muted);
  font-style: italic;
}

/* ── Divider ── */
.sp-divider {
  width: 4px;
  flex-shrink: 0;
  cursor: col-resize;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  transition: background var(--shuxia-transition-fast, 150ms ease);
  z-index: 10;
  /* ponytail: 分隔条拖拽用原生 mousedown 实现 | 触发条件: 需要更复杂的拖拽交互时考虑 pointer-events 方案 | 添加日期: 2026-06-24 */
}

.sp-divider:hover,
.sp-divider--active {
  background: var(--shuxia-accent);
}

.sp-divider-line {
  width: 1px;
  height: 100%;
  background: var(--shuxia-border);
  transition: opacity var(--shuxia-transition-fast, 150ms ease);
}

.sp-divider:hover .sp-divider-line,
.sp-divider--active .sp-divider-line {
  opacity: 0;
}
</style>
