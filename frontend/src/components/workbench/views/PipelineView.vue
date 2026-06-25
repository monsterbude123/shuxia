<template>
  <div class="pv-root">
    <!-- ── 节点管线 ── -->
    <div class="pv-section">
      <div class="pv-section-title">管线 Pipeline</div>
      <div class="pv-node-row" :class="{ 'pv-node-row--center': displayNodes.length < 4 }">
        <template v-for="(node, i) in displayNodes" :key="node.id">
          <div
            class="pv-node"
            :class="{
              'pv-node--selected': selectedId === node.id,
              'pv-node--error': node.status === 'error',
              'pv-node--running': node.status === 'running',
              'pv-node--done': node.status === 'done',
              'pv-node--pending': node.status === 'pending',
            }"
            @click="selectNode(node.id)"
          >
            <!-- 节点头部行 -->
            <div class="pv-node-header">
              <span class="pv-node-status-dot" :class="'pv-dot--' + node.status"></span>
              <span class="pv-node-name">{{ node.name }}</span>
            </div>

            <!-- 节点统计 -->
            <div class="pv-node-stats">
              <span class="pv-node-duration">{{ formatDuration(node.durationMs) }}</span>
              <span class="pv-node-tokens">{{ formatTokens(node.tokenCost) }}</span>
            </div>

            <!-- 详情面板（选中展开） -->
            <div v-if="selectedId === node.id" class="pv-node-detail">
              <!-- 输入 -->
              <div class="pv-detail-block">
                <div class="pv-detail-label">输入</div>
                <pre v-if="node.input" class="pv-detail-json">{{ formatJson(node.input) }}</pre>
                <span v-else class="pv-detail-value">{{ node.inputSummary }}</span>
              </div>

              <!-- 输出 -->
              <div class="pv-detail-block">
                <div class="pv-detail-label">输出</div>
                <pre v-if="node.output" class="pv-detail-json">{{ formatJson(node.output) }}</pre>
                <span v-else class="pv-detail-value">{{ node.outputSummary }}</span>
              </div>

              <!-- 错误信息 + traceback 折叠 -->
              <div v-if="node.status === 'error'" class="pv-detail-block pv-detail-block--error">
                <div class="pv-detail-label">错误</div>
                <span class="pv-detail-error-text">{{ node.errorMessage }}</span>

                <div v-if="node.traceback" class="pv-traceback">
                  <button class="pv-traceback-toggle" @click.stop="toggleTraceback(node.id)">
                    {{ expandedTracebacks.has(node.id) ? '▲ 收起 traceback' : '▼ 展开 traceback' }}
                  </button>
                  <pre v-if="expandedTracebacks.has(node.id)" class="pv-traceback-text">{{ node.traceback }}</pre>
                </div>
              </div>

              <button
                v-if="node.status === 'error'"
                class="pv-retry-btn"
                @click.stop="retryNode(node.id)"
              >
                重试
              </button>
            </div>
          </div>

          <!-- 节点间连接线 -->
          <div v-if="i < displayNodes.length - 1" class="pv-node-connector">
            <div class="pv-connector-line" :class="connectorClass(displayNodes[i], displayNodes[i + 1])">
              <span class="pv-connector-arrow"></span>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- ── SSE 流式输出 ── -->
    <div class="pv-section pv-section--grow">
      <PipelineSseStream
        ref="sseRef"
        :stream-events="streamEvents"
        :novel-id="novelId"
        :chapter-number="chapterNumber"
        :graph-type="graphType"
        @node-event="onNodeEvent"
      />
    </div>

    <!-- ── Checkpoint 列表 ── -->
    <div class="pv-section">
      <PipelineCheckpointPanel :novel-id="novelId" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import PipelineSseStream from './PipelineSseStream.vue'
import PipelineCheckpointPanel from './PipelineCheckpointPanel.vue'

// ═══════════════════════════════════════════
// 类型定义
// ═══════════════════════════════════════════

interface PipelineNode {
  id: string
  name: string
  status: 'done' | 'running' | 'error' | 'pending'
  durationMs: number | null
  tokenCost: number | null
  inputSummary: string
  outputSummary: string
  errorMessage: string
  input?: Record<string, unknown> | null
  output?: Record<string, unknown> | null
  traceback?: string
}

interface StreamEvent {
  id: string
  type: string
  content: string
  ts: string
}

interface Props {
  nodes?: PipelineNode[]
  streamEvents?: StreamEvent[]
  novelId?: string
  chapterNumber?: number
  graphType?: 'chapter_writing' | 'plot_design'
}

// ═══════════════════════════════════════════
// Props
// ═══════════════════════════════════════════

const props = withDefaults(defineProps<Props>(), {
  nodes: undefined,
  streamEvents: undefined,
  novelId: '',
  chapterNumber: undefined,
  graphType: 'chapter_writing',
})

// ═══════════════════════════════════════════
// 节点模板 — LangGraph ChapterWritingGraph 11 步 / PlotDesignGraph 7 步
// ═══════════════════════════════════════════

const CHAPTER_WRITING_NODES: PipelineNode[] = [
  { id: 'doc_gate', name: '文档门禁', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'context', name: '上下文构建器', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'voice', name: '文风分析师', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'beat', name: '节拍规划师', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'foreshadow', name: '伏笔推进器', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'prose', name: '正文生成器', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'review', name: '审查员', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'revise', name: '定向修正器', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'sync', name: '状态同步器', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'escalate', name: '升级节点', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
]

const PLOT_DESIGN_NODES: PipelineNode[] = [
  { id: 'outline', name: '大纲规划师', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'storyline', name: '故事线设计师', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'foreshadow', name: '伏笔设计师', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'cast_rel', name: '角色关系分析师', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'world_check', name: '世界观校验师', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'beat_allocate', name: '节拍分配器', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
  { id: 'human_review', name: '人工审阅', status: 'pending', durationMs: null, tokenCost: null, inputSummary: '—', outputSummary: '—', errorMessage: '' },
]

function getDefaultNodes(): PipelineNode[] {
  return props.graphType === 'plot_design'
    ? PLOT_DESIGN_NODES.map(n => ({ ...n }))
    : CHAPTER_WRITING_NODES.map(n => ({ ...n }))
}

const internalNodes = ref<PipelineNode[]>(getDefaultNodes())

// ═══════════════════════════════════════════
// SSE 子组件引用
// ═══════════════════════════════════════════

const sseRef = ref<InstanceType<typeof PipelineSseStream> | null>(null)

// ═══════════════════════════════════════════
// 计算属性
// ═══════════════════════════════════════════

const displayNodes = computed(() =>
  props.nodes && props.nodes.length > 0 ? props.nodes : internalNodes.value
)

// ═══════════════════════════════════════════
// 节点选择与详情
// ═══════════════════════════════════════════

const selectedId = ref<string | null>(null)
const expandedTracebacks = ref<Set<string>>(new Set())

function selectNode(id: string) {
  selectedId.value = selectedId.value === id ? null : id
}

function toggleTraceback(id: string) {
  const newSet = new Set(expandedTracebacks.value)
  if (newSet.has(id)) {
    newSet.delete(id)
  } else {
    newSet.add(id)
  }
  expandedTracebacks.value = newSet
}

function formatJson(obj: Record<string, unknown>): string {
  return JSON.stringify(obj, null, 2)
}

// ═══════════════════════════════════════════
// 连接线样式判断
// ═══════════════════════════════════════════

function connectorClass(from: PipelineNode, to: PipelineNode): string {
  if (from.status === 'done' && to.status === 'running') return 'pv-connector--active'
  if (from.status === 'done' && to.status === 'done') return 'pv-connector--done'
  if (from.status === 'error' || to.status === 'error') return 'pv-connector--error'
  return 'pv-connector--pending'
}

// ═══════════════════════════════════════════
// 格式化
// ═══════════════════════════════════════════

function formatDuration(ms: number | null): string {
  if (ms === null) return '—'
  if (ms < 1000) return ms + 'ms'
  return (ms / 1000).toFixed(1) + 's'
}

function formatTokens(n: number | null): string {
  if (n === null) return '—'
  if (n >= 1000) return (n / 1000).toFixed(1) + 'K'
  return String(n)
}

// ═══════════════════════════════════════════
// SSE 事件 → 节点 ID 映射
// ═══════════════════════════════════════════

const CHAPTER_EVENT_NODE_MAP: Record<string, string> = {
  doc_gate: 'doc_gate',
  context: 'context',
  voice: 'voice',
  beat: 'beat',
  foreshadow: 'foreshadow',
  prose_chunk: 'prose',
  prose_done: 'prose',
  review: 'review',
  revise: 'revise',
  sync: 'sync',
  escalate: 'escalate',
}

const PLOT_EVENT_NODE_MAP: Record<string, string> = {
  outline: 'outline',
  storyline: 'storyline',
  foreshadow: 'foreshadow',
  cast_rel: 'cast_rel',
  world_check: 'world_check',
  beat_allocate: 'beat_allocate',
}

function getEventNodeMap(): Record<string, string> {
  return props.graphType === 'plot_design' ? PLOT_EVENT_NODE_MAP : CHAPTER_EVENT_NODE_MAP
}

/** 根据 SSE 事件类型精确更新管线节点状态 */
function updateNodeFromSSE(eventType: string, _data: string) {
  const nodes = internalNodes.value
  const nodeMap = getEventNodeMap()
  const targetId = nodeMap[eventType]

  if (targetId) {
    // 精确命中 → 标记对应节点 done
    const node = nodes.find(n => n.id === targetId)
    if (node && node.status === 'pending') {
      node.status = 'done'
    }
    return
  }

  // 剧情设计图特殊事件
  if (eventType === 'interrupted') {
    const hr = nodes.find(n => n.id === 'human_review')
    if (hr) hr.status = 'running'
    return
  }
  if (eventType === 'completed') {
    for (const n of nodes) {
      if (n.status === 'pending') n.status = 'done'
    }
    return
  }

  // done 事件：标记所有 pending → done
  if (eventType === 'done') {
    for (const n of nodes) {
      if (n.status === 'pending') n.status = 'done'
    }
    return
  }

  // 错误事件：标记当前 running 节点为 error
  if (eventType === 'error') {
    for (const n of nodes) {
      if (n.status === 'running') {
        n.status = 'error'
        n.errorMessage = _data || '未知错误'
      }
    }
    return
  }
}

/** 接收 SSE 子组件的事件 */
function onNodeEvent(eventType: string, data: string) {
  updateNodeFromSSE(eventType, data)
}

// ═══════════════════════════════════════════
// 节点重试
// ═══════════════════════════════════════════

function retryNode(_id: string) {
  if (!props.novelId) return
  if (props.graphType === 'chapter_writing' && props.chapterNumber === undefined) return
  sseRef.value?.resetStream()
  internalNodes.value = getDefaultNodes()
  sseRef.value?.startStream()
}

// 当 graphType 变化时重置节点
watch(() => props.graphType, () => {
  internalNodes.value = getDefaultNodes()
  sseRef.value?.resetStream()
})
</script>

<style scoped>
/* ═══════════════════════════════════════════
   根容器
   ═══════════════════════════════════════════ */
.pv-root {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  overflow-y: auto;
  gap: var(--shuxia-space-md, 16px);
  padding: var(--shuxia-space-md, 16px);
}

.pv-section {
  flex-shrink: 0;
}

.pv-section--grow {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.pv-section-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--shuxia-divider);
  display: flex;
  align-items: center;
  gap: 6px;
}

/* ═══════════════════════════════════════════
   节点行 — 横向排列
   ═══════════════════════════════════════════ */
.pv-node-row {
  display: flex;
  align-items: flex-start;
  gap: 0;
}

.pv-node-row--center {
  justify-content: center;
}

/* ═══════════════════════════════════════════
   节点卡片
   ═══════════════════════════════════════════ */
.pv-node {
  flex: 1;
  min-width: 0;
  max-width: 280px;
  padding: 10px 12px;
  background: var(--shuxia-bg-elevated);
  border: 2px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm, 6px);
  cursor: pointer;
  transition: border-color var(--shuxia-transition-fast),
    background var(--shuxia-transition-fast),
    box-shadow var(--shuxia-transition-fast);
}

.pv-node:hover {
  background: var(--shuxia-bg-hover);
}

.pv-node--selected {
  border-color: var(--shuxia-accent);
  background: var(--shuxia-accent-soft);
}

.pv-node--done {
  border-color: var(--shuxia-success);
}

.pv-node--running {
  border-color: var(--shuxia-accent);
  animation: pv-pulse-border 2s ease-in-out infinite;
}

.pv-node--error {
  border-color: var(--shuxia-error);
}

.pv-node--pending {
  border-color: var(--shuxia-border);
}

@keyframes pv-pulse-border {
  0%,
  100% {
    box-shadow: 0 0 0 0 rgba(129, 140, 248, 0.4);
  }
  50% {
    box-shadow: 0 0 0 4px rgba(129, 140, 248, 0);
  }
}

/* ── 节点头部 ── */
.pv-node-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}

.pv-node-status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.pv-dot--done {
  background: var(--shuxia-success);
}
.pv-dot--running {
  background: var(--shuxia-accent);
  animation: pv-pulse-dot 1.2s ease-in-out infinite;
}
.pv-dot--error {
  background: var(--shuxia-error);
}
.pv-dot--pending {
  background: var(--shuxia-text-muted);
}

@keyframes pv-pulse-dot {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.35;
  }
}

.pv-node-name {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* ── 节点统计 ── */
.pv-node-stats {
  display: flex;
  justify-content: space-between;
  gap: 4px;
}

.pv-node-duration {
  font-size: 10px;
  color: var(--shuxia-text-secondary);
  font-family: var(--shuxia-font-mono);
}

.pv-node-tokens {
  font-size: 10px;
  color: var(--shuxia-text-muted);
  font-family: var(--shuxia-font-mono);
}

/* ═══════════════════════════════════════════
   连接器
   ═══════════════════════════════════════════ */
.pv-node-connector {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  padding: 0 2px;
  padding-top: 16px;
}

.pv-connector-line {
  width: 20px;
  height: 2px;
  border-radius: 1px;
  position: relative;
}

.pv-connector--done {
  background: var(--shuxia-success);
}

.pv-connector--active {
  background: var(--shuxia-accent);
  animation: pv-pulse-line 1.5s ease-in-out infinite;
}

.pv-connector--error {
  background: var(--shuxia-error);
  background-image: repeating-linear-gradient(
    90deg,
    var(--shuxia-error) 0,
    var(--shuxia-error) 3px,
    transparent 3px,
    transparent 6px
  );
  background-size: auto;
  height: 2px;
}

.pv-connector--pending {
  background: var(--shuxia-text-muted);
  background-image: repeating-linear-gradient(
    90deg,
    var(--shuxia-text-muted) 0,
    var(--shuxia-text-muted) 2px,
    transparent 2px,
    transparent 5px
  );
  background-size: auto;
  height: 1px;
}

@keyframes pv-pulse-line {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.4;
  }
}

.pv-connector-arrow {
  position: absolute;
  right: -4px;
  top: 50%;
  transform: translateY(-50%);
  width: 0;
  height: 0;
  border-left: 5px solid currentColor;
  border-top: 4px solid transparent;
  border-bottom: 4px solid transparent;
}

/* done 箭头颜色 */
.pv-connector--done .pv-connector-arrow {
  color: var(--shuxia-success);
}
.pv-connector--active .pv-connector-arrow {
  color: var(--shuxia-accent);
}
.pv-connector--error .pv-connector-arrow {
  color: var(--shuxia-error);
}
.pv-connector--pending .pv-connector-arrow {
  color: var(--shuxia-text-muted);
}

/* ═══════════════════════════════════════════
   节点详情面板
   ═══════════════════════════════════════════ */
.pv-node-detail {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--shuxia-divider);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.pv-detail-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.pv-detail-label {
  font-size: 10px;
  font-weight: 600;
  color: var(--shuxia-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.pv-detail-value {
  font-size: 12px;
  color: var(--shuxia-text-primary);
  word-break: break-all;
}

/* ── JSON 块 ── */
.pv-detail-json {
  margin: 0;
  padding: 8px 10px;
  background: var(--shuxia-bg-code);
  color: var(--shuxia-text-secondary);
  font-family: var(--shuxia-font-mono);
  font-size: 11px;
  line-height: 1.5;
  border-radius: var(--shuxia-radius-xs, 4px);
  overflow-x: auto;
  white-space: pre;
  max-height: 140px;
  overflow-y: auto;
}

/* ── 错误块 ── */
.pv-detail-block--error {
  padding: 8px 10px;
  background: var(--shuxia-error-soft);
  border-radius: var(--shuxia-radius-xs, 4px);
}

.pv-detail-error-text {
  font-size: 12px;
  color: var(--shuxia-error);
  word-break: break-all;
}

/* ── traceback 折叠 ── */
.pv-traceback {
  margin-top: 4px;
}

.pv-traceback-toggle {
  padding: 2px 6px;
  font-size: 11px;
  color: var(--shuxia-accent);
  background: transparent;
  border: 1px solid var(--shuxia-accent-border);
  border-radius: var(--shuxia-radius-xs, 4px);
  cursor: pointer;
  transition: background var(--shuxia-transition-fast);
}

.pv-traceback-toggle:hover {
  background: var(--shuxia-accent-soft);
}

.pv-traceback-text {
  margin: 6px 0 0;
  padding: 8px 10px;
  background: var(--shuxia-bg-code);
  color: var(--shuxia-error);
  font-family: var(--shuxia-font-mono);
  font-size: 10px;
  line-height: 1.5;
  border-radius: var(--shuxia-radius-xs, 4px);
  overflow-x: auto;
  white-space: pre-wrap;
  max-height: 200px;
  overflow-y: auto;
}

/* ── 重试按钮 ── */
.pv-retry-btn {
  align-self: flex-start;
  margin-top: 4px;
  padding: 4px 14px;
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-inverse);
  background: var(--shuxia-error);
  border: none;
  border-radius: var(--shuxia-radius-xs, 4px);
  cursor: pointer;
  transition: background var(--shuxia-transition-fast);
}

.pv-retry-btn:hover {
  background: var(--shuxia-error);
  opacity: 0.85;
}
</style>
