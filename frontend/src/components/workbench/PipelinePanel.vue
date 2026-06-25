<template>
  <div class="pp-root">
    <div class="pp-head">
      <div class="pp-head-left">
        <n-text depth="2" style="font-size:12px;font-weight:600">管线</n-text>
        <n-tag v-if="pipelineRunning" type="warning" size="tiny" :bordered="false" round>
          <n-spin :size="10" /> 运行中
        </n-tag>
        <n-tag v-else-if="pipelineError" type="error" size="tiny" :bordered="false" round>出错</n-tag>
        <n-tag v-else-if="pipelineDone" type="success" size="tiny" :bordered="false" round>完成</n-tag>
      </div>
      <div class="pp-head-right">
        <n-button-group size="tiny">
          <n-button :type="viewMode === 'chat' ? 'primary' : 'default'" @click="viewMode = 'chat'" size="tiny">
            <template #icon><n-icon :size="12"><MessageCircle /></n-icon></template>
          </n-button>
          <n-button :type="viewMode === 'graph' ? 'primary' : 'default'" @click="viewMode = 'graph'" size="tiny">
            <template #icon><n-icon :size="12"><GitBranch /></n-icon></template>
          </n-button>
        </n-button-group>
        <n-button quaternary size="tiny" @click="refresh" :loading="loading">
          <template #icon><n-icon :size="12"><RefreshCw /></n-icon></template>
        </n-button>
      </div>
    </div>

    <!-- Chat Mode -->
    <div v-if="viewMode === 'chat'" class="pp-chat">
      <div v-if="!pipelineActive && !pipelineDone" class="pp-placeholder">
        <n-text depth="3" style="font-size:11px;text-align:center;line-height:1.6">
          触发 AI 写作后<br/>管线进度在此显示
        </n-text>
      </div>

      <div v-else class="pp-steps">
        <div v-for="(node, idx) in visibleNodes" :key="node.id" class="pp-step" :class="node.status">
          <div class="pp-step-head">
            <div class="pp-step-dot">
              <n-icon v-if="node.status === 'done'" :size="10" color="var(--shuxia-success)"><Check /></n-icon>
              <n-spin v-else-if="node.status === 'running'" :size="10" />
              <span v-else class="pp-step-num">{{ idx + 1 }}</span>
            </div>
            <div class="pp-step-info">
              <span class="pp-step-name">{{ node.name }}</span>
              <span class="pp-step-desc">{{ node.description }}</span>
            </div>
            <n-tag v-if="node.status === 'done'" size="tiny" type="success" :bordered="false" round>✓</n-tag>`n              <n-button v-if="node.status === 'error'" size="tiny" quaternary @click="retryNode(node.id)" :loading="retryingNode === node.id" type="error">重试</n-button>
          </div>
          <div v-if="idx < visibleNodes.length - 1" class="pp-step-line" :class="node.status" />
        </div>
      </div>

      <div v-if="selectedNode" class="pp-node-detail">
        <n-divider style="margin:6px 0" />
        <n-text strong style="font-size:11px">{{ selectedNode }} 输出</n-text>
        <pre class="pp-node-output">{{ selectedNodeOutput }}</pre>
      </div>
    </div>

    <!-- Graph Mode -->
    <div v-else class="pp-graph-wrap">
      <v-chart v-if="graphOption" :option="graphOption" autoresize style="width:100%;height:100%" />
      <div v-else class="pp-placeholder"><n-text depth="3" style="font-size:11px">暂无管线数据</n-text></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { RefreshCw, Check, GitBranch, MessageCircle } from 'lucide-vue-next'
import VChart from 'vue-echarts'
import 'echarts'
import * as writingApi from '../../api/writing'

const props = defineProps<{
  novelId: string
  writing: boolean
}>()

const emit = defineEmits<{
  (e: 'status-change', status: string): void
}>()

const viewMode = ref<'chat' | 'graph'>('chat')
const loading = ref(false)
const pipelineState = ref<any>(null)
const selectedNode = ref<string | null>(null)
let pollTimer: ReturnType<typeof setInterval> | null = null

interface PipelineNode {
  id: string; name: string; description: string; status: 'pending' | 'running' | 'done' | 'error'
}

const pipelineNodes = computed(() => [
  { id: 'doc_gate', name: '文档门禁', description: '检查文档与设定完整性', status: getNodeStatus('doc_gate') },
  { id: 'context', name: '上下文构建器', description: '构建四层写作上下文', status: getNodeStatus('context') },
  { id: 'voice', name: '文风分析师', description: '分析亚文化文风特征', status: getNodeStatus('voice') },
  { id: 'beat', name: '节拍规划师', description: '规划章节节拍序列', status: getNodeStatus('beat') },
  { id: 'foreshadow_push', name: '伏笔推进器', description: '推进/触发/回收伏笔', status: getNodeStatus('foreshadow_push') },
  { id: 'prose', name: '正文生成器', description: '生成章节正文内容', status: getNodeStatus('prose') },
  { id: 'review', name: '审查员', description: '六维审查评估', status: getNodeStatus('review') },
  { id: 'revise', name: '定向修正器', description: '修正审查反馈', status: getNodeStatus('revise') },
  { id: 'sync', name: '状态同步器', description: '同步到数据库', status: getNodeStatus('sync') },
] as PipelineNode[])

const visibleNodes = computed(() => pipelineNodes.value)

function getNodeStatus(nodeId: string): 'pending' | 'running' | 'done' | 'error' {
  if (!pipelineState.value) return 'pending'
  const ps = pipelineState.value
  const nodeStateMap: Record<string, string[]> = {
    doc_gate: ['doc_gate_result'],
    context: ['context_layers'],
    voice: ['voice_profile'],
    beat: ['beat_plan'],
    foreshadow_push: ['foreshadows_to_push'],
    prose: ['draft'],
    review: ['review_result'],
    revise: ['revise_count'],
    sync: ['final_draft'],
  }
  const fields = nodeStateMap[nodeId]
  if (!fields) return 'pending'
  const hasData = fields.some(f => ps[f] !== null && ps[f] !== undefined)
  if (hasData) return 'done'
  return 'pending'
}


const pipelineActive = computed(() =>
  pipelineNodes.value.some(n => n.status === 'done') && pipelineNodes.value.some(n => n.status === 'pending')
)
const pipelineDone = computed(() => pipelineNodes.value.every(n => n.status === 'done'))
const pipelineRunning = computed(() => pipelineActive.value && !pipelineDone.value)
const pipelineError = computed(() => pipelineState.value?.error != null)

const selectedNodeOutput = computed(() => {
  if (!selectedNode.value || !pipelineState.value) return ''
  const ps = pipelineState.value
  const nodeId = selectedNode.value
  const fieldMap: Record<string, string[]> = {
    doc_gate: ['doc_gate_result'],
    context: ['context_layers'],
    voice: ['voice_profile'],
    beat: ['beat_plan'],
    foreshadow_push: ['foreshadows_to_push'],
    prose: ['draft'],
    review: ['review_result'],
    sync: ['final_draft'],
  }
  const fields = fieldMap[nodeId]
  if (!fields) return ''
  for (const f of fields) {
    if (ps[f] != null) {
      if (typeof ps[f] === 'string') return ps[f]
      return JSON.stringify(ps[f], null, 2)
    }
  }
  return ''
})

const graphOption = computed(() => {
  const nds = pipelineNodes.value.map((n, i) => ({
    name: n.name, id: n.id, x: 150, y: i * 60 + 40, symbolSize: 24,
    itemStyle: { color: n.status === 'done' ? 'var(--shuxia-success)' : n.status === 'running' ? 'var(--shuxia-warning)' : n.status === 'error' ? 'var(--shuxia-error)' : 'var(--shuxia-text-muted)' },
    label: { show: true, fontSize: 10, position: 'right' as const, formatter: n.name },
  }))
  const edges = [
    { source: '文档门禁', target: '上下文构建器' },
    { source: '上下文构建器', target: '文风分析师' },
    { source: '上下文构建器', target: '节拍规划师' },
    { source: '上下文构建器', target: '伏笔推进器' },
    { source: '文风分析师', target: '正文生成器' },
    { source: '节拍规划师', target: '正文生成器' },
    { source: '伏笔推进器', target: '正文生成器' },
    { source: '正文生成器', target: '审查员' },
    { source: '审查员', target: '定向修正器' },
    { source: '定向修正器', target: '审查员' },
    { source: '审查员', target: '状态同步器' },
  ].map(e => ({ source: e.source, target: e.target, lineStyle: { color: 'var(--shuxia-text-muted)', width: 1, curveness: 0.1 } }))
  if (nds.length === 0) return null
  return {
    animation: true, animationDuration: 600,
    series: [{
      type: 'graph', layout: 'force', roam: true, draggable: true,
      force: { repulsion: 200, edgeLength: [80, 180], gravity: 0.05 },
      data: nds, links: edges,
      emphasis: { focus: 'adjacency' },
      scaleLimit: { min: 0.3, max: 3 },
    }],
  }
})

const retryingNode = ref<string | null>(null)

async function retryNode(nodeId: string) {
  retryingNode.value = nodeId
  try {
    await writingApi.retryPipelineNode(props.novelId, nodeId)
    await refresh()
  } catch (e) { console.warn('[PipelinePanel] retry failed', e) }
  finally { retryingNode.value = null }
}

async function refresh() {
  loading.value = true
  try {
    const { data } = await writingApi.getPipelineState(props.novelId)
    pipelineState.value = data
    if (pipelineState.value?.has_state) {
      const nextSteps = pipelineState.value?.next || []
      if (nextSteps.includes('人工审阅')) emit('status-change', 'review')
      else if (pipelineState.value?.state_keys?.length > 0) emit('status-change', 'running')
    } else {
      emit('status-change', 'idle')
    }
  } catch (e) {
    console.warn('[PipelinePanel] refresh failed', e)
  } finally { loading.value = false }
}

function startPolling() {
  stopPolling()
  refresh()
  pollTimer = setInterval(refresh, 2000)
}
function stopPolling() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
}

watch(() => props.writing, (val) => {
  if (val) startPolling()
  else { stopPolling(); setTimeout(refresh, 500) }
})

onMounted(() => { refresh() })
onUnmounted(() => { stopPolling() })
</script>

<style scoped>
.pp-root { height: 100%; display: flex; flex-direction: column; background: var(--shuxia-bg-surface); }
.pp-head { display: flex; align-items: center; justify-content: space-between; padding: 8px 10px; flex-shrink: 0; border-bottom: 1px solid var(--shuxia-border); }
.pp-head-left { display: flex; align-items: center; gap: 6px; }
.pp-head-right { display: flex; align-items: center; gap: 4px; }
.pp-chat { flex: 1; overflow-y: auto; padding: 8px 10px; min-height: 0; }
.pp-placeholder { display: flex; align-items: center; justify-content: center; height: 100%; padding: 20px 12px; }
.pp-steps { display: flex; flex-direction: column; }
.pp-step { display: flex; flex-direction: column; }
.pp-step-head { display: flex; align-items: center; gap: 8px; padding: 6px 0; }
.pp-step-dot { width: 20px; height: 20px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0; background: var(--shuxia-bg-muted); border: 2px solid var(--shuxia-border); font-size: 9px; font-weight: 700; color: var(--shuxia-text-muted); }
.pp-step.done .pp-step-dot { background: var(--shuxia-success-soft); border-color: var(--shuxia-success); }
.pp-step.running .pp-step-dot { background: var(--shuxia-warning-soft); border-color: var(--shuxia-warning); }
.pp-step.error .pp-step-dot { background: var(--shuxia-error-soft); border-color: var(--shuxia-error); }
.pp-step-num { font-size: 9px; }
.pp-step-info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.pp-step-name { font-size: 11px; font-weight: 500; color: var(--shuxia-text-primary); }
.pp-step-desc { font-size: 10px; color: var(--shuxia-text-muted); }
.pp-step.done .pp-step-name { color: var(--shuxia-text-secondary); }
.pp-step-line { width: 2px; height: 10px; background: var(--shuxia-border); margin-left: 9px; }
.pp-step-line.done { background: var(--shuxia-success); }
.pp-node-detail { flex-shrink: 0; border-top: 1px solid var(--shuxia-border); padding: 8px 10px; }
.pp-node-output { white-space: pre-wrap; font-size: 10px; line-height: 1.5; color: var(--shuxia-text-muted); max-height: 120px; overflow-y: auto; margin-top: 4px; }
.pp-graph-wrap { flex: 1; min-height: 0; }
</style>
