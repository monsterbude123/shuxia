<template>
  <div class="ga-root">
    <div class="ga-header">
      <n-button text @click="router.back()">
        <template #icon><n-icon :size="16"><ArrowLeft /></n-icon></template>
        返回
      </n-button>
      <n-text strong style="font-size:16px;margin-left:8px">全局审计 · {{ novelTitle || novelId?.slice(0,8) }}</n-text>
      <n-button size="small" type="primary" style="margin-left:auto" @click="runAllAudits" :loading="loading">全部刷新</n-button>
    </div>

    <n-tabs v-model:value="activeTab" type="line" animated class="ga-tabs">
      <!-- Tab 1: 伏笔回收审计 -->
      <n-tab-pane name="foreshadow" tab="伏笔审计">
        <n-spin v-if="foreshadowLoading" style="display:flex;justify-content:center;padding:40px" />
        <n-empty v-else-if="!foreshadowData" description="点击「全部刷新」加载数据" style="padding:40px">
          <template #extra><n-button size="small" @click="loadForeshadows">加载</n-button></template>
        </n-empty>
        <div v-else class="ga-pane">
          <n-grid cols="4" x-gap="12" style="margin-bottom:16px">
            <n-gi><n-statistic label="总伏笔" :value="foreshadowData.total" /></n-gi>
            <n-gi><n-statistic label="已回收" :value="foreshadowData.resolved" /></n-gi>
            <n-gi>
              <n-statistic label="回收率">
                <span :style="{ color: foreshadowData.recovery_rate >= 90 ? 'var(--shuxia-success)' : 'var(--shuxia-error)', fontWeight: 700 }">
                  {{ foreshadowData.recovery_rate }}%
                </span>
              </n-statistic>
            </n-gi>
            <n-gi><n-statistic label="状态">
              <n-tag size="small" :type="foreshadowData.status==='健康'?'success':'warning'" :bordered="false" round>{{ foreshadowData.status }}</n-tag>
            </n-statistic></n-gi>
          </n-grid>
          <div style="display:flex;gap:16px;align-items:center;margin-bottom:12px">
            <v-chart v-if="fsPieOption" :option="fsPieOption" autoresize style="width:180px;height:180px" />
            <v-chart v-if="fsGaugeOption" :option="fsGaugeOption" autoresize style="width:160px;height:160px" />
          </div>
          <n-data-table :columns="fsColumns" :data="foreshadowData.details" :bordered="false" size="small" max-height="300" />
        </div>
      </n-tab-pane>

      <!-- Tab 2: 节奏热力图 -->
      <n-tab-pane name="rhythm" tab="节奏热力">
        <n-spin v-if="rhythmLoading" style="display:flex;justify-content:center;padding:40px" />
        <n-empty v-else-if="!rhythmData" description="点击「全部刷新」加载数据" style="padding:40px" />
        <div v-else class="ga-pane">
          <v-chart v-if="rhythmHeatOption" :option="rhythmHeatOption" autoresize style="width:100%;height:400px" @click="onHeatmapClick" />
          <div class="ga-legend" style="margin-top:8px">
            <span class="ga-legend-item"><span class="ga-legend-swatch" style="background:#d03050"></span> &lt;60</span>
            <span class="ga-legend-item"><span class="ga-legend-swatch" style="background:#f0a020"></span> 60-80</span>
            <span class="ga-legend-item"><span class="ga-legend-swatch" style="background:#18a058"></span> &gt;80</span>
          </div>
        </div>
      </n-tab-pane>

      <!-- Tab 3: 涟漪传播 -->
      <n-tab-pane name="ripple" tab="涟漪传播">
        <n-spin v-if="rippleLoading" style="display:flex;justify-content:center;padding:40px" />
        <div v-else class="ga-pane">
          <n-form-item label="变更概念" style="max-width:400px">
            <n-input v-model:value="rippleConcept" placeholder="输入概念名称..." size="small" @keyup.enter="runRipple" />
          </n-form-item>
          <n-button size="small" type="primary" @click="runRipple" :loading="rippleLoading" style="margin-bottom:12px">分析涟漪</n-button>
          <div v-if="rippleData">
            <n-grid cols="3" x-gap="12" style="margin-bottom:12px">
              <n-gi><n-statistic label="影响节点" :value="rippleData.total_affected" /></n-gi>
              <n-gi><n-statistic label="最大跳数" :value="rippleData.max_hops" /></n-gi>
              <n-gi><n-statistic label="严重度">
                <n-tag size="small" :type="rippleData.severity>=4?'error':rippleData.severity>=3?'warning':'info'" :bordered="false" round>{{ rippleData.severity_label }}</n-tag>
              </n-statistic></n-gi>
            </n-grid>
            <v-chart v-if="rippleGraphOption" :option="rippleGraphOption" autoresize style="width:100%;height:300px" />
            <div v-for="hop in rippleData.hops" :key="hop.hop" class="ga-hop" style="margin-top:8px">
              <n-tag size="tiny" type="info" :bordered="false" round>第 {{ hop.hop }} 跳 ({{ hop.nodes.length }} 节点)</n-tag>
              <n-space :size="4" :wrap="true" style="margin-left:8px">
                <n-tag v-for="n in hop.nodes" :key="n" size="tiny" :bordered="false">{{ n }}</n-tag>
              </n-space>
            </div>
          </div>
        </div>
      </n-tab-pane>

      <!-- Tab 4: 宪法终审 -->
      <n-tab-pane name="constitution" tab="宪法终审">
        <n-spin v-if="constitutionLoading" style="display:flex;justify-content:center;padding:40px" />
        <n-empty v-else-if="!constitutionData" description="点击「全部刷新」加载数据" style="padding:40px" />
        <div v-else class="ga-pane">
          <n-h3 prefix="bar">总览</n-h3>
          <n-grid cols="3" x-gap="12" style="margin-bottom:16px">
            <n-gi><n-statistic label="扫描章节" :value="constitutionData.total_chapters" /></n-gi>
            <n-gi><n-statistic label="违规总数" :value="constitutionData.total_violations" /></n-gi>
            <n-gi><n-statistic label="公理合规" :value="Object.values(constitutionData.axiom_checks).every((a:any)=>a.passed)?'全部通过':'存在问题'" /></n-gi>
          </n-grid>
          <n-h3 prefix="bar">违规分类</n-h3>
          <n-collapse>
            <n-collapse-item v-for="(v, k) in constitutionData.by_severity" :key="k" :name="k">
              <template #header>
                <n-tag size="small" :bordered="false" :type="k==='constitution_violation'?'error':k==='concept_deprecation'?'warning':'default'" round>{{ severityLabels[k] || k }}</n-tag>
                <span style="margin-left:8px;font-size:12px">{{ v.count }} 条</span>
              </template>
              <div v-for="item in v.items" :key="item.line + item.chapter_number" class="ga-violation-item">
                <n-tag size="tiny" type="info" :bordered="false" style="cursor:pointer" @click="goToChapter(item.chapter_number)">Ch.{{ item.chapter_number }} L{{ item.line }}</n-tag>
                <span class="ga-v-alias">{{ item.alias }}</span>
                <span class="ga-v-arrow">&rarr;</span>
                <span class="ga-v-canonical">{{ item.canonical }}</span>
              </div>
            </n-collapse-item>
          </n-collapse>
          <n-h3 prefix="bar" style="margin-top:16px">公理合规</n-h3>
          <div v-for="(a, key) in constitutionData.axiom_checks" :key="key" class="ga-axiom-item">
            <n-tag size="small" :type="a.passed?'success':'error'" :bordered="false" round>{{ a.passed ? 'PASS' : 'FAIL' }}</n-tag>
            <span style="margin-left:8px;font-size:12px">{{ key }}</span>
          </div>
        </div>
      </n-tab-pane>

      <!-- Tab 5: 创意终审 -->
      <n-tab-pane name="creative" tab="创意终审">
        <n-spin v-if="creativeLoading" style="display:flex;justify-content:center;padding:40px" />
        <n-empty v-else-if="!creativeData" description="点击「全部刷新」加载数据" style="padding:40px" />
        <div v-else class="ga-pane">
          <n-h3 prefix="bar">主题信号热力</n-h3>
          <v-chart v-if="creativeHeatOption" :option="creativeHeatOption" autoresize style="width:100%;height:300px" @click="onCreativeHeatClick" />
          <n-h3 prefix="bar" style="margin-top:16px">角色出场分布</n-h3>
          <n-data-table :columns="charColumns" :data="charTableData" :bordered="false" size="small" max-height="300" />
          <n-h3 prefix="bar" style="margin-top:16px">审美一致性</n-h3>
          <n-text depth="2" style="font-size:12px">{{ creativeData.style_consistency.note }}：{{ creativeData.style_consistency.style_marker_count }} 处风格标记</n-text>
          <n-h3 prefix="bar" style="margin-top:16px">全局建议</n-h3>
          <n-ul>
            <n-li v-for="s in creativeData.global_suggestions" :key="s">{{ s }}</n-li>
          </n-ul>
        </div>
      </n-tab-pane>
    </n-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { ArrowLeft } from "lucide-vue-next"
import * as writingApi from "../../api/writing"
import { useToast } from "../../composables/useToast"
import VChart from 'vue-echarts'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const novelId = computed(() => route.params.novelId as string)
const novelTitle = ref("")
const activeTab = ref("foreshadow")
const loading = ref(false)

// ── 伏笔审计 ──
const foreshadowData = ref<any>(null)
const foreshadowLoading = ref(false)

const fsColumns = [
  { title: "描述", key: "description", ellipsis: { tooltip: true }, width: 300 },
  { title: "埋设章", key: "planted_chapter", width: 80 },
  { title: "触发章", key: "trigger_chapter", width: 80 },
  { title: "回收章", key: "resolved_chapter", width: 80 },
  { title: "状态", key: "status", width: 80, render: (row: any) => {
    const m: Record<string,string> = { planted: "已埋", triggered: "已触发", resolved: "已回收", abandoned: "已弃" }
    return m[row.status] || row.status
  }},
]

// ── 节奏热力 ──
const rhythmData = ref<any>(null)
const rhythmLoading = ref(false)

// ── 涟漪 ──
const rippleConcept = ref("")
const rippleData = ref<any>(null)
const rippleLoading = ref(false)

// ── 宪法 ──
const constitutionData = ref<any>(null)
const constitutionLoading = ref(false)

const severityLabels: Record<string,string> = {
  constitution_violation: "宪法规约违反",
  concept_deprecation: "概念废弃",
  term_residual: "术语残留",
}

// ── 创意 ──
const creativeData = ref<any>(null)
const creativeLoading = ref(false)

const charColumns = [
  { title: "角色", key: "name", width: 80 },
  { title: "出场次数", key: "appearances", width: 80 },
  { title: "出场章节", key: "chapters", ellipsis: { tooltip: true } },
]

const charTableData = computed(() => {
  if (!creativeData.value?.character_appearances) return []
  return Object.entries(creativeData.value.character_appearances).map(([name, v]: [string, any]) => ({
    name,
    appearances: v.total_appearances,
    chapters: v.chapters.join(", "),
  }))
})

// ── ECharts Options ──
const creativeHeatOption = computed(() => {
  if (!creativeData.value?.theme_heatmap?.length) return null
  const data = creativeData.value.theme_heatmap
  const chapters = data.map((h: any) => h.number)
  const heatData = data.map((h: any, i: number) => [i, 0, h.theme_signal_density])
  return {
    tooltip: { position: 'top', formatter: (p: any) => 'Ch.' + chapters[p.data[0]] + ' · 密度: ' + p.data[2].toFixed(1) + '/千字' },
    grid: { left: 50, right: 20, top: 10, bottom: 40 },
    xAxis: { type: 'category', data: chapters.map((c: number) => 'Ch.' + c), axisLabel: { fontSize: 10, rotate: 45 } },
    yAxis: { type: 'category', data: ['主题密度'], axisLabel: { fontSize: 10 } },
    visualMap: { min: 0, max: 15, calculable: true, orient: 'horizontal', left: 'center', bottom: 0,
      inRange: { color: ['#d03050', '#f0a020', '#18a058'] } },
    series: [{ type: 'heatmap', data: heatData, label: { show: true, fontSize: 9, formatter: (p: any) => p.data[2].toFixed(1) }, emphasis: { itemStyle: { shadowBlur: 10 } } }],
  }
})

function onCreativeHeatClick(params: any) {
  if (params.data && creativeData.value?.theme_heatmap) {
    const ch = creativeData.value.theme_heatmap[params.data[0]]
    if (ch) goToChapter(ch.number)
  }
}

// ── ECharts Options ──
const fsPieOption = computed(() => {
  if (!foreshadowData.value) return null
  const d = foreshadowData.value
  return {
    tooltip: { trigger: 'item' },
    series: [{
      type: 'pie', radius: ['40%', '70%'], center: ['50%', '50%'],
      label: { fontSize: 10 },
      data: [
        { value: d.planted, name: '已布设', itemStyle: { color: '#3b82f6' } },
        { value: d.triggered, name: '已触发', itemStyle: { color: '#f59e0b' } },
        { value: d.resolved, name: '已回收', itemStyle: { color: '#22c55e' } },
        { value: d.abandoned, name: '已弃', itemStyle: { color: '#94a3b8' } },
      ].filter(x => x.value > 0),
    }],
  }
})

const fsGaugeOption = computed(() => {
  if (!foreshadowData.value) return null
  const rate = foreshadowData.value.recovery_rate
  return {
    series: [{
      type: 'gauge', startAngle: 210, endAngle: -30, center: ['50%', '55%'], radius: '85%',
      min: 0, max: 100,
      axisLine: { lineStyle: { width: 12, color: [[0.9, '#22c55e'], [0.7, '#f59e0b'], [1, '#ef4444']] } },
      pointer: { length: '60%', width: 4, itemStyle: { color: 'auto' } },
      detail: { valueAnimation: true, fontSize: 16, formatter: '{value}%', offsetCenter: [0, '70%'] },
      data: [{ value: rate, name: '回收率' }],
    }],
  }
})

const rhythmHeatOption = computed(() => {
  if (!rhythmData.value?.rhythm?.length) return null
  const data = rhythmData.value.rhythm
  const dims = ['world_building', 'society', 'character', 'plot', 'theme', 'aesthetic']
  const dimLabels: Record<string,string> = { world_building: '世界观', society: '社会', character: '人物', plot: '情节', theme: '主题', aesthetic: '审美' }
  const chapters = data.map((r: any) => r.chapter)
  const heatData: any[] = []
  data.forEach((r: any) => {
    dims.forEach((dim, di) => {
      heatData.push([r.chapter - 1, di, r.dimensions?.[dim] || 0])
    })
  })
  return {
    tooltip: {
      position: 'top',
      formatter: (p: any) => {
        const ch = chapters[p.data[0]]
        const dim = dimLabels[dims[p.data[1]]] || dims[p.data[1]]
        return 'Ch.' + ch + ' · ' + dim + ': ' + p.data[2] + '分'
      }
    },
    grid: { left: 60, right: 20, top: 10, bottom: 40 },
    xAxis: { type: 'category', data: chapters.map((c: number) => 'Ch.' + c), axisLabel: { fontSize: 10, rotate: 45 } },
    yAxis: { type: 'category', data: dims.map((d: string) => dimLabels[d]), axisLabel: { fontSize: 10 } },
    visualMap: { min: 0, max: 100, calculable: true, orient: 'horizontal', left: 'center', bottom: 0,
      inRange: { color: ['#d03050', '#f0a020', '#18a058'] } },
    series: [{ type: 'heatmap', data: heatData, label: { show: false }, emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.5)' } } }],
  }
})

function onHeatmapClick(params: any) {
  if (params.data && rhythmData.value?.rhythm) {
    const chIdx = params.data[0]
    const ch = rhythmData.value.rhythm[chIdx]
    if (ch) goToChapter(ch.chapter)
  }
}

const rippleGraphOption = computed(() => {
  if (!rippleData.value?.hops?.length) return null
  const nodes: any[] = [{ name: rippleData.value.changed, symbolSize: 40, itemStyle: { color: '#ef4444' }, label: { show: true, fontSize: 11 } }]
  const edges: any[] = []
  const hopColors = ['#f59e0b', '#eab308', '#84cc16', '#22c55e']
  rippleData.value.hops.forEach((hop: any) => {
    hop.nodes.forEach((n: string) => {
      nodes.push({ name: n, symbolSize: 20, itemStyle: { color: hopColors[Math.min(hop.hop - 1, 3)] }, label: { show: true, fontSize: 9 } })
      edges.push({ source: rippleData.value.changed, target: n, lineStyle: { color: hopColors[Math.min(hop.hop - 1, 3)], width: 1, curveness: 0.2 } })
    })
  })
  // Deduplicate nodes
  const seen = new Set<string>()
  const uniqNodes = nodes.filter(n => { if (seen.has(n.name)) return false; seen.add(n.name); return true })
  return {
    tooltip: {},
    series: [{
      type: 'graph', layout: 'force', roam: true, draggable: true,
      force: { repulsion: 300, edgeLength: [80, 200], gravity: 0.1 },
      data: uniqNodes, links: edges,
      emphasis: { focus: 'adjacency' },
    }],
  }
})

// ── Methods ──

// ── Methods ──
async function loadForeshadows() {
  foreshadowLoading.value = true
  try { const { data } = await writingApi.auditForeshadows(novelId.value); foreshadowData.value = data }
  catch (e) { toast.error('加载伏笔审计失败') }
  finally { foreshadowLoading.value = false }
}

async function loadRhythm() {
  rhythmLoading.value = true
  try { const { data } = await writingApi.auditRhythm(novelId.value); rhythmData.value = data }
  catch (e) { toast.error('加载节奏热力失败') }
  finally { rhythmLoading.value = false }
}

async function runRipple() {
  if (!rippleConcept.value.trim()) return
  rippleLoading.value = true
  try {
    const { data } = await writingApi.auditRipple(novelId.value, {
      changed_concept: rippleConcept.value,
      concept_graph: {},
    })
    rippleData.value = data
  } catch (e) { toast.error('涟漪分析失败') }
  finally { rippleLoading.value = false }
}

async function loadConstitution() {
  constitutionLoading.value = true
  try { const { data } = await writingApi.auditConstitution(novelId.value); constitutionData.value = data }
  catch (e) { toast.error('加载宪法审计失败') }
  finally { constitutionLoading.value = false }
}

async function loadCreative() {
  creativeLoading.value = true
  try { const { data } = await writingApi.auditCreative(novelId.value); creativeData.value = data }
  catch (e) { toast.error('加载创意审计失败') }
  finally { creativeLoading.value = false }
}

async function runAllAudits() {
  loading.value = true
  await Promise.all([loadForeshadows(), loadRhythm(), loadConstitution(), loadCreative()])
  loading.value = false
}

function goToChapter(num: number) {
  router.push(`/writing/chapter/${novelId.value}?ch=${num}`)
}

onMounted(async () => {
  try {
    const { data } = await writingApi.getNovelContext(novelId.value)
    novelTitle.value = data.title || ""
  } catch { /* ignore */ }
  runAllAudits()
})
</script>

<style scoped>
.ga-root { height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
.ga-header { display: flex; align-items: center; gap: 10px; padding: 12px 20px; flex-shrink: 0; border-bottom: 1px solid var(--shuxia-border); }
.ga-tabs { flex: 1; overflow: hidden; display: flex; flex-direction: column; }
.ga-tabs :deep(.n-tabs-pane-wrapper) { flex: 1; overflow-y: auto; padding: 12px 20px; }
.ga-pane { max-width: 900px; }
.ga-heatmap-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(60px, 1fr)); gap: 4px; }
.ga-heatmap-sm { grid-template-columns: repeat(auto-fill, minmax(40px, 1fr)); }
.ga-heatmap-cell { text-align: center; padding: 8px 4px; border-radius: 4px; cursor: pointer; transition: transform 0.1s; }
.ga-heatmap-cell:hover { transform: scale(1.05); }
.ga-hc-ch { font-size: 11px; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-primary); display: block; }
.ga-hc-score { font-size: 10px; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-secondary); }
.ga-legend { display: flex; gap: 16px; margin-top: 8px; font-size: 11px; color: var(--shuxia-text-muted); }
.ga-legend-swatch { display: inline-block; width: 12px; height: 12px; border-radius: 2px; vertical-align: middle; margin-right: 4px; }
.ga-hop { margin-bottom: 8px; display: flex; align-items: flex-start; }
.ga-violation-item { padding: 3px 0; font-size: 11px; display: flex; align-items: center; gap: 4px; }
.ga-v-alias { color: var(--shuxia-error); font-weight: 500; }
.ga-v-arrow { color: var(--shuxia-text-muted); }
.ga-v-canonical { color: var(--shuxia-success); }
.ga-axiom-item { margin: 4px 0; }
</style>
