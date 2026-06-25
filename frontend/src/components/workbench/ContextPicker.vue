<template>
  <div class="cp-root">
    <!-- Header -->
    <div class="cp-header">
      <span class="cp-title">📦 上下文选择</span>
      <div class="cp-header-actions">
        <n-button size="tiny" quaternary @click="selectAll">全选</n-button>
        <n-button size="tiny" quaternary @click="clearAll">清空</n-button>
      </div>
    </div>

    <!-- Search -->
    <div class="cp-search">
      <n-input
        v-model:value="searchQuery"
        placeholder="搜索上下文..."
        size="small"
        clearable
      />
    </div>

    <!-- Groups -->
    <div v-if="filteredGroups.length === 0" class="cp-empty">
      <n-text depth="3" style="font-size:12px">📦 暂无可选上下文</n-text>
    </div>
    <n-collapse v-else :default-expanded-names="allGroupNames" class="cp-collapse">
      <n-collapse-item
        v-for="group in filteredGroups"
        :key="group.key"
        :name="group.key"
      >
        <template #header>
          <span class="cp-group-title">{{ group.icon }} {{ group.label }}</span>
        </template>
        <template #header-extra>
          <span class="cp-group-count">{{ group.checkedCount }}/{{ group.items.length }}</span>
        </template>
        <div class="cp-group-body">
          <div
            v-for="(item, idx) in group.items"
            :key="item.id"
            class="cp-item-row"
            :class="{ 'cp-item-row--dragging': draggingItem?.id === item.id, 'cp-item-row--dragover': dragOverId === item.id }"
            draggable="true"
            @dragstart="onDragStart($event, item, group, idx)"
            @dragover.prevent="onDragOver($event, item)"
            @drop="onDrop($event, item, group, idx)"
            @dragend="onDragEnd"
          >
            <span class="cp-drag-handle" title="拖拽排序">⋮⋮</span>
            <n-checkbox
              :checked="item.checked"
              @update:checked="(v: boolean) => item.checked = v"
              size="small"
            />
            <n-text class="cp-item-label">{{ item.label }}</n-text>
          </div>
        </div>
      </n-collapse-item>
    </n-collapse>

    <!-- Token Estimation -->
    <div class="cp-token-bar">
      <div class="cp-token-label">
        <span>📊 Token 估算</span>
        <span class="cp-token-current">当前选择: 约 {{ estimatedTokens.toLocaleString() }} tokens</span>
      </div>
      <n-progress
        type="line"
        :percentage="Math.min(tokenPercentage, 100)"
        :indicator-placement="'inside'"
        :height="20"
        :border-radius="4"
      />
    </div>

    <!-- Footer -->
    <div class="cp-footer">
      <n-button type="primary" size="small" block @click="onApply">应用上下文</n-button>
      <n-button size="small" block @click="onSaveSnapshot">💾 保存快照</n-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'

// ============================================================
// Types
// ============================================================

interface PickerItem {
  id: string
  label: string
  checked: boolean
  text: string
}

interface PickerGroup {
  key: string
  icon: string
  label: string
  items: PickerItem[]
}

// ============================================================
// 数据（由 API 加载，当前为空初始化）
// ============================================================
// ponytail: 上下文数据应从 getChapterContext / getNovelContext API 加载 | 触发条件: 接入 ContextInspector 后 populate groups | 添加日期: 2026-06-25

const groups = ref<PickerGroup[]>([])

const MAX_TOKENS = 5000

// ============================================================
// Search
// ============================================================

const searchQuery = ref('')

const filteredGroups = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) {
    return groups.value.map(g => ({
      ...g,
      checkedCount: g.items.filter(i => i.checked).length,
    }))
  }
  return groups.value
    .map(g => {
      const filtered = g.items.filter(i =>
        i.label.toLowerCase().includes(q) || i.text.toLowerCase().includes(q),
      )
      return { ...g, items: filtered, checkedCount: filtered.filter(i => i.checked).length }
    })
    .filter(g => g.items.length > 0)
})

const allGroupNames = ['files', 'characters', 'foreshadows', 'worldRules', 'dimensions']

// ============================================================
// Drag & Drop
// ============================================================

interface DragPayload {
  item: PickerItem
  group: PickerGroup
  index: number
}

const draggingItem = ref<PickerItem | null>(null)
let dragPayload: DragPayload | null = null
const dragOverId = ref<string | null>(null)

function onDragStart(e: DragEvent, item: PickerItem, group: PickerGroup, index: number) {
  if (!e.dataTransfer) return
  draggingItem.value = item
  dragPayload = { item, group, index }
  e.dataTransfer.effectAllowed = 'move'
  e.dataTransfer.setData('text/plain', item.id)
}

function onDragOver(_e: DragEvent, item: PickerItem) {
  dragOverId.value = item.id
}

function onDrop(_e: DragEvent, item: PickerItem, group: PickerGroup, targetIndex: number) {
  if (!dragPayload || dragPayload.item.id === item.id) return
  const srcGroup = dragPayload.group
  const srcIndex = dragPayload.index

  // Remove from source
  const [removed] = srcGroup.items.splice(srcIndex, 1)
  // Insert at target
  group.items.splice(targetIndex, 0, removed)

  dragPayload = null
  dragOverId.value = null
}

function onDragEnd() {
  draggingItem.value = null
  dragPayload = null
  dragOverId.value = null
}

// ============================================================
// Selection
// ============================================================

function selectAll() {
  groups.value.forEach(g => g.items.forEach(i => { i.checked = true }))
}

function clearAll() {
  groups.value.forEach(g => g.items.forEach(i => { i.checked = false }))
}

// ============================================================
// Token 估算
// ============================================================

const estimatedTokens = computed(() => {
  let totalChars = 0
  groups.value.forEach(g => {
    g.items.forEach(i => {
      if (i.checked) totalChars += i.text.length
    })
  })
  return Math.round(totalChars * 1.5)
})

const tokenPercentage = computed(() => {
  return Math.round((estimatedTokens.value / MAX_TOKENS) * 100)
})

// ============================================================
// Emit
// ============================================================

const emit = defineEmits<{
  (e: 'apply', payload: { checkedItems: PickerItem[]; groups: Pick<PickerGroup, 'key' | 'label'>[] }): void
  (e: 'save-snapshot'): void
}>()

function onApply() {
  const checkedItems = groups.value.flatMap(g => g.items.filter(i => i.checked))
  const groupInfo = groups.value.map(g => ({ key: g.key, label: g.label }))
  emit('apply', { checkedItems, groups: groupInfo })
}

function onSaveSnapshot() {
  emit('save-snapshot')
}
</script>

<style scoped>
/* ── 根容器 ── */
.cp-root {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
}

/* ── Header ── */
.cp-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px 10px;
  flex-shrink: 0;
}
.cp-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
}
.cp-header-actions {
  display: flex;
  gap: 2px;
}

/* ── Search ── */
.cp-search {
  padding: 0 10px 6px;
  flex-shrink: 0;
}

/* ── Collapse ── */
.cp-collapse {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

.cp-group-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
}

.cp-group-count {
  font-size: 11px;
  color: var(--shuxia-text-muted);
}

.cp-group-body {
  padding: 2px 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

/* ── 空状态 ── */
.cp-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 120px;
}

/* ── Item Row ── */
.cp-item-row {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 3px 4px;
  border-radius: var(--shuxia-radius-xs);
  transition: background var(--shuxia-transition-fast);
  cursor: default;
}
.cp-item-row:hover {
  background: var(--shuxia-bg-hover);
}
.cp-item-row--dragging {
  opacity: 0.4;
}
.cp-item-row--dragover {
  background: var(--shuxia-accent-soft);
}

.cp-drag-handle {
  cursor: grab;
  color: var(--shuxia-text-muted);
  font-size: 12px;
  letter-spacing: -2px;
  flex-shrink: 0;
  user-select: none;
  padding: 0 2px;
}
.cp-drag-handle:active {
  cursor: grabbing;
}

.cp-item-label {
  font-size: 12px;
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ── Token Bar ── */
.cp-token-bar {
  padding: 10px 12px;
  border-top: 1px solid var(--shuxia-border);
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.cp-token-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 11px;
  color: var(--shuxia-text-secondary);
}
.cp-token-current {
  font-family: var(--shuxia-font-mono);
  font-size: 11px;
  color: var(--shuxia-text-muted);
}

/* ── Footer ── */
.cp-footer {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px 12px;
  border-top: 1px solid var(--shuxia-border);
  flex-shrink: 0;
}

/* ── Deep 覆盖 naive-ui collapse 样式 ── */
:deep(.n-collapse-item__header) {
  padding: 6px 10px;
  font-size: 12px;
}

:deep(.n-collapse-item__content-inner) {
  padding: 4px 10px 8px;
}
</style>
