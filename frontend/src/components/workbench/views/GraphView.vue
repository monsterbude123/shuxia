<template>
  <div class="graph-view">
    <div class="graph-header">
      <div class="graph-header-left">
        <span class="graph-title">角色关系图</span>
        <n-tag v-if="graphData" size="small" :bordered="false" type="info">
          {{ graphData.nodes?.length || 0 }} 节点 · {{ graphData.edges?.length || 0 }} 边
        </n-tag>
      </div>
      <n-space :size="6" align="center">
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
          style="width:100px"
        />
        <n-select
          v-model:value="filterEdgeType"
          :options="edgeFilterOptions"
          placeholder="关系类型"
          size="tiny"
          clearable
          style="width:110px"
        />
        <n-select
          v-model:value="filterIndegree"
          :options="indegreeFilterOptions"
          placeholder="入度"
          size="tiny"
          clearable
          style="width:90px"
        />
        <n-input v-model:value="filterQuery" placeholder="搜索角色..." size="tiny" clearable style="width:130px" />
        <n-button-group size="tiny">
          <n-button @click="zoomIn" quaternary title="放大"><template #icon><n-icon><ZoomIn /></n-icon></template></n-button>
          <n-button @click="zoomOut" quaternary title="缩小"><template #icon><n-icon><ZoomOut /></n-icon></template></n-button>
          <n-button @click="fitView" quaternary title="适应视图"><template #icon><n-icon><Maximize2 /></n-icon></template></n-button>
        </n-button-group>
        <n-divider vertical />
        <n-tag size="tiny" :bordered="false" type="success">盟友</n-tag>
        <n-tag size="tiny" :bordered="false" type="error">敌人</n-tag>
        <n-tag size="tiny" :bordered="false" type="warning">师徒</n-tag>
        <n-tag size="tiny" :bordered="false" type="info">合作</n-tag>
      </n-space>
    </div>

    <div v-if="loading" class="graph-loading">
      <n-spin size="large" />
      <n-text depth="3" style="margin-top:12px">正在加载角色关系...</n-text>
    </div>

    <div v-else-if="error" class="graph-error">
      <n-result status="error" :title="error" size="medium">
        <template #footer>
          <n-button @click="loadGraph">重试</n-button>
        </template>
      </n-result>
    </div>

    <div v-else-if="empty" class="graph-error">
      <n-result status="info" title="暂无角色数据" size="medium">
        <template #footer>
          <n-text depth="3">请先运行剧情设计以生成角色关系</n-text>
        </template>
      </n-result>
    </div>

    <div v-else class="graph-container">
      <v-chart
        ref="chartRef"
        :option="chartOption"
        autoresize
        style="width: 100%; height: 100%"
        @click="handleNodeClick"
      />
    </div>

    <n-drawer v-model:show="showDrawer" width="360" placement="right">
      <n-drawer-content :title="selectedNode?.title || '角色详情'">
        <n-descriptions label-placement="top" :column="1" size="small" v-if="selectedNode">
          <n-descriptions-item label="角色名">{{ selectedNode.title }}</n-descriptions-item>
          <n-descriptions-item label="分类">
            <n-tag :bordered="false" size="tiny" :color="categoryColor((selectedNode as any).category)">{{ (selectedNode as any).category || '未分类' }}</n-tag>
          </n-descriptions-item>
          <n-descriptions-item label="关系数">{{ selectedNode.ref_count || 0 }} 条</n-descriptions-item>
          <n-descriptions-item label="特质" v-if="(selectedNode as any).traits?.length">
            <n-space :size="4">
              <n-tag v-for="t in (selectedNode as any).traits" :key="t" size="tiny" :bordered="false" type="warning" round>{{ t }}</n-tag>
            </n-space>
          </n-descriptions-item>
        </n-descriptions>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { NIcon } from 'naive-ui'
import { ZoomIn, ZoomOut, Maximize2 } from 'lucide-vue-next'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { GraphChart } from 'echarts/charts'
import { TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { getCharacters } from '../../../api/writing'

use([GraphChart, TooltipComponent, LegendComponent, CanvasRenderer])

const route = useRoute()
const novelId = computed(() => (route.params.novelId as string) || '')

const loading = ref(true)
const error = ref('')
const empty = ref(false)
const graphData = ref<{ nodes: GraphNode[]; edges: GraphEdge[] } | null>(null)
const selectedNode = ref<GraphNode | null>(null)
const showDrawer = ref(false)
const filterQuery = ref('')
const chartRef = ref<{ chart: { dispatchAction: (payload: Record<string, unknown>) => void } } | null>(null)

const layoutMode = ref<'force' | 'circular' | 'tree'>('force')
const filterCategory = ref<string | null>(null)
const filterEdgeType = ref<string | null>(null)
const filterIndegree = ref<string | null>(null)

interface GraphNode {
  id: string
  title: string
  category: string
  ref_count: number
  traits?: string[]
  role?: string
}

interface GraphEdge {
  source: string
  target: string
  edge_type: string
  description?: string
}

interface CastRelation {
  id: string
  novel_id: string
  character_name: string
  relations: string
  created_at?: string
  updated_at?: string
}

interface ImportedCharacter {
  name: string
  role?: string
  traits?: string[] | string
  description?: string
  source?: string
}

const CATEGORY_COLORS: Record<string, string> = {
  '主角': '#22C55E',
  '女主': '#EC4899',
  '反派': '#EF4444',
  '配角': '#F59E0B',
  '中立': '#3B82F6',
  '未分类': '#64748B',
}

function categoryColor(cat: string): { color: string } {
  return { color: CATEGORY_COLORS[cat] || CATEGORY_COLORS['未分类'] }
}

const categories = Object.entries(CATEGORY_COLORS).map(([key, color]) => ({
  name: key,
  itemStyle: { color },
}))

const categoryFilterOptions = computed(() => [
  { label: '全部', value: null },
  ...Object.keys(CATEGORY_COLORS).map(k => ({ label: k, value: k })),
])

const RELATION_TYPES = ['盟友', '敌人', '师徒', '对抗', '竞争', '压制', '合作', '中立', '利用']

const edgeFilterOptions = computed(() => {
  const opts: Array<{ label: string; value: string | null }> = [{ label: '全部关系', value: null }]
  const existing = new Set<string>()
  if (graphData.value) {
    for (const e of graphData.value.edges) existing.add(e.edge_type)
  }
  for (const t of RELATION_TYPES) {
    if (existing.has(t)) opts.push({ label: t, value: t })
  }
  // 包含其他未识别类型
  for (const t of existing) {
    if (!RELATION_TYPES.includes(t)) opts.push({ label: t, value: t })
  }
  return opts
})

const indegreeFilterOptions = [
  { label: '全部入度', value: null },
  { label: '0-2', value: '0-2' },
  { label: '3-5', value: '3-5' },
  { label: '6+', value: '6+' },
]

function parseRelations(rel: CastRelation): Array<{ target: string; type: string; description?: string }> {
  try {
    const parsed = typeof rel.relations === 'string' ? JSON.parse(rel.relations) : (rel.relations || [])
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function parseTraits(raw: string[] | string | undefined): string[] {
  if (!raw) return []
  if (Array.isArray(raw)) return raw
  if (typeof raw === 'string') return raw.split(',').map(s => s.trim()).filter(Boolean)
  return []
}

function computeTreePositions(
  nodes: GraphNode[],
  edges: GraphEdge[],
): Map<string, { x: number; y: number }> {
  const positions = new Map<string, { x: number; y: number }>()
  if (nodes.length === 0) return positions

  const indeg = new Map<string, number>()
  const adj = new Map<string, string[]>()
  for (const n of nodes) {
    indeg.set(n.id, 0)
    adj.set(n.id, [])
  }
  for (const e of edges) {
    if (adj.has(e.source) && indeg.has(e.target)) {
      adj.get(e.source)!.push(e.target)
      indeg.set(e.target, (indeg.get(e.target) || 0) + 1)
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
    depth.set(nodes[0].id, 0)
    queue.push(nodes[0].id)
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
    if (!depth.has(n.id)) depth.set(n.id, maxAssigned + 1)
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
  if (!graphData.value) return { nodes: [] as GraphNode[], edges: [] as GraphEdge[] }
  let nodes = [...graphData.value.nodes]
  let edges = [...graphData.value.edges]

  if (filterCategory.value) {
    const keepIds = new Set(
      nodes.filter(n => n.category === filterCategory.value).map(n => n.id),
    )
    nodes = nodes.filter(n => keepIds.has(n.id))
    edges = edges.filter(e => keepIds.has(e.source) && keepIds.has(e.target))
  }

  if (filterEdgeType.value) {
    const matchedEdges = edges.filter(e => e.edge_type === filterEdgeType.value)
    const edgeNodeIds = new Set<string>()
    for (const e of matchedEdges) {
      edgeNodeIds.add(e.source)
      edgeNodeIds.add(e.target)
    }
    nodes = nodes.filter(n => edgeNodeIds.has(n.id))
    edges = matchedEdges
  }

  if (filterIndegree.value) {
    const indeg = new Map<string, number>()
    for (const e of edges) {
      indeg.set(e.target, (indeg.get(e.target) || 0) + 1)
    }
    nodes = nodes.filter(n => {
      const deg = indeg.get(n.id) || 0
      switch (filterIndegree.value) {
        case '0-2': return deg >= 0 && deg <= 2
        case '3-5': return deg >= 3 && deg <= 5
        case '6+': return deg >= 6
        default: return true
      }
    })
    const keepIds = new Set(nodes.map(n => n.id))
    edges = edges.filter(e => keepIds.has(e.source) && keepIds.has(e.target))
  }

  return { nodes, edges }
})

const visibleNodes = computed(() => {
  const { nodes, edges } = filteredGraphData.value
  if (!filterQuery.value.trim()) return { nodes, edges }
  const q = filterQuery.value.toLowerCase()
  const keepIds = new Set(
    nodes.filter(n => {
      const name = n.id.toLowerCase()
      const title = n.title.toLowerCase()
      return name.includes(q) || title.includes(q)
    }).map(n => n.id),
  )
  return {
    nodes: nodes.filter(n => keepIds.has(n.id)),
    edges: edges.filter(e => keepIds.has(e.source) && keepIds.has(e.target)),
  }
})

const RELATION_COLORS: Record<string, string> = {
  '盟友': '#22C55E',
  '敌人': '#EF4444',
  '师徒': '#F59E0B',
  '对抗': '#EF4444',
  '竞争': '#F97316',
  '压制': '#DC2626',
  '合作': '#10B981',
  '中立': '#94A3B8',
  '利用': '#8B5CF6',
}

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
    category: categories.findIndex(c => c.name === n.category),
    ref_count: n.ref_count,
    traits: n.traits,
    role: n.role,
    symbolSize: Math.max(22, Math.min(70, n.ref_count * 10 + 22)),
    itemStyle: {
      color: CATEGORY_COLORS[n.category] || CATEGORY_COLORS['未分类'],
    },
    ...(treePositions ? {
      x: treePositions.get(n.id)?.x,
      y: treePositions.get(n.id)?.y,
    } : {}),
  }))

  const serieLinks = edges.map(e => {
    const color = RELATION_COLORS[e.edge_type] || '#94A3B8'
    return {
      source: e.source,
      target: e.target,
      lineStyle: { color, width: 2, opacity: 0.6, curveness: 0.2 },
      label: {
        show: !isLarge,
        formatter: e.edge_type,
        fontSize: 10,
        color: '#64748B',
      },
    }
  })

  const layoutModeVal = layoutMode.value === 'tree' ? 'none' : layoutMode.value

  return {
    tooltip: {
      formatter: (params: unknown) => {
        const p = params as { data?: { title?: string; category?: string; ref_count?: number; name?: string }; dataType?: string; name?: string }
        if (p.dataType === 'edge') {
          const d = p.data as { source?: string; target?: string; label?: { formatter?: string } }
          return `<b>${d.source}</b> → <b>${d.target}</b><br/>关系: ${d.label?.formatter || '-'}`
        }
        const d = p.data
        if (!d) return p.name || ''
        return `<b>${d.title || p.name}</b><br/>分类: ${d.category || '-'}<br/>关系数: ${d.ref_count || 0}`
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
        repulsion: Math.max(120, 300 - nodeCount * 0.5),
        edgeLength: [100, Math.min(300, 180 + nodeCount * 0.2)],
        gravity: 0.1,
        friction: 0.6,
      } : { repulsion: 300, edgeLength: [100, 300], gravity: 0.1, friction: 0.6 },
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
        itemStyle: { shadowBlur: 12, shadowColor: 'rgba(99,102,241,0.4)' },
      },
      scaleLimit: { min: 0.3, max: 5 },
    }],
  }
})

function zoomIn() {
  // ponytail: ECharts graph 无原生 zoomIn action，用 restore 重置视图后用户可滚轮放大 | 触发条件: 接入 graph 缩放控制 API 后升级 | 添加日期: 2026-06-25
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
    const data = params.data as GraphNode & { name?: string }
    if (data) {
      selectedNode.value = {
        id: data.id || data.name || '',
        title: data.title || data.name || '',
        category: data.category as unknown as string,
        ref_count: data.ref_count || 0,
        traits: data.traits,
        role: data.role,
      }
      showDrawer.value = true
    }
  }
}

async function loadGraph() {
  if (!novelId.value) {
    error.value = '缺少 novelId'
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  empty.value = false
  try {
    const res = await getCharacters(novelId.value)
    // ponytail: writing.ts 中 characters 类型定义为 CastRelation[]，但后端实际返回 ImportedCharacter[] 结构 | 触发条件: 修正 writing.ts 类型定义后可移除 unknown cast | 添加日期: 2026-06-25
    const imported = (res.data.characters || []) as unknown as ImportedCharacter[]
    const relations = (res.data.cast_relations || []) as CastRelation[]

    // 角色名 → 导入信息映射（含 role/traits）
    const charMap = new Map<string, ImportedCharacter>()
    for (const c of imported) charMap.set(c.name, c)

    const nodes: GraphNode[] = []
    const edges: GraphEdge[] = []
    const nodeSet = new Set<string>()

    for (const rel of relations) {
      const name = rel.character_name
      if (!name) continue
      if (!nodeSet.has(name)) {
        nodeSet.add(name)
        const importedChar = charMap.get(name)
        const role = importedChar?.role || '未分类'
        const traits = parseTraits(importedChar?.traits)
        const rels = parseRelations(rel)
        nodes.push({
          id: name,
          title: name,
          category: role,
          ref_count: rels.length,
          traits,
          role,
        })
      }
      for (const r of parseRelations(rel)) {
        if (!r.target) continue
        if (!nodeSet.has(r.target)) {
          nodeSet.add(r.target)
          const importedTarget = charMap.get(r.target)
          const targetRole = importedTarget?.role || '未分类'
          nodes.push({
            id: r.target,
            title: r.target,
            category: targetRole,
            ref_count: 0,
            traits: parseTraits(importedTarget?.traits),
            role: targetRole,
          })
        }
        edges.push({
          source: name,
          target: r.target,
          edge_type: r.type || '中立',
          description: r.description,
        })
      }
    }

    // 补充导入但无关系的角色
    for (const c of imported) {
      if (!nodeSet.has(c.name)) {
        nodeSet.add(c.name)
        nodes.push({
          id: c.name,
          title: c.name,
          category: c.role || '未分类',
          ref_count: 0,
          traits: parseTraits(c.traits),
          role: c.role,
        })
      }
    }

    if (nodes.length === 0) {
      empty.value = true
      graphData.value = null
    } else {
      graphData.value = { nodes, edges }
    }
  } catch (e: unknown) {
    const err = e as { message?: string }
    error.value = err.message || '加载角色关系失败'
  } finally {
    loading.value = false
  }
}

onMounted(loadGraph)
</script>

<style scoped>
.graph-view { display: flex; flex-direction: column; height: 100%; min-height: 0; }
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
</style>
