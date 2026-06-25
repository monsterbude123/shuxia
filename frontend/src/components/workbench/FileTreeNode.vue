<template>
  <div class="ftn-node" :style="{ paddingLeft: depth * 16 + 'px' }">
    <!-- Folder -->
    <div
      v-if="node.type === 'folder'"
      class="ftn-row"
      :class="{ 'ftn-drag-over': dragOverId === node.id }"
      draggable="false"
      @click="toggleExpand"
      @dragover.prevent="onDragOver"
      @dragleave="onDragLeave"
      @drop.prevent="onDrop"
    >
      <span class="ftn-arrow">
        <n-icon :size="12"><component :is="expanded ? ChevronDown : ChevronRight" /></n-icon>
      </span>
      <n-icon :size="14" color="var(--shuxia-warning)">
        <FolderOpen v-if="expanded" />
        <Folder v-else />
      </n-icon>
      <span class="ftn-name">{{ node.name }}</span>
      <span class="ftn-count">{{ node.children?.length || 0 }}</span>
    </div>

    <!-- File -->
    <div
      v-else
      class="ftn-row ftn-file"
      :class="{ 'ftn-active': activeId === node.id }"
      draggable="true"
      @dragstart="onDragStart"
      @click="onFileClick"
      @contextmenu.prevent="onContextMenu"
    >
      <span class="ftn-arrow ftn-arrow-placeholder" />
      <span class="ftn-status-dot" :class="'ftn-status-' + (node.status || 'drafting')" />
      <n-icon :size="14" color="var(--shuxia-text-muted)"><FileText /></n-icon>
      <!-- Inline rename -->
      <input
        v-if="renaming"
        ref="renameInput"
        v-model="renameValue"
        class="ftn-rename-input"
        @blur="commitRename"
        @keydown.enter="commitRename"
        @keydown.escape="renaming = false"
      />
      <span v-else class="ftn-name">{{ node.name }}</span>
      <!-- Tags -->
      <div class="ftn-tags">
        <span
          v-for="(tag, i) in node.tags || []"
          :key="i"
          class="ftn-tag"
          :style="{ background: tagColor(tag) }"
        >
          {{ tag }}
          <button class="ftn-tag-remove" @click.stop="removeTag(i)">&times;</button>
        </span>
        <button
          v-if="(node.tags || []).length < 5"
          class="ftn-tag ftn-tag-add"
          @click.stop="showTagInput = true"
        >+</button>
        <input
          v-if="showTagInput"
          ref="tagInputRef"
          v-model="tagValue"
          class="ftn-tag-input"
          placeholder="标签"
          @blur="addTag"
          @keydown.enter="addTag"
          @keydown.escape="showTagInput = false"
        />
      </div>
    </div>

    <!-- Children (folder expanded) -->
    <div v-if="node.type === 'folder' && expanded && filteredChildren.length" class="ftn-children">
      <FileTreeNode
        v-for="child in filteredChildren"
        :key="child.id"
        :node="child"
        :depth="depth + 1"
        :search-query="searchQuery"
        :active-id="activeId"
        :drag-over-id="dragOverId"
        @select="$emit('select', $event)"
        @open-file="$emit('open-file', $event)"
        @rename="(payload) => $emit('rename', payload)"
        @delete="(payload) => $emit('delete', payload)"
        @copy="(payload) => $emit('copy', payload)"
        @move-file="(payload) => $emit('moveFile', payload)"
        @expand-toggle="(payload) => $emit('expandToggle', payload)"
        @tag-update="(payload) => $emit('tagUpdate', payload)"
        @drag-start="(payload) => $emit('dragStart', payload)"
        @drag-over-id="$emit('dragOverId', $event)"
      />
    </div>

    <!-- Right-click menu -->
    <n-dropdown
      trigger="manual"
      placement="bottom-start"
      :show="showMenu"
      :x="menuX"
      :y="menuY"
      :options="menuOptions"
      :on-clickoutside="closeMenu"
      @select="onMenuSelect"
      to="body"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, watch } from "vue"
import { NDropdown, NIcon } from "naive-ui"
import { ChevronDown, ChevronRight, Folder, FolderOpen, FileText } from "lucide-vue-next"
import type { FileNode } from "./FileTree.vue"

const props = defineProps<{
  node: FileNode
  depth: number
  searchQuery: string
  activeId: string | null
  dragOverId: string | null
}>()

const emit = defineEmits<{
  (e: "select", id: string): void
  (e: "open-file", payload: { id: string; name: string }): void
  (e: "rename", payload: { id: string; name: string }): void
  (e: "delete", id: string): void
  (e: "copy", id: string): void
  (e: "moveFile", payload: { fileId: string; targetFolderId: string }): void
  (e: "expandToggle", id: string): void
  (e: "tagUpdate", payload: { id: string; tags: string[] }): void
  (e: "dragStart", payload: { id: string; type: string }): void
  (e: "dragOverId", id: string | null): void
}>()

const expanded = ref(props.depth < 2)

// --- Expand / Collapse ---
function toggleExpand() {
  expanded.value = !expanded.value
  emit("expandToggle", props.node.id)
}

// --- Single click: select + open file ---
function onFileClick() {
  emit("select", props.node.id)
  emit("open-file", { id: props.node.id, name: props.node.name })
}

// --- Filter children by search ---
const filteredChildren = computed(() => {
  if (!props.node.children) return []
  if (!props.searchQuery) return props.node.children
  return props.node.children.filter((c) => nodeMatchesSearch(c, props.searchQuery))
})

function nodeMatchesSearch(n: FileNode, q: string): boolean {
  const lower = q.toLowerCase()
  if (n.name.toLowerCase().includes(lower)) return true
  if (n.children) return n.children.some((c) => nodeMatchesSearch(c, lower))
  return false
}

// Watch search: auto-expand when query active
watch(
  () => props.searchQuery,
  (q) => {
    if (q && props.node.type === "folder" && filteredChildren.value.length > 0) {
      expanded.value = true
    }
  },
)

// --- Rename ---
const renaming = ref(false)
const renameValue = ref("")
const renameInput = ref<HTMLInputElement | null>(null)

function startRename() {
  renameValue.value = props.node.name
  renaming.value = true
  nextTick(() => renameInput.value?.focus())
}

function commitRename() {
  renaming.value = false
  const trimmed = renameValue.value.trim()
  if (trimmed && trimmed !== props.node.name) {
    emit("rename", { id: props.node.id, name: trimmed })
  }
}

// --- Context Menu ---
const showMenu = ref(false)
const menuX = ref(0)
const menuY = ref(0)

function onContextMenu(e: MouseEvent) {
  menuX.value = e.clientX
  menuY.value = e.clientY
  showMenu.value = true
}

function closeMenu() {
  showMenu.value = false
}

const menuOptions = computed(() => {
  const items: any[] = [
    { label: "📄 新建文件", key: "new-file" },
    { label: "📁 新建文件夹", key: "new-folder" },
    { type: "divider" as const, key: "d1" },
    { label: "✏️ 重命名", key: "rename" },
    { label: "📋 复制", key: "copy" },
    { label: "📦 移动", key: "move" },
    { type: "divider" as const, key: "d2" },
    { label: "🗑 删除", key: "delete" },
  ]
  return items
})

function onMenuSelect(key: string) {
  showMenu.value = false
  switch (key) {
    case "new-file":
      emit("select", props.node.id + "::new-file")
      break
    case "new-folder":
      emit("select", props.node.id + "::new-folder")
      break
    case "rename":
      startRename()
      break
    case "copy":
      emit("copy", props.node.id)
      break
    case "move":
      emit("select", props.node.id + "::move")
      break
    case "delete":
      emit("delete", props.node.id)
      break
  }
}

// --- Tags ---
const showTagInput = ref(false)
const tagValue = ref("")
const tagInputRef = ref<HTMLInputElement | null>(null)

const TAG_PALETTE = [
  "#E74C3C", "#3498DB", "#2ECC71", "#F39C12", "#9B59B6",
  "#1ABC9C", "#E67E22", "#E91E63", "#00BCD4", "#8BC34A",
]

function tagColor(name: string): string {
  let hash = 0
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash)
  }
  return TAG_PALETTE[Math.abs(hash) % TAG_PALETTE.length]
}

function addTag() {
  const val = tagValue.value.trim()
  if (!val) {
    showTagInput.value = false
    return
  }
  const current = [...(props.node.tags || [])]
  if (!current.includes(val)) {
    current.push(val)
    emit("tagUpdate", { id: props.node.id, tags: current })
  }
  tagValue.value = ""
  showTagInput.value = false
}

function removeTag(index: number) {
  const current = [...(props.node.tags || [])]
  current.splice(index, 1)
  emit("tagUpdate", { id: props.node.id, tags: current })
}

// --- Drag & Drop ---
function onDragStart(e: DragEvent) {
  if (props.node.type !== "file") return
  e.dataTransfer!.effectAllowed = "move"
  e.dataTransfer!.setData("text/plain", props.node.id)
  emit("dragStart", { id: props.node.id, type: "file" })
}

function onDragOver(e: DragEvent) {
  if (props.node.type !== "folder") return
  e.dataTransfer!.dropEffect = "move"
  emit("dragOverId", props.node.id)
}

function onDragLeave() {
  emit("dragOverId", null)
}

function onDrop(e: DragEvent) {
  emit("dragOverId", null)
  const fileId = e.dataTransfer!.getData("text/plain")
  if (fileId && props.node.type === "folder") {
    emit("moveFile", { fileId, targetFolderId: props.node.id })
  }
}
</script>

<style scoped>
.ftn-node { user-select: none; }

/* Row */
.ftn-row {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: var(--shuxia-radius-xs);
  cursor: pointer;
  transition: background var(--shuxia-transition-fast);
  min-height: 28px;
}
.ftn-row:hover { background: var(--shuxia-bg-hover); }
.ftn-file:hover { background: var(--shuxia-accent-soft); }
.ftn-active { background: var(--shuxia-accent-soft) !important; }
.ftn-drag-over {
  outline: 2px dashed var(--shuxia-accent);
  outline-offset: -1px;
  background: var(--shuxia-accent-soft);
}

/* Arrow */
.ftn-arrow {
  display: inline-flex; align-items: center; justify-content: center;
  width: 16px; height: 16px; flex-shrink: 0;
  color: var(--shuxia-text-muted);
}
.ftn-arrow-placeholder { visibility: hidden; }

/* Name */
.ftn-name {
  flex: 1; min-width: 0;
  font-size: 13px; color: var(--shuxia-text-primary);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.ftn-count {
  font-size: 11px; color: var(--shuxia-text-muted);
  background: var(--shuxia-bg-elevated); padding: 0 5px;
  border-radius: 8px; line-height: 16px; flex-shrink: 0;
}

/* Status dot */
.ftn-status-dot {
  width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0;
}
.ftn-status-drafting { background: var(--shuxia-warning); }
.ftn-status-completed { background: var(--shuxia-success); }
.ftn-status-reviewing { background: var(--shuxia-error); }

/* Tags */
.ftn-tags {
  display: flex; align-items: center; gap: 3px; flex-shrink: 0;
  margin-left: 4px;
}
.ftn-tag {
  font-size: 10px; color: #fff; padding: 1px 6px;
  border-radius: 8px; line-height: 16px; white-space: nowrap;
  border: none; cursor: default;
  display: inline-flex; align-items: center; gap: 2px;
}
.ftn-tag-remove {
  background: none; border: none; color: inherit;
  font-size: 12px; cursor: pointer; padding: 0; line-height: 1;
  opacity: 0.7;
}
.ftn-tag-remove:hover { opacity: 1; }
.ftn-tag-add {
  background: var(--shuxia-bg-elevated);
  color: var(--shuxia-text-muted);
  font-size: 12px; cursor: pointer; padding: 1px 6px;
  border: 1px dashed var(--shuxia-border);
}
.ftn-tag-add:hover {
  border-color: var(--shuxia-accent);
  color: var(--shuxia-accent);
}
.ftn-tag-input {
  width: 60px; font-size: 11px;
  padding: 1px 4px; border: 1px solid var(--shuxia-accent);
  border-radius: 4px; background: var(--shuxia-bg-surface);
  color: var(--shuxia-text-primary); outline: none;
}

/* Inline rename */
.ftn-rename-input {
  flex: 1; min-width: 0;
  font-size: 13px; padding: 1px 4px;
  border: 1px solid var(--shuxia-accent);
  border-radius: 4px; background: var(--shuxia-bg-surface);
  color: var(--shuxia-text-primary); outline: none;
}

/* Children */
.ftn-children { overflow: hidden; }
</style>
