<template>
  <div class="tpb-root">
    <!-- 智能拆解输入 -->
    <div class="tpb-plan-bar">
      <n-input
        v-model:value="planInstruction"
        size="tiny"
        placeholder="输入需求，如：检查伏笔和修复角色OOC"
        clearable
        @keydown.enter="planTasks"
      />
      <n-button
        size="tiny"
        type="primary"
        :disabled="!planInstruction.trim() || planLoading || !novelId"
        :loading="planLoading"
        @click="planTasks"
      >
        🤖 智能拆解
      </n-button>
    </div>

    <!-- 控制栏 -->
    <div class="tpb-toolbar">
      <div class="tpb-toolbar-left">
        <n-button-group size="tiny">
          <n-button :type="viewMode === 'list' ? 'primary' : 'default'" ghost @click="viewMode = 'list'">📋 列表</n-button>
          <n-button :type="viewMode === 'dag' ? 'primary' : 'default'" ghost @click="viewMode = 'dag'">🔗 DAG</n-button>
        </n-button-group>
        <n-button size="tiny" type="primary" ghost @click="showAddModal = true">
          <template #icon><span>+</span></template>
          添加任务
        </n-button>
        <n-button size="tiny" type="success" ghost @click="runAll" :disabled="tasks.length === 0 || running || !novelId">
          <template #icon><span>▶</span></template>
          全部执行
        </n-button>
        <n-button size="tiny" type="warning" ghost @click="pauseAll" :disabled="!running">
          <template #icon><span>⏸</span></template>
          暂停
        </n-button>
      </div>
      <div class="tpb-toolbar-right">
        <n-text depth="3" style="font-size:10px">{{ completedCount }}/{{ tasks.length }} 完成</n-text>
        <n-button size="tiny" ghost title="保存模板" @click="saveCurrentTemplate">💾</n-button>
        <n-button size="tiny" ghost title="加载模板" @click="showTemplateModal = true">📂</n-button>
      </div>
    </div>

    <!-- 任务列表视图 -->
    <div v-if="viewMode === 'list'" class="tpb-list" ref="listRef">
      <div v-if="tasks.length === 0" class="tpb-empty">
        <n-text depth="3" style="font-size:12px">📋 暂无任务，点击「添加任务」开始</n-text>
      </div>

      <div
        v-for="(task, idx) in tasks"
        :key="task.id"
        class="tpb-task"
        :class="{
          'tpb-task--dragging': dragId === task.id,
          'tpb-task--over': dragOverId === task.id,
        }"
        draggable="true"
        @dragstart="onDragStart(task.id, $event)"
        @dragover.prevent="onDragOver(task.id)"
        @dragleave="onDragLeave"
        @drop="onDrop(task.id)"
        @dragend="onDragEnd"
      >
        <!-- 序号 -->
        <span class="tpb-task-index">{{ idx + 1 }}</span>

        <!-- 状态图标 -->
        <span class="tpb-task-status" :title="statusLabel(task.status)">
          {{ statusIcon(task.status) }}
        </span>

        <!-- 标签 -->
        <n-input
          v-if="editingId === task.id"
          v-model:value="editLabel"
          size="tiny"
          autofocus
          @blur="commitEdit(task.id)"
          @keydown.enter="commitEdit(task.id)"
          @keydown.escape="cancelEdit"
          style="flex:1"
        />
        <span
          v-else
          class="tpb-task-label"
          @dblclick="startEdit(task)"
        >{{ task.label }}</span>

        <!-- 指令预览 -->
        <span class="tpb-task-cmd">{{ task.instruction }}</span>

        <!-- 操作 -->
        <div class="tpb-task-actions">
          <n-button
            v-if="task.status === 'failed' || task.status === 'cancelled'"
            size="tiny"
            quaternary
            @click="retryTask(task.id)"
            title="重试"
          >↻</n-button>
          <n-button size="tiny" quaternary @click="removeTask(task.id)" title="删除">×</n-button>
        </div>
      </div>
    </div>

    <!-- DAG 可视化视图 -->
    <div v-else-if="viewMode === 'dag'" class="tpb-dag">
      <div v-if="tasks.length === 0" class="tpb-empty">
        <n-text depth="3" style="font-size:12px">🔗 暂无任务，无法生成 DAG</n-text>
      </div>
      <svg v-else class="tpb-dag-svg" :viewBox="dagViewBox">
        <!-- 连线 -->
        <line
          v-for="(edge, ei) in dagEdges"
          :key="'e' + ei"
          :x1="edge.x1" :y1="edge.y1"
          :x2="edge.x2" :y2="edge.y2"
          class="tpb-dag-edge"
          :class="{ 'tpb-dag-edge--active': edge.active }"
          marker-end="url(#arrowhead)"
        />
        <!-- 箭头标记 -->
        <defs>
          <marker id="arrowhead" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto">
            <polygon points="0 0, 8 3, 0 6" fill="var(--shuxia-text-muted)" />
          </marker>
        </defs>
        <!-- 节点 -->
        <g
          v-for="node in dagNodes"
          :key="node.id"
          :transform="`translate(${node.x},${node.y})`"
          class="tpb-dag-node"
        >
          <rect
            :width="node.w"
            :height="node.h"
            rx="6"
            :class="['tpb-dag-node-rect', `tpb-dag-node--${node.cssClass}`]"
          />
          <text :x="node.w / 2" :y="16" text-anchor="middle" class="tpb-dag-node-label" font-size="11">
            {{ node.label.length > 10 ? node.label.slice(0, 10) + '…' : node.label }}
          </text>
          <text :x="node.w / 2" :y="30" text-anchor="middle" class="tpb-dag-node-status" font-size="10">
            {{ node.statusIcon }} {{ node.statusText }}
          </text>
        </g>
      </svg>
    </div>
    <n-modal v-model:show="showAddModal" preset="card" title="添加任务" size="small">
      <div class="tpb-modal-body">
        <div class="tpb-modal-field">
          <label class="tpb-modal-label">标签</label>
          <n-input v-model:value="newLabel" placeholder="任务名称" size="small" autofocus />
        </div>
        <div class="tpb-modal-field">
          <label class="tpb-modal-label">指令</label>
          <n-input
            v-model:value="newInstruction"
            type="textarea"
            placeholder="描述任务指令（可选）"
            size="small"
            :autosize="{ minRows: 2, maxRows: 4 }"
          />
        </div>
      </div>
      <template #footer>
        <n-space justify="end">
          <n-button size="small" @click="showAddModal = false">取消</n-button>
          <n-button size="small" type="primary" @click="addTask" :disabled="!newLabel.trim()">确定</n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- 模板选择模态 -->
    <n-modal v-model:show="showTemplateModal" preset="card" title="加载模板" size="small">
      <div class="tpb-modal-body" v-if="savedTemplates.length > 0">
        <div
          v-for="tpl in savedTemplates"
          :key="tpl.id"
          class="tpb-template-item"
          @click="loadTemplateHandler(tpl); showTemplateModal = false"
        >
          <div class="tpl-name">{{ tpl.name }}</div>
          <div class="tpl-desc">{{ tpl.description || tpl.tasks.length + ' 个任务' }}</div>
        </div>
      </div>
      <div v-else class="tpb-empty" style="padding:20px">
        <n-text depth="3" style="font-size:12px">暂无保存的模板</n-text>
      </div>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue"
import { useRoute } from "vue-router"
import { NButton, NButtonGroup, NInput, NModal, NSpace, NText } from "naive-ui"
import {
  useTaskOrchestrator,
  planFromInstruction,
  topologicalLevels,
  type BuilderTask,
  type TaskTemplate,
} from "../../composables/useTaskOrchestrator"

// --- Props ---
const props = defineProps<{ novelId?: string }>()
const route = useRoute()
// novelId 优先用 prop，否则从 route.params.novelId 兜底
const novelId = computed(() => props.novelId || (route.params.novelId as string) || "")

// --- Orchestrator composable（接真实 SSE）---
const orch = useTaskOrchestrator(novelId.value)
const tasks = orch.tasks
const status = orch.status

// --- 状态映射（composable status → 显示图标/文本/CSS class）---
function statusIcon(s: string): string {
  const map: Record<string, string> = {
    pending: "⏳",
    waiting_deps: "⬜",
    running: "🔧",
    completed: "✅",
    failed: "❌",
    cancelled: "🚫",
  }
  return map[s] || "⬜"
}
function statusLabel(s: string): string {
  const map: Record<string, string> = {
    pending: "等待中",
    waiting_deps: "排队中",
    running: "执行中",
    completed: "已完成",
    failed: "失败",
    cancelled: "已取消",
  }
  return map[s] || s
}
/** composable status → DAG CSS class（复用现有样式名） */
function statusCssClass(s: string): string {
  const map: Record<string, string> = {
    completed: "done",
    failed: "error",
    cancelled: "error",
    running: "running",
    pending: "pending",
    waiting_deps: "waiting",
  }
  return map[s] || "pending"
}

const completedCount = computed(() => tasks.value.filter(t => t.status === "completed").length)
const running = computed(() => status.value === "running")

// --- View mode ---
const viewMode = ref<"list" | "dag">("list")

// --- DAG layout ---
interface DagNode {
  id: string; label: string; cssClass: string; statusIcon: string; statusText: string
  x: number; y: number; w: number; h: number
}
interface DagEdge { x1: number; y1: number; x2: number; y2: number; active: boolean }

const NODE_W = 120
const NODE_H = 40
const LEVEL_PAD = 160
const NODE_PAD = 20
const TOP_MARGIN = 16

const dagLayout = computed(() => {
  const ts = tasks.value
  if (ts.length === 0) return { nodes: [] as DagNode[], edges: [] as DagEdge[], viewBox: "0 0 200 100" }

  // 尝试拓扑排序，失败则降级为顺序排列
  let levels: string[][] = []
  try {
    // 直接用 composable 的 BuilderTask（已是 snake_case）
    levels = topologicalLevels(ts)
  } catch {
    levels = [ts.map(t => t.id)]
  }

  const taskMap = new Map(ts.map(t => [t.id, t]))
  const maxNodesPerLevel = Math.max(1, ...levels.map(l => l.length))
  const totalW = maxNodesPerLevel * (NODE_W + NODE_PAD) + NODE_PAD
  const totalH = levels.length * (NODE_H + LEVEL_PAD - NODE_H) + TOP_MARGIN * 2

  // 构建节点
  const nodes: DagNode[] = []
  const idToPos = new Map<string, { x: number; y: number }>()
  for (let li = 0; li < levels.length; li++) {
    const levelNodes = levels[li]
    const levelW = levelNodes.length * (NODE_W + NODE_PAD) - NODE_PAD
    const startX = (totalW - levelW) / 2
    for (let ni = 0; ni < levelNodes.length; ni++) {
      const tid = levelNodes[ni]
      const t = taskMap.get(tid)
      if (!t) continue
      const x = startX + ni * (NODE_W + NODE_PAD)
      const y = TOP_MARGIN + li * LEVEL_PAD
      nodes.push({
        id: tid, label: t.label, cssClass: statusCssClass(t.status),
        statusIcon: statusIcon(t.status), statusText: statusLabel(t.status),
        x, y, w: NODE_W, h: NODE_H,
      })
      idToPos.set(tid, { x: x + NODE_W / 2, y })
    }
  }

  // 构建连线（基于 depends_on）
  const edges: DagEdge[] = []
  for (const t of ts) {
    for (const depId of t.depends_on) {
      const from = idToPos.get(depId)
      const to = idToPos.get(t.id)
      if (from && to) {
        const depTask = taskMap.get(depId)
        edges.push({
          x1: from.x, y1: from.y + NODE_H,
          x2: to.x, y2: to.y,
          active: depTask?.status === "completed",
        })
      }
    }
  }

  return { nodes, edges, viewBox: `0 0 ${Math.max(totalW, 200)} ${Math.max(totalH, 100)}` }
})

const dagNodes = computed(() => dagLayout.value.nodes)
const dagEdges = computed(() => dagLayout.value.edges)
const dagViewBox = computed(() => dagLayout.value.viewBox)

// --- Add task modal ---
const showAddModal = ref(false)
const newLabel = ref("")
const newInstruction = ref("")

// --- Template state ---
const showTemplateModal = ref(false)
const savedTemplates = ref<TaskTemplate[]>(orch.getTemplates())

// --- Smart decompose（接 planTask API）---
const planInstruction = ref("")
const planLoading = ref(false)

async function planTasks() {
  const instr = planInstruction.value.trim()
  if (!instr || planLoading.value || !novelId.value) return

  planLoading.value = true
  try {
    const planned = await planFromInstruction(novelId.value, instr)
    // 替换当前任务列表为后端拆解结果
    tasks.value = planned
    planInstruction.value = ""
  } catch (e) {
    console.error("[TaskPanelBuilder] planTasks failed", e)
  } finally {
    planLoading.value = false
  }
}

function addTask() {
  const label = newLabel.value.trim()
  if (!label) return
  orch.addTask({
    id: `task-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    label,
    agent_id: "chapter-reviewer",
    instruction: newInstruction.value.trim(),
    depends_on: [],
    status: "pending",
    on_failure: "skip_continue",
  })
  newLabel.value = ""
  newInstruction.value = ""
  showAddModal.value = false
}

// --- Task operations（接 composable SSE 执行）---
function runAll() {
  if (!novelId.value) return
  orch.runAll(novelId.value)
}

function pauseAll() {
  orch.pause()
}

function retryTask(id: string) {
  if (!novelId.value) return
  orch.retryTask(id)
}

function removeTask(id: string) {
  orch.removeTask(id)
}

// --- Template save/load ---
function saveCurrentTemplate() {
  orch.saveTemplate(`模板 ${new Date().toLocaleTimeString()}`, `${tasks.value.length} 个任务`)
  savedTemplates.value = orch.getTemplates()
}

function loadTemplateHandler(tpl: TaskTemplate) {
  orch.loadTemplate(tpl)
}

// --- Inline edit ---
const editingId = ref("")
const editLabel = ref("")

function startEdit(task: BuilderTask) {
  editingId.value = task.id
  editLabel.value = task.label
}

function commitEdit(id: string) {
  const task = tasks.value.find(t => t.id === id)
  if (task && editLabel.value.trim()) {
    task.label = editLabel.value.trim()
  }
  editingId.value = ""
  editLabel.value = ""
}

function cancelEdit() {
  editingId.value = ""
  editLabel.value = ""
}

// --- Drag sort ---
const dragId = ref("")
const dragOverId = ref("")

function onDragStart(id: string, e: DragEvent) {
  dragId.value = id
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = "move"
    e.dataTransfer.setData("text/plain", id)
  }
}

function onDragOver(id: string) {
  if (id !== dragId.value) {
    dragOverId.value = id
  }
}

function onDragLeave() {
  dragOverId.value = ""
}

function onDrop(targetId: string) {
  dragOverId.value = ""
  if (!dragId.value || dragId.value === targetId) return

  const fromIdx = tasks.value.findIndex(t => t.id === dragId.value)
  const toIdx = tasks.value.findIndex(t => t.id === targetId)
  if (fromIdx < 0 || toIdx < 0) return

  orch.reorder(fromIdx, toIdx)
}

function onDragEnd() {
  dragId.value = ""
  dragOverId.value = ""
}
</script>

<style scoped>
.tpb-root {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
}

/* ── 智能拆解输入栏 ── */
.tpb-plan-bar {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  border-bottom: 1px solid var(--shuxia-divider);
  flex-shrink: 0;
}
.tpb-plan-bar > .n-input {
  flex: 1;
}

/* ── 控制栏 ── */
.tpb-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 8px;
  border-bottom: 1px solid var(--shuxia-divider);
  flex-shrink: 0;
}
.tpb-toolbar-left {
  display: flex;
  align-items: center;
  gap: 4px;
}
.tpb-toolbar-right {
  display: flex;
  align-items: center;
  gap: 6px;
}

/* ── 任务列表 ── */
.tpb-list {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
  padding: 4px 0;
}
.tpb-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  padding: 20px;
}

/* ── 单条任务 ── */
.tpb-task {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 5px 8px;
  margin: 1px 4px;
  border-radius: var(--shuxia-radius-xs);
  cursor: default;
  transition: background var(--shuxia-transition-fast);
  border: 1px solid transparent;
}
.tpb-task:hover {
  background: var(--shuxia-bg-hover);
}
.tpb-task--dragging {
  opacity: 0.4;
}
.tpb-task--over {
  border-color: var(--shuxia-accent);
  background: var(--shuxia-accent-soft);
}

.tpb-task-index {
  width: 20px;
  flex-shrink: 0;
  text-align: center;
  font-size: 10px;
  font-family: var(--shuxia-font-mono);
  color: var(--shuxia-text-muted);
}

.tpb-task-status {
  width: 18px;
  flex-shrink: 0;
  text-align: center;
  font-size: 13px;
}

.tpb-task-label {
  flex: 1;
  min-width: 0;
  font-size: 12px;
  color: var(--shuxia-text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: text;
}

.tpb-task-cmd {
  font-size: 10px;
  font-family: var(--shuxia-font-mono);
  color: var(--shuxia-text-muted);
  max-width: 140px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex-shrink: 0;
}

.tpb-task-actions {
  display: flex;
  gap: 2px;
  flex-shrink: 0;
  opacity: 0;
  transition: opacity var(--shuxia-transition-fast);
}
.tpb-task:hover .tpb-task-actions {
  opacity: 1;
}

/* ── DAG 可视化 ── */
.tpb-dag {
  flex: 1;
  overflow: auto;
  min-height: 0;
  background: var(--shuxia-bg-surface);
  display: flex;
  align-items: flex-start;
  justify-content: center;
}

.tpb-dag-svg {
  width: 100%;
  min-height: 200px;
  flex-shrink: 0;
}

.tpb-dag-edge {
  stroke: var(--shuxia-text-muted);
  stroke-width: 1.5;
  opacity: 0.5;
}

.tpb-dag-edge--active {
  stroke: var(--shuxia-success);
  opacity: 0.8;
}

.tpb-dag-node {
  cursor: pointer;
}

.tpb-dag-node-rect {
  fill: var(--shuxia-bg-elevated);
  stroke: var(--shuxia-border);
  stroke-width: 1;
}

.tpb-dag-node--done { fill: color-mix(in srgb, var(--shuxia-success) 15%, var(--shuxia-bg-elevated)); stroke: var(--shuxia-success); }
.tpb-dag-node--running { fill: color-mix(in srgb, var(--shuxia-info) 15%, var(--shuxia-bg-elevated)); stroke: var(--shuxia-info); }
.tpb-dag-node--error { fill: color-mix(in srgb, var(--shuxia-error) 15%, var(--shuxia-bg-elevated)); stroke: var(--shuxia-error); }
.tpb-dag-node--pending { fill: var(--shuxia-bg-elevated); stroke: var(--shuxia-border); }
.tpb-dag-node--waiting { fill: var(--shuxia-bg-elevated); stroke: var(--shuxia-border); stroke-dasharray: 4 2; }

.tpb-dag-node-label {
  fill: var(--shuxia-text-primary);
  font-family: sans-serif;
}

.tpb-dag-node-status {
  fill: var(--shuxia-text-muted);
  font-family: sans-serif;
}

/* ── 弹窗 ── */
.tpb-modal-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.tpb-modal-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.tpb-modal-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--shuxia-text-secondary);
}
</style>
