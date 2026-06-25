<!-- deprecated: v0.4 统一工作台完成后移除 -->
<template>
  <div class="graph-view">
    <div class="graph-header">
      <div class="graph-header-left">
        <n-button text @click="router.push(`/packages/${route.params.id}`)">
          <template #icon><n-icon><ArrowLeft /></n-icon></template>
          返回包详情
        </n-button>
        <span class="graph-title">文档依赖图</span>
        <n-tag v-if="graphData" size="small" :bordered="false" type="info">
          {{ graphData.nodes?.length || 0 }} 节点 · {{ graphData.edges?.length || 0 }} 边
        </n-tag>
      </div>
      <n-space :size="6">
        <n-radio-group v-model:value="layoutMode" size="tiny" name="layout">
          <n-radio-button value="force" label="力导向" />
          <n-radio-button value="circular" label="同心圆" />
          <n-radio-button value="tree" label="树形" />
        </n-radio-group>
        <n-select
          v-model:value="filterCategory"
          :options="categoryFilterOptions"
          placeholder="分类"
          size="tiny"
          clearable
          style="width:90px"
        />
        <n-select
          v-model:value="filterEdgeType"
          :options="edgeFilterOptions"
          placeholder="边类型"
          size="tiny"
          clearable
          style="width:90px"
        />
        <n-select
          v-model:value="filterIndegree"
          :options="indegreeFilterOptions"
          placeholder="入度"
          size="tiny"
          clearable
          style="width:80px"
        />
        <n-input v-model:value="filterQuery" placeholder="搜索节点..." size="tiny" clearable style="width:120px" />
        <n-button-group size="tiny">
          <n-button @click="zoomIn" quaternary title="放大"><template #icon><n-icon><ZoomIn /></n-icon></template></n-button>
          <n-button @click="zoomOut" quaternary title="缩小"><template #icon><n-icon><ZoomOut /></n-icon></template></n-button>
          <n-button @click="fitView" quaternary title="适应视图"><template #icon><n-icon><Maximize2 /></n-icon></template></n-button>
        </n-button-group>
        <n-divider vertical />
        <n-tag size="tiny" :bordered="false" type="default">正常</n-tag>
        <n-tag size="tiny" :bordered="false" type="error">断裂</n-tag>
        <n-tag size="tiny" :bordered="false" type="warning">循环</n-tag>
        <n-tag size="tiny" :bordered="false" type="info">自引用</n-tag>
      </n-space>
    </div>

    <div v-if="samplingNotice" class="sampling-notice">
      <n-icon size="16"><AlertCircle /></n-icon>
      <span>节点较多 ({{ graphData?.total_nodes || 0 }} 个)，已采样显示前 {{ graphData?.nodes?.length || 0 }} 个高入度节点</span>
    </div>

    <div v-if="loading" class="graph-loading">
      <n-spin size="large" />
      <n-text depth="3" style="margin-top:12px">正在分析文档依赖关系...</n-text>
    </div>

    <div v-else-if="error" class="graph-error">
      <n-result status="error" :title="error" size="medium">
        <template #footer>
          <n-button @click="loadGraph">重试</n-button>
        </template>
      </n-result>
    </div>

    <div v-else class="graph-container" ref="graphContainer">
      <v-chart
        ref="chartRef"
        :option="chartOption"
        autoresize
        style="width: 100%; height: 100%"
        @click="handleNodeClick"
      />
    </div>

    <n-drawer v-model:show="showDrawer" width="360" placement="right">
      <n-drawer-content :title="selectedNode?.title || '节点详情'">
        <n-descriptions label-placement="top" :column="1" size="small" v-if="selectedNode">
          <n-descriptions-item label="文件">{{ selectedNode.id }}</n-descriptions-item>
          <n-descriptions-item label="分类">
            <n-tag :bordered="false" size="tiny" :color="categoryColor((selectedNode as any).category)">{{ (selectedNode as any).category }}</n-tag>
          </n-descriptions-item>
          <n-descriptions-item label="被引用">{{ selectedNode.ref_count || 0 }} 次</n-descriptions-item>
        </n-descriptions>
        <template #footer>
          <n-space>
            <n-button @click="openDoc" type="primary" v-if="selectedNode">查看文档</n-button>
          </n-space>
        </template>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NIcon } from 'naive-ui'
import { ArrowLeft, ZoomIn, ZoomOut, Maximize2, AlertCircle } from 'lucide-vue-next'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { GraphChart } from 'echarts/charts'
import { TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import api from '../api/client'

use([GraphChart, TooltipComponent, LegendComponent, CanvasRenderer])

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const error = ref('')
const graphData = ref<{ nodes?: Array<Record<string, unknown>>; edges?: Array<Record<string, unknown>>; total_nodes?: number } | null>(null)
const selectedNode = ref<Record<string, unknown> | null>(null)
const showDrawer = ref(false)
const filterQuery = ref('')
const chartRef = ref<{ chart: { dispatchAction: (payload: Record<string, unknown>) => void } } | null>(null)

const layoutMode = ref<'force' | 'circular' | 'tree'>('force')
const filterCategory = ref<string | null>(null)
const filterEdgeType = ref<string | null>(null)
const filterIndegree = ref<string | null>(null)

const LIMIT = 300

const CATEGORY_COLORS: Record<string, string> = {
  physics: '#1E40AF', faction: '#7C3AED', character: '#EC4899',
  economy: '#F59E0B', geography: '#10B981', technique: '#3B82F6',
  culture: '#F97316', style: '#6366F1', meta: '#64748B',
}

function categoryColor(cat: string): string {
  return CATEGORY_COLORS[cat] || '#64748B'
}

const categories = Object.entries(CATEGORY_COLORS).map(([key, color]) => ({
  name: key, itemStyle: { color },
}))

const categoryFilterOptions = computed(() => [
  { label: '全部', value: null },
  ...Object.keys(CATEGORY_COLORS).map(k => ({ label: k, value: k })),
])

const edgeFilterOptions = [
  { label: '全部边', value: null },
  { label: '断裂边', value: 'broken' },
  { label: '循环边', value: 'cycle' },
]

const indegreeFilterOptions = [
  { label: '全部入度', value: null },
  { label: '0-5', value: '0-5' },
  { label: '6-20', value: '6-20' },
  { label: '21+', value: '21+' },
]

const samplingNotice = computed(() => {
  if (!graphData.value) return false
  const total = graphData.value.total_nodes || 0
  const shown = graphData.value.nodes?.length || 0
  return total > shown
})

function computeTreePositions(
  nodes: Array<Record<string, unknown>>,
  edges: Array<Record<string, unknown>>,
): Map<string, { x: number; y: number }> {
  const positions = new Map<string, { x: number; y: number }>()
  if (nodes.length === 0) return positions

  const indeg = new Map<string, number>()
  const adj = new Map<string, string[]>()
  for (const n of nodes) {
    indeg.set(n.id as string, 0)
    adj.set(n.id as string, [])
  }
  for (const e of edges) {
    const s = e.source as string
    const t = e.target as string
    if (adj.has(s) && indeg.has(t)) {
      adj.get(s)!.push(t)
      indeg.set(t, (indeg.get(t) || 0) + 1)
    }
  }

  const depth = new Map<string, number>()
  const queue: string[] = []
  for (const [id, deg] of indeg) {
    if (deg === 0) {
      depth.set(id, 0)
      queue.push(id)
    }
  }
  if (queue.length === 0 && nodes.length > 0) {
    const firstId = nodes[0].id as string
    depth.set(firstId, 0)
    queue.push(firstId)
  }

  while (queue.length > 0) {
    const cur = queue.shift()!
    const d = depth.get(cur) || 0
    for (const nb of adj.get(cur) || []) {
      if (!depth.has(nb)) {
        depth.set(nb, d + 1)
        queue.push(nb)
      }
    }
  }

  const maxAssigned = depth.size > 0 ? Math.max(...depth.values()) : 0
  for (const n of nodes) {
    if (!depth.has(n.id as string)) {
      depth.set(n.id as string, maxAssigned + 1)
    }
  }

  const layers = new Map<number, string[]>()
  for (const [id, d] of depth) {
    if (!layers.has(d)) layers.set(d, [])
    layers.get(d)!.push(id)
  }

  const maxDepth = Math.max(...layers.keys(), 1)
  for (const [d, ids] of layers) {
    const y = 100 + (d / Math.max(maxDepth, 1)) * 400
    const count = ids.length
    ids.forEach((id, i) => {
      const x = 100 + ((i + 0.5) / count) * 600
      positions.set(id, { x, y })
    })
  }
  return positions
}

const filteredGraphData = computed(() => {
  if (!graphData.value) return { nodes: [] as Array<Record<string, unknown>>, edges: [] as Array<Record<string, unknown>> }
  let nodes = [...(graphData.value.nodes || [])] as Array<Record<string, unknown>>
  let edges = [...(graphData.value.edges || [])] as Array<Record<string, unknown>>

  if (filterCategory.value) {
    const keepIds = new Set(
      nodes.filter(n => (n.category as string || 'meta') === filterCategory.value).map(n => n.id as string),
    )
    nodes = nodes.filter(n => keepIds.has(n.id as string))
    edges = edges.filter(e => keepIds.has(e.source as string) && keepIds.has(e.target as string))
  }

  if (filterEdgeType.value) {
    const edgeNodeIds = new Set<string>()
    const matchedEdges = edges.filter(e => {
      const et = e.edge_type || (e.broken ? 'broken' : 'normal')
      return et === filterEdgeType.value
    })
    for (const e of matchedEdges) {
      edgeNodeIds.add(e.source as string)
      edgeNodeIds.add(e.target as string)
    }
    if (filterEdgeType.value === 'broken') {
      const brokenTargets = new Set(matchedEdges.map(e => e.target as string))
      nodes = nodes.filter(n => edgeNodeIds.has(n.id as string) || brokenTargets.has(n.id as string))
    } else {
      nodes = nodes.filter(n => edgeNodeIds.has(n.id as string))
    }
    edges = matchedEdges
  }

  if (filterIndegree.value) {
    const indeg = new Map<string, number>()
    for (const e of edges) {
      const t = e.target as string
      indeg.set(t, (indeg.get(t) || 0) + 1)
    }
    nodes = nodes.filter(n => {
      const deg = indeg.get(n.id as string) || 0
      switch (filterIndegree.value) {
        case '0-5': return deg >= 0 && deg <= 5
        case '6-20': return deg >= 6 && deg <= 20
        case '21+': return deg >= 21
        default: return true
      }
    })
    const keepIds = new Set(nodes.map(n => n.id as string))
    edges = edges.filter(e => keepIds.has(e.source as string) && keepIds.has(e.target as string))
  }

  return { nodes, edges }
})

const visibleNodes = computed(() => {
  const { nodes, edges } = filteredGraphData.value
  if (!filterQuery.value.trim()) return { nodes, edges }
  const q = filterQuery.value.toLowerCase()
  const keepIds = new Set(
    nodes.filter(n => {
      const name = (n.id as string || '').toLowerCase()
      const title = (n.title as string || '').toLowerCase()
      return name.includes(q) || title.includes(q)
    }).map(n => n.id as string),
  )
  return {
    nodes: nodes.filter(n => keepIds.has(n.id as string)),
    edges: edges.filter(e => keepIds.has(e.source as string) && keepIds.has(e.target as string)),
  }
})

const chartOption = computed(() => {
  const { nodes, edges } = visibleNodes.value
  const nodeCount = nodes.length
  const isLarge = nodeCount > 100

  let treePositions: Map<string, { x: number; y: number }> | null = null
  if (layoutMode.value === 'tree') {
    treePositions = computeTreePositions(nodes, edges)
  }

  const nodeSerieData = nodes.map(n => ({
    name: n.id,
    id: n.id,
    title: n.title,
    category: categories.findIndex(c => c.name === (n.category || 'meta')),
    ref_count: n.ref_count || 0,
    symbolSize: Math.max(22, Math.min(70, (Number(n.ref_count) || 0) * 10 + 22)),
    itemStyle: {
      color: categoryColor(String(n.category || 'meta')),
    },
    ...(treePositions ? {
      x: treePositions.get(n.id as string)?.x,
      y: treePositions.get(n.id as string)?.y,
    } : {}),
  }))

  const serieLinks = edges.map(e => {
    const base = { source: e.source, target: e.target }
    const edgeType = e.edge_type || (e.broken ? 'broken' : 'normal')
    if (edgeType === 'broken') return { ...base, lineStyle: { color: '#EF4444', type: 'dashed' as const, width: 2 } }
    if (edgeType === 'self_ref') return { ...base, lineStyle: { color: '#818CF8', type: 'solid' as const, width: 2.5, curveness: 0.5 } }
    if (edgeType === 'cycle') return { ...base, lineStyle: { color: '#F59E0B', type: 'solid' as const, width: 2.5 } }
    return { ...base, lineStyle: { color: '#94A3B8', width: 1.5, opacity: 0.45 } }
  })

  const layoutModeVal = layoutMode.value === 'tree' ? 'none' : layoutMode.value

  return {
    tooltip: {
      formatter: (params: unknown) => {
        const p = params as { data?: { title?: string; category?: string; ref_count?: number }; name?: string }
        const d = p.data
        if (!d) return p.name || ''
        return `<b>${d.title || p.name}</b><br/>分类: ${d.category || '-'}<br/>被引用: ${d.ref_count || 0} 次`
      },
    },
    animation: !isLarge,
    animationDuration: isLarge ? 0 : 800,
    animationEasing: 'cubicOut' as const,
    series: [{
      type: 'graph',
      layout: layoutModeVal,
      roam: true,
      draggable: layoutMode.value !== 'tree',
      large: isLarge,
      largeThreshold: 100,
      force: layoutMode.value === 'force' ? {
        repulsion: Math.max(100, 260 - nodeCount * 0.3),
        edgeLength: [120, Math.min(350, 200 + nodeCount * 0.2)],
        gravity: 0.08,
        friction: 0.6,
      } : { repulsion: 260, edgeLength: [120, 350], gravity: 0.08, friction: 0.6 },
      data: nodeSerieData,
      links: serieLinks,
      categories: categories,
      label: {
        show: !isLarge || nodeCount <= 200,
        fontSize: isLarge ? 9 : 11,
        color: 'inherit',
        formatter: (p: { data?: { title?: string; name?: string } }) =>
          (p.data?.title || p.data?.name || '').slice(0, 14),
      },
      lineStyle: { curveness: 0.2, opacity: 0.5, width: 1.5 },
      emphasis: {
        focus: 'adjacency',
        blur: { itemStyle: { opacity: 0.15 }, lineStyle: { opacity: 0.1 } },
        lineStyle: { width: 3 },
        itemStyle: { shadowBlur: 12, shadowColor: 'rgba(79,70,229,0.4)' },
      },
      scaleLimit: { min: 0.3, max: 5 },
    }],
  }
})

function zoomIn() {
  chartRef.value?.chart.dispatchAction({ type: 'restore' })
}

function zoomOut() {
  chartRef.value?.chart.dispatchAction({ type: 'restore' })
}

function fitView() {
  chartRef.value?.chart.dispatchAction({ type: 'restore' })
}

function handleNodeClick(params: { dataType?: string; data?: unknown }) {
  if (params.dataType === 'node') {
    selectedNode.value = (params.data as Record<string, unknown>) || null
    showDrawer.value = true
  }
}

function openDoc() {
  if (selectedNode.value) {
    showDrawer.value = false
    router.push(`/packages/${route.params.id}/docs/${encodeURIComponent(String(selectedNode.value.id))}`)
  }
}

async function loadGraph() {
  loading.value = true; error.value = ''
  try {
    const res = await api.get(`/packages/${route.params.id}/graph`, { params: { limit: LIMIT } })
    const graph = res.data.graph as { nodes?: Array<Record<string, unknown>>; edges?: Array<Record<string, unknown>>; total_nodes?: number }
    graphData.value = graph
  } catch (e: unknown) {
    const err = e as { message?: string }
    error.value = err.message || '加载依赖图失败'
  } finally {
    loading.value = false
  }
}

watch(layoutMode, () => { /* chartOption recomputes */ })

onMounted(loadGraph)
</script>

<style scoped>
.graph-view { display: flex; flex-direction: column; height: calc(100vh - 60px); }
.graph-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 8px 16px; border-bottom: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-surface); gap: 8px; flex-wrap: wrap;
}
.graph-header-left { display: flex; align-items: center; gap: 10px; }
.graph-title { font-weight: 600; font-size: 15px; font-family: var(--shuxia-font-heading); white-space: nowrap; }
.graph-container { flex: 1; background: var(--shuxia-bg-base); min-height: 0; }
.graph-loading { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.graph-error { flex: 1; display: flex; align-items: center; justify-content: center; }
.sampling-notice {
  display: flex; align-items: center; gap: 6px;
  padding: 6px 16px; font-size: 13px;
  color: var(--n-warning-color, #F59E0B);
  background: var(--n-warning-color-suppl, rgba(245, 158, 11, 0.08));
  border-bottom: 1px solid var(--shuxia-border);
}
</style>
