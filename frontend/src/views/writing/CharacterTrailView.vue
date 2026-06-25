<template>
  <div class="trail-view">
    <!-- 工具栏 -->
    <div class="trail-toolbar">
      <n-space align="center">
        <n-icon :size="18"><Filter /></n-icon>
        <n-select
          v-model:value="volumeFilter"
          :options="volumeOptions"
          placeholder="全部卷"
          clearable
          style="width: 120px"
          size="small"
        />
        <n-button
          size="small"
          type="primary"
          secondary
          :loading="generating"
          @click="handleGenerate"
        >
          自动生成动线
        </n-button>
        <n-button
          size="small"
          quaternary
          @click="showRight = !showRight"
        >
          {{ showRight ? '隐藏' : '显示' }}地图
        </n-button>
      </n-space>
      <n-text depth="3" style="font-size: 12px">
        已选 {{ selectedChars.length }} / {{ characters.length }} 角色 · {{ filteredTrails.length }} 条动线
      </n-text>
    </div>

    <!-- 三面板 -->
    <div class="trail-panels">
      <!-- 左侧：角色列表 -->
      <aside class="trail-left">
        <div class="panel-header">
          <n-icon :size="16"><User /></n-icon>
          <n-text strong>角色</n-text>
        </div>
        <n-scrollbar style="flex:1;min-height:0">
          <n-checkbox-group v-model:value="selectedChars">
            <div
              v-for="ch in characters"
              :key="ch.character_name"
              class="char-item"
              :class="{ active: selectedChars.includes(ch.character_name) }"
            >
              <n-checkbox :value="ch.character_name" :label="ch.character_name" />
            </div>
          </n-checkbox-group>
          <n-empty
            v-if="!characters.length && !charsLoading"
            description="暂无角色"
            style="padding: 24px 0"
          />
        </n-scrollbar>
      </aside>

      <!-- 中间：章节时间轴 -->
      <main class="trail-center">
        <n-scrollbar style="height:100%">
          <n-spin :show="trailsLoading" style="min-height:200px">
            <n-empty
              v-if="!selectedChars.length"
              description="请选择至少一个角色查看动线"
              style="padding: 60px 0"
            >
              <template #extra>
                <n-text depth="3">请先在角色分配中配置角色后生成动线</n-text>
                <n-button size="small" secondary style="margin-top:8px" @click="router.push('/writing/' + novelId + '/volume/1/cast')">
                  前往角色分配
                </n-button>
              </template>
            </n-empty>
            <template v-else-if="!filteredTrails.length && !trailsLoading">
              <n-empty description="所选角色暂无动线数据" style="padding: 60px 0" />
              <div style="text-align:center;padding-bottom:24px">
                <n-button size="small" secondary @click="handleGenerate">
                  自动生成动线
                </n-button>
              </div>
            </template>
            <n-collapse v-else :default-expanded-names="volumesWithData">
              <n-collapse-item
                v-for="vol in volumesWithData"
                :key="vol"
                :name="vol"
              >
                <template #header>
                  <n-text strong>卷 {{ vol }}</n-text>
                  <n-tag size="tiny" :bordered="false" style="margin-left:8px">
                    {{ volumeChapters(vol).length }} 章
                  </n-tag>
                </template>
                <div class="timeline">
                  <div
                    v-for="ch in volumeChapters(vol)"
                    :key="ch.chapter"
                    class="timeline-node"
                    :class="{ active: activeChapter === ch.chapter }"
                    @click="activeChapter = ch.chapter"
                  >
                    <div class="timeline-dot">
                      <div class="dot-inner" />
                    </div>
                    <div class="timeline-content">
                      <div class="ch-header">
                        <n-tag size="tiny" :bordered="false" type="info">
                          第{{ ch.chapter }}章
                        </n-tag>
                        <n-text depth="2" style="font-size:12px;margin-left:6px" v-if="ch.title">
                          {{ ch.title }}
                        </n-text>
                      </div>
                      <div class="ch-trails">
                        <div
                          v-for="t in ch.trails"
                          :key="t.id"
                          class="trail-tag"
                        >
                          <n-icon :size="12" style="margin-right:2px"><MapPin /></n-icon>
                          <n-text style="font-size:11px">{{ t.character_name }}</n-text>
                          <n-tag
                            size="tiny"
                            :bordered="false"
                            :type="tagColor(t.location)"
                            style="margin-left:4px"
                          >
                            {{ t.location || '待定' }}
                          </n-tag>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </n-collapse-item>
            </n-collapse>
          </n-spin>
        </n-scrollbar>
        <div v-if="emotionCurveOption" class="emotion-curve-wrap">
          <div class="emotion-curve-header">
            <n-text strong style="font-size:13px">📈 情绪曲线</n-text>
            <n-text depth="3" style="font-size:11px">纵轴：情绪值 (-100~100) / 横轴：章节</n-text>
          </div>
          <v-chart :option="emotionCurveOption" autoresize style="width:100%;height:180px" />
        </div>
      </main>

      <!-- 右侧：地图预览 -->
      <aside v-if="showRight" class="trail-right">
        <div class="panel-header">
          <n-icon :size="16"><MapPin /></n-icon>
          <n-text strong>地图预览</n-text>
        </div>
        <n-scrollbar style="flex:1;min-height:0">
          <template v-if="activeChapter && activeChapterTrails.length">
            <n-card
              v-for="t in activeChapterTrails"
              :key="t.id"
              size="small"
              class="loc-card"
            >
              <template #header>
                <n-space align="center" :size="4">
                  <n-icon :size="14"><User /></n-icon>
                  <n-text strong style="font-size:13px">{{ t.character_name }}</n-text>
                </n-space>
              </template>
              <n-space vertical :size="6">
                <div class="loc-row">
                  <n-text depth="3" style="font-size:11px">位置</n-text>
                  <n-tag size="tiny" :bordered="false">{{ t.location || '待定' }}</n-tag>
                </div>
                <div class="loc-row" v-if="t.location_key">
                  <n-text depth="3" style="font-size:11px">键</n-text>
                  <n-text style="font-size:12px" code>{{ t.location_key }}</n-text>
                </div>
                <div class="loc-row" v-if="t.event_summary">
                  <n-text depth="3" style="font-size:11px">事件</n-text>
                  <n-text style="font-size:12px">{{ t.event_summary }}</n-text>
                </div>
                <div class="loc-row">
                  <n-text depth="3" style="font-size:11px">章节</n-text>
                  <n-text style="font-size:12px">卷{{ t.volume }} 第{{ t.chapter }}章</n-text>
                </div>
              </n-space>
            </n-card>
          </template>
          <n-empty
            v-else
            description="点击左侧章节节点查看位置"
            style="padding: 40px 0"
          />
        </n-scrollbar>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { MapPin, User, Filter } from 'lucide-vue-next'
import * as writingApi from '../../api/writing'
import type { CastRelation } from '../../api/writing'
import VChart from 'vue-echarts'
import 'echarts'
import { useToast } from '../../composables/useToast'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const novelId = computed(() => route.params.novelId as string)

// ── 状态 ──
const characters = ref<CastRelation[]>([])
const charsLoading = ref(false)
const trails = ref<any[]>([])
const trailsLoading = ref(false)
const generating = ref(false)
const selectedChars = ref<string[]>([])
const volumeFilter = ref<number | null>(null)
const showRight = ref(true)
const activeChapter = ref<number | null>(null)

// ── 卷选项 ──
const volumeOptions = computed(() => {
  const vols = new Set<number>()
  trails.value.forEach(t => vols.add(t.volume))
  return Array.from(vols).sort().map(v => ({ label: '卷' + v, value: v }))
})

// ── 过滤后的动线 ──
const filteredTrails = computed(() => {
  let result = trails.value
  if (volumeFilter.value !== null) {
    result = result.filter(t => t.volume === volumeFilter.value)
  }
  if (selectedChars.value.length) {
    result = result.filter(t => selectedChars.value.includes(t.character_name))
  } else {
    result = []
  }
  return result
})

// ── 按卷+章分组 ──
interface TrailGroup {
  chapter: number
  title?: string
  trails: any[]
}

const timeline = computed(() => {
  const map = new Map<string, TrailGroup>()
  for (const t of filteredTrails.value) {
    const key = 'v' + t.volume + 'c' + t.chapter
    if (!map.has(key)) {
      map.set(key, { chapter: t.chapter, title: t.chapter_title, trails: [] })
    }
    map.get(key)!.trails.push(t)
  }
  return map
})

const volumeGroups = computed(() => {
  const vols = new Map<number, TrailGroup[]>()
  for (const g of timeline.value.values()) {
    const vol = g.trails[0]?.volume || 1
    if (!vols.has(vol)) vols.set(vol, [])
    vols.get(vol)!.push(g)
  }
  for (const list of vols.values()) {
    list.sort((a, b) => a.chapter - b.chapter)
  }
  return vols
})

const volumesWithData = computed(() =>
  Array.from(volumeGroups.value.keys()).sort()
)

function volumeChapters(vol: number): TrailGroup[] {
  return volumeGroups.value.get(vol) || []
}

// ── 当前章节动线 ──
const activeChapterTrails = computed(() => {
  if (activeChapter.value === null) return []
  // Find which volume contains this chapter
  for (const [vol, groups] of volumeGroups.value) {
    const found = groups.find(g => g.chapter === activeChapter.value)
    if (found) {
      return timeline.value.get('v' + vol + 'c' + activeChapter.value)?.trails || []
    }
  }
  return []
})

// ── 标签颜色 ──
function tagColor(loc: string): 'default' | 'info' | 'success' | 'warning' {
  if (!loc || loc === '待定') return 'default'
  if (loc.includes('工厂') || loc.includes('管道')) return 'warning'
  if (loc.includes('宗门') || loc.includes('万象')) return 'info'
  if (loc.includes('城') || loc.includes('市')) return 'success'
  return 'default'
}

// ── 情绪映射 ──
const EMOTION_MAP: Record<string, number> = {
  '高兴': 80, '狂喜': 100, '愉快': 60, '欣慰': 50,
  '平静': 0, '淡然': 0, '冷静': -10,
  '紧张': -30, '焦虑': -50, '恐惧': -70, '绝望': -100,
  '悲伤': -40, '痛苦': -80, '低落': -30,
  '愤怒': -60, '暴怒': -90, '不满': -30,
  '惊讶': 20, '好奇': 30,
}

function emotionValue(es: string): number {
  if (!es) return 0
  const n = parseFloat(es)
  if (!isNaN(n)) return Math.max(-100, Math.min(100, n))
  return EMOTION_MAP[es.trim()] ?? 0
}

// ── 情绪曲线 ──
const emotionCurveOption = computed(() => {
  if (!filteredTrails.value.length) return null
  const chMap = new Map<number, { sum: number; count: number; label: string }>()
  for (const t of filteredTrails.value) {
    const key = t.chapter
    if (!chMap.has(key)) chMap.set(key, { sum: 0, count: 0, label: `Ch${key}` })
    const e = chMap.get(key)!
    e.sum += emotionValue(t.emotional_state || '')
    e.count++
  }
  const sorted = [...chMap.entries()].sort((a, b) => a[0] - b[0])
  const chapters = sorted.map(e => e[1].label)
  const values = sorted.map(e => Math.round(e[1].sum / e[1].count))
  return {
    grid: { top: 20, right: 20, bottom: 25, left: 40 },
    xAxis: { type: 'category', data: chapters, axisLabel: { fontSize: 10 } },
    yAxis: { type: 'value', min: -100, max: 100, axisLabel: { fontSize: 10 } },
    tooltip: { trigger: 'axis', formatter: (params: any) => `第${sorted[params[0].dataIndex][0]}章<br/>情绪均值: ${params[0].value}` },
    series: [{
      data: values,
      type: 'line', smooth: true, symbol: 'circle', symbolSize: 6,
      lineStyle: { color: '#F59E0B', width: 2 },
      itemStyle: { color: '#F59E0B' },
      areaStyle: { color: { type: 'linear', x:0,y:0,x2:0,y2:1, colorStops: [
        { offset: 0, color: 'rgba(245,158,11,0.25)' }, { offset:1, color: 'rgba(245,158,11,0.02)' }
      ]}},
      markLine: { silent: true, data: [{ yAxis: 0, lineStyle: { color: '#94A3B8', type: 'dashed' } }] }
    }]
  }
})

// ── 数据加载 ──
async function loadCharacters() {
  charsLoading.value = true
  try {
    const { data } = await writingApi.getCharacters(novelId.value)
    characters.value = data.characters || []
  } catch {
    toast.warning("加载角色列表失败")
  } finally { charsLoading.value = false }
}

async function loadTrails() {
  trailsLoading.value = true
  try {
    const params: any = {}
    if (volumeFilter.value !== null) params.volume = volumeFilter.value
    // API only supports single ?character=; fetch all, filter client-side
    const { data } = await writingApi.getTrails(novelId.value, params)
    trails.value = data.trails || []
  } catch {
    toast.warning("加载动线数据失败")
  } finally { trailsLoading.value = false }
}

async function handleGenerate() {
  generating.value = true
  try {
    await writingApi.generateTrails(novelId.value)
    await loadTrails()
  } catch {
    toast.error("生成动线失败")
  } finally {
    generating.value = false
  }
}

// 当选中角色或卷过滤变化时重新加载
watch([selectedChars, volumeFilter], () => {
  loadTrails()
}, { deep: true })

onMounted(async () => {
  await loadCharacters()
  await loadTrails()
})
</script>

<style scoped>
.trail-view {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--shuxia-bg-base, #f8f9fa);
}

/* 工具栏 */
.trail-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-bottom: 1px solid var(--shuxia-border, #e5e7eb);
  background: var(--shuxia-bg-surface, #fff);
  flex-shrink: 0;
}

/* 三面板布局 */
.trail-panels {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

/* 左侧面板 */
.trail-left {
  width: 300px;
  min-width: 240px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--shuxia-border, #e5e7eb);
  background: var(--shuxia-bg-surface, #fff);
}

.panel-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 12px;
  border-bottom: 1px solid var(--shuxia-border, #e5e7eb);
  flex-shrink: 0;
}

.char-item {
  padding: 6px 12px;
  cursor: pointer;
  transition: background 0.15s;
}
.char-item:hover {
  background: var(--shuxia-accent-soft, #eef2ff);
}
.char-item.active {
  background: var(--shuxia-accent-soft, #eef2ff);
}

/* 中间面板 */
.trail-center {
  flex: 1;
  min-width: 0;
  background: var(--shuxia-bg-base, #f8f9fa);
  overflow: hidden;
}

/* 时间轴 */
.timeline {
  padding: 8px 16px 16px;
  position: relative;
}

.timeline::before {
  content: '';
  position: absolute;
  left: 21px;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--shuxia-border, #e5e7eb);
}

.timeline-node {
  display: flex;
  gap: 12px;
  position: relative;
  padding: 10px 0;
  cursor: pointer;
}

.timeline-node.active .timeline-content {
  background: var(--shuxia-accent-soft, #eef2ff);
  border-radius: 6px;
  padding: 6px 8px;
  margin: -6px -8px;
}

.timeline-dot {
  width: 16px;
  height: 16px;
  min-width: 16px;
  border-radius: 50%;
  background: var(--shuxia-bg-surface, #fff);
  border: 2px solid var(--shuxia-accent-border, #6366f1);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 4px;
  position: relative;
  z-index: 1;
}

.timeline-node.active .timeline-dot {
  background: var(--shuxia-accent-border, #6366f1);
}

.dot-inner {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--shuxia-accent-border, #6366f1);
}

.timeline-node.active .dot-inner {
  background: #fff;
}

.timeline-content {
  flex: 1;
  min-width: 0;
}

.ch-header {
  display: flex;
  align-items: center;
  margin-bottom: 4px;
}

.ch-trails {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.trail-tag {
  display: inline-flex;
  align-items: center;
  padding: 2px 6px;
  background: var(--shuxia-bg-surface, #fff);
  border: 1px solid var(--shuxia-border, #e5e7eb);
  border-radius: 4px;
  font-size: 11px;
}

/* 右侧面板 */
.trail-right {
  width: 400px;
  min-width: 300px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  border-left: 1px solid var(--shuxia-border, #e5e7eb);
  background: var(--shuxia-bg-surface, #fff);
}

.loc-card {
  margin: 8px;
}

.loc-card:last-child {
  margin-bottom: 12px;
}

.loc-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
