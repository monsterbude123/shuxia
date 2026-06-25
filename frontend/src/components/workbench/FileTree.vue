<template>
  <div class="file-tree">
    <!-- Top Bar -->
    <div class="ft-topbar">
      <div class="ft-topbar-left">
        <n-icon :size="16" color="var(--shuxia-warning)"><FolderTree /></n-icon>
        <span class="ft-title">📁 文件归档</span>
      </div>
      <div class="ft-topbar-right">
        <n-button size="tiny" quaternary :disabled="!novelId || loading" @click="loadTree" title="刷新">
          <template #icon><n-icon :size="14"><RefreshCw /></n-icon></template>
        </n-button>
        <n-button size="tiny" quaternary :disabled="!novelId" @click="createRootItem('folder')">
          <template #icon><n-icon :size="14"><FolderPlus /></n-icon></template>
          新建
        </n-button>
      </div>
    </div>

    <!-- Search -->
    <div class="ft-search">
      <n-input
        v-model:value="searchQuery"
        size="small"
        placeholder="搜索文件…"
        clearable
      >
        <template #prefix>
          <n-icon :size="14"><Search /></n-icon>
        </template>
      </n-input>
    </div>

    <!-- Tree -->
    <n-scrollbar class="ft-scroll">
      <!-- Loading -->
      <div v-if="loading" class="ft-state">
        <n-spin size="small" />
        <span class="ft-state-text">加载中…</span>
      </div>
      <!-- Error -->
      <div v-else-if="error" class="ft-state">
        <span class="ft-state-text ft-error-text">{{ error }}</span>
        <n-button size="tiny" @click="loadTree">重试</n-button>
      </div>
      <!-- No novel -->
      <div v-else-if="!novelId" class="ft-state">
        <n-empty description="请先选择作品" size="small" />
      </div>
      <!-- Empty tree -->
      <div v-else-if="filteredRoots.length === 0 && !searchQuery" class="ft-state">
        <n-empty description="暂无文件，点击「新建」开始" size="small" />
      </div>
      <!-- Search no match -->
      <div v-else-if="filteredRoots.length === 0 && searchQuery" class="ft-empty">
        <n-empty description="无匹配文件" size="small" />
      </div>
      <!-- Tree nodes -->
      <FileTreeNode
        v-else
        v-for="node in filteredRoots"
        :key="node.id"
        :node="node"
        :depth="0"
        :search-query="searchQuery"
        :active-id="activeId"
        :drag-over-id="dragOverId"
        @select="onSelect"
        @open-file="onOpenFile"
        @rename="onRename"
        @delete="onDelete"
        @copy="onCopy"
        @move-file="onMoveFile"
        @expand-toggle="onExpandToggle"
        @tag-update="onTagUpdate"
        @drag-start="onDragStart"
        @drag-over-id="onDragOverId"
      />
    </n-scrollbar>

    <!-- Create Modal -->
    <n-modal v-model:show="showCreate" preset="card" title="新建" size="small">
      <div class="ft-modal-body">
        <n-input v-model:value="createName" placeholder="名称" size="small" autofocus
          @keydown.enter="commitCreate" />
      </div>
      <template #footer>
        <n-space justify="end">
          <n-button size="small" @click="showCreate = false">取消</n-button>
          <n-button size="small" type="primary" :loading="submitting" :disabled="!createName.trim()" @click="commitCreate">确定</n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- Move Modal -->
    <n-modal v-model:show="showMove" preset="card" title="移动到" size="small">
      <div class="ft-modal-body">
        <n-tree
          :data="folderTreeOptions"
          :selected-keys="moveTarget ? [moveTarget] : []"
          block-line
          @update:selected-keys="(keys: string[]) => moveTarget = keys[0] || null"
        />
      </div>
      <template #footer>
        <n-space justify="end">
          <n-button size="small" @click="showMove = false">取消</n-button>
          <n-button size="small" type="primary" :loading="submitting" :disabled="!moveTarget" @click="commitMove">确定</n-button>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, nextTick, watch } from "vue"
import {
  NButton, NIcon, NInput, NScrollbar, NEmpty, NModal, NSpace, NTree, NSpin, useMessage,
} from "naive-ui"
import type { TreeOption } from "naive-ui"
import { FolderTree, FolderPlus, Search, RefreshCw } from "lucide-vue-next"
import FileTreeNode from "./FileTreeNode.vue"
import {
  getFileTree, createFileNode, updateFileNode, deleteFileNode, moveFileNode,
  type FileNode as ApiFileNode,
} from "../../api/writing"

// --- Props ---
const props = withDefaults(defineProps<{
  novelId?: string
}>(), { novelId: "" })

const message = useMessage()

// --- Emit to parent (e.g. WorkbenchLayout) ---
const emit = defineEmits<{
  (e: "open-file", payload: { id: string; name: string }): void
}>()

// --- Types ---
// 本地视图模型（保留 type/status/tags 以兼容 FileTreeNode；meta/parent_id 用于回写 API）
export interface FileNode {
  id: string
  name: string
  type: "file" | "folder"
  status?: "drafting" | "completed" | "reviewing"
  tags?: string[]
  children?: FileNode[]
  meta?: Record<string, unknown>
  parent_id?: string | null
}

// --- API → 视图模型映射 ---
function mapApiNode(n: ApiFileNode): FileNode {
  const meta = (n.meta || {}) as Record<string, any>
  return {
    id: n.id,
    name: n.name,
    type: n.kind,
    status: meta.status || "drafting",
    tags: Array.isArray(meta.tags) ? meta.tags : [],
    meta: n.meta || {},
    parent_id: n.parent_id ?? null,
    children: (n.children || []).map(mapApiNode),
  }
}

// --- State ---
const tree = reactive<FileNode[]>([])
const searchQuery = ref("")
const activeId = ref<string | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const submitting = ref(false)

// --- Load tree from API ---
async function loadTree() {
  if (!props.novelId) {
    tree.splice(0, tree.length)
    return
  }
  loading.value = true
  error.value = null
  try {
    const res = await getFileTree(props.novelId)
    const mapped = (res.data || []).map(mapApiNode)
    tree.splice(0, tree.length, ...mapped)
  } catch (e: any) {
    error.value = e?.message || "加载文件树失败"
  } finally {
    loading.value = false
  }
}

watch(() => props.novelId, () => loadTree(), { immediate: true })

// --- Drag ---
const dragOverId = ref<string | null>(null)
function onDragOverId(id: string | null) { dragOverId.value = id }

// --- Expand tracking ---
const expandedIds = ref<Set<string>>(new Set())

function onExpandToggle(id: string) {
  if (expandedIds.value.has(id)) {
    expandedIds.value.delete(id)
  } else {
    expandedIds.value.add(id)
  }
}

// --- Filtered roots ---
const filteredRoots = computed(() => {
  if (!searchQuery.value) return tree
  return tree.filter((n) => nodeMatchesSearch(n, searchQuery.value))
})

function nodeMatchesSearch(n: FileNode, q: string): boolean {
  const lower = q.toLowerCase()
  if (n.name.toLowerCase().includes(lower)) return true
  if (n.children) return n.children.some((c) => nodeMatchesSearch(c, lower))
  return false
}

// --- Node lookup helpers ---
function findNode(nodes: FileNode[], id: string): FileNode | null {
  for (const n of nodes) {
    if (n.id === id) return n
    if (n.children) {
      const found = findNode(n.children, id)
      if (found) return found
    }
  }
  return null
}

// 判断 folderId 是否位于 ancestorId 的子树中（用于防止循环移动）
function isInSubtree(rootNodes: FileNode[], folderId: string, ancestorId: string): boolean {
  const ancestor = findNode(rootNodes, ancestorId)
  if (!ancestor?.children) return false
  for (const child of ancestor.children) {
    if (child.id === folderId) return true
    if (isInSubtree(rootNodes, folderId, child.id)) return true
  }
  return false
}

// --- Create ---
const showCreate = ref(false)
const createName = ref("")
const createContext = ref<{ parentId: string; type: "file" | "folder" }>({ parentId: "", type: "file" })

function createRootItem(type: "file" | "folder") {
  createContext.value = { parentId: "", type }
  createName.value = type === "file" ? "新文件.md" : "新文件夹"
  showCreate.value = true
}

function createChildItem(parentId: string, type: "file" | "folder") {
  createContext.value = { parentId, type }
  createName.value = type === "file" ? "新文件.md" : "新文件夹"
  showCreate.value = true
  nextTick(() => {
    const input = document.querySelector(".ft-modal-body input") as HTMLInputElement
    input?.focus()
  })
}

async function commitCreate() {
  const name = createName.value.trim()
  if (!name || !props.novelId) return
  const type = createContext.value.type
  const parentId = createContext.value.parentId || null
  submitting.value = true
  try {
    await createFileNode(props.novelId, {
      name,
      parent_id: parentId,
      kind: type,
      meta: type === "file" ? { status: "drafting", tags: [] } : undefined,
    })
    message.success("已创建")
    showCreate.value = false
    await loadTree()
  } catch {
    // 错误已由 axios 拦截器全局上报
  } finally {
    submitting.value = false
  }
}

// --- Rename (乐观更新，失败回退) ---
async function onRename(payload: { id: string; name: string }) {
  if (!props.novelId) return
  const node = findNode(tree, payload.id)
  if (!node) return
  const prevName = node.name
  node.name = payload.name
  try {
    await updateFileNode(props.novelId, payload.id, { name: payload.name })
  } catch {
    node.name = prevName
    // 错误已由 axios 拦截器全局上报
  }
}

// --- Delete ---
async function onDelete(id: string) {
  if (!props.novelId) return
  submitting.value = true
  try {
    await deleteFileNode(props.novelId, id)
    message.success("已删除")
    await loadTree()
  } catch {
    // 全局上报
  } finally {
    submitting.value = false
  }
}

// --- Copy（浅拷贝：复制单节点到同父级，文件夹不递归子项）---
async function onCopy(id: string) {
  if (!props.novelId) return
  const node = findNode(tree, id)
  if (!node) return
  const copyName = node.name.replace(/(\.\w+)?$/, " (副本)$1")
  submitting.value = true
  try {
    await createFileNode(props.novelId, {
      name: copyName,
      parent_id: node.parent_id ?? null,
      kind: node.type,
      meta: node.meta ? { ...node.meta } : undefined,
    })
    message.success("已复制")
    await loadTree()
  } catch {
    // 全局上报
  } finally {
    submitting.value = false
  }
}

// --- Move (drag-drop) ---
async function onMoveFile(payload: { fileId: string; targetFolderId: string }) {
  if (!props.novelId) return
  if (payload.fileId === payload.targetFolderId) {
    message.warning("不能移动到自身")
    return
  }
  if (isInSubtree(tree, payload.targetFolderId, payload.fileId)) {
    message.warning("不能移动到自身子文件夹")
    return
  }
  try {
    await moveFileNode(props.novelId, payload.fileId, payload.targetFolderId)
    await loadTree()
  } catch {
    // 全局上报
  }
}

// --- Move (modal) ---
const showMove = ref(false)
const moveFileId = ref("")
const moveTarget = ref<string | null>(null)

function buildFolderTreeOptions(nodes: FileNode[]): TreeOption[] {
  const result: TreeOption[] = []
  for (const n of nodes) {
    if (n.type === "folder") {
      result.push({
        key: n.id,
        label: n.name,
        children: n.children ? buildFolderTreeOptions(n.children) : [],
      })
    }
  }
  return result
}

const folderTreeOptions = computed(() => buildFolderTreeOptions(tree))

async function commitMove() {
  if (!moveTarget.value || !moveFileId.value || !props.novelId) return
  if (moveFileId.value === moveTarget.value) {
    message.warning("不能移动到自身")
    return
  }
  if (isInSubtree(tree, moveTarget.value, moveFileId.value)) {
    message.warning("不能移动到自身子文件夹")
    return
  }
  submitting.value = true
  try {
    await moveFileNode(props.novelId, moveFileId.value, moveTarget.value)
    showMove.value = false
    moveFileId.value = ""
    moveTarget.value = null
    await loadTree()
  } catch {
    // 全局上报
  } finally {
    submitting.value = false
  }
}

// --- Tags (乐观更新，失败回退) ---
async function onTagUpdate(payload: { id: string; tags: string[] }) {
  if (!props.novelId) return
  const node = findNode(tree, payload.id)
  if (!node) return
  const prevTags = node.tags
  const prevMeta = node.meta
  const meta = { ...(node.meta || {}), tags: payload.tags }
  node.tags = payload.tags
  node.meta = meta
  try {
    await updateFileNode(props.novelId, payload.id, { meta })
  } catch {
    node.tags = prevTags
    node.meta = prevMeta
    // 错误已由 axios 拦截器全局上报
  }
}

// --- Event handlers ---
function onDragStart(_payload: { id: string; type: string }) {
  // ponytail: drag tracking 由 FileTreeNode 内部处理视觉反馈
}

// 双击文件 → 通知父组件打开编辑器标签
function onOpenFile(payload: { id: string; name: string }) {
  emit("open-file", payload)
}

function onSelect(id: string) {
  // Handle context menu actions passed via select
  if (id.endsWith("::new-file")) {
    const parentId = id.replace("::new-file", "")
    createChildItem(parentId, "file")
    return
  }
  if (id.endsWith("::new-folder")) {
    const parentId = id.replace("::new-folder", "")
    createChildItem(parentId, "folder")
    return
  }
  if (id.endsWith("::move")) {
    moveFileId.value = id.replace("::move", "")
    moveTarget.value = null
    showMove.value = true
    return
  }
  activeId.value = id
}

// --- 暴露方法给父组件 ---
defineExpose({
  createRootItem,
  loadTree,
})
</script>

<style scoped>
.file-tree {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
}

/* Top Bar */
.ft-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-bottom: 1px solid var(--shuxia-border);
  flex-shrink: 0;
}
.ft-topbar-left {
  display: flex;
  align-items: center;
  gap: 6px;
}
.ft-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
}
.ft-topbar-right {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* Search */
.ft-search {
  padding: 6px 8px;
  border-bottom: 1px solid var(--shuxia-divider);
  flex-shrink: 0;
}

/* Scroll */
.ft-scroll {
  flex: 1;
  min-height: 0;
  padding: 4px 0;
}
.ft-empty {
  display: flex;
  justify-content: center;
  padding: 32px 12px;
}

/* State (loading / error / empty) */
.ft-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 32px 12px;
}
.ft-state-text {
  font-size: 12px;
  color: var(--shuxia-text-muted);
}
.ft-error-text {
  color: var(--shuxia-error);
  word-break: break-all;
  text-align: center;
}

/* Modal */
.ft-modal-body {
  padding: 8px 0;
}
</style>
