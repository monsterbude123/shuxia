<!-- deprecated: v0.4 统一工作台完成后移除 -->
<template>
  <div class="cast-root">
    <div class="stats-bar">
      <div class="stats-bar-left">
        <n-button text size="small" @click="router.push('/writing/chapter/' + novelId)">
          <template #icon><n-icon :size="16"><ArrowLeft /></n-icon></template>
          返回写作台
        </n-button>
        <n-divider vertical />
        <span class="bar-title">{{ novelTitle || novelId.slice(0, 8) }}</span>
      </div>
      <div class="stats-bar-center">
        <div class="stat-item"><span class="stat-value">{{ characters.length }}</span><span class="stat-label">角色</span></div>
        <div class="stat-item"><span class="stat-value">{{ totalRelations }}</span><span class="stat-label">关系</span></div>
      </div>
      <div class="stats-bar-right">
        <n-space :size="6">
          <n-input v-model:value="searchQuery" placeholder="搜索角色..." size="small" clearable style="width:140px" />
          <n-space :size="4">
          <n-button size="small" :type="editMode ? 'primary' : 'default'" @click="editMode = !editMode">✎ 编辑</n-button>
          <n-button v-if="editMode" size="small" type="success" @click="addNewCharacter"><template #icon><n-icon :size="12"><Plus /></n-icon></template>新增</n-button>
        </n-space>
        <n-button-group size="small">
            <n-button :type="viewMode === 'graph' ? 'primary' : 'default'" @click="viewMode = 'graph'" size="small">关系图</n-button>
            <n-button :type="viewMode === 'cards' ? 'primary' : 'default'" @click="viewMode = 'cards'" size="small">卡片</n-button>
            <n-button :type="viewMode === 'conflict' ? 'primary' : 'default'" @click="viewMode = 'conflict'" size="small">冲突网络</n-button>
            <n-button :type="viewMode === 'arc' ? 'primary' : 'default'" @click="viewMode = 'arc'" size="small">弧光</n-button>
          </n-button-group>
        </n-space>
      </div>
    </div>

    <div class="cast-legend">
      <span v-for="(color, type) in REL_COLORS" :key="type" class="legend-item">
        <span class="legend-dot" :style="{ background: color }" />
        <span class="legend-label">{{ type }}</span>
      </span>
    </div>

    <div class="cast-body">
      <div v-if="loading" class="cast-loading">
        <n-spin size="medium" />
        <n-text depth="3">加载角色数据...</n-text>
      </div>

      <!-- 空态 -->
      <div v-else-if="characters.length === 0" class="cast-empty">
        <n-empty description="暂无角色数据">
          <template #extra>
            <n-text depth="3">请先运行剧情设计以生成角色关系</n-text>
            <n-button style="margin-top:12px" type="primary" @click="router.push('/writing/design/' + novelId)">前往剧情设计</n-button>
          </template>
        </n-empty>
      </div>

      <!-- 关系图视图 -->
      <div v-else-if="viewMode === 'graph'" class="cast-graph-wrap">
        <v-chart v-if="graphOption" :option="graphOption" autoresize style="width:100%;height:100%" @click="handleGraphClick" />
        <div v-else class="cast-empty-inner"><n-empty description="关系数据不足以生成关系图" size="small" /></div>
      </div>

      <!-- 冲突网络视图 -->
      <div v-else-if="viewMode === 'conflict'" class="cast-graph-wrap">
        <v-chart v-if="conflictOption" :option="conflictOption" autoresize style="width:100%;height:100%" @click="handleGraphClick" />
        <div v-else class="cast-empty-inner"><n-empty description="关系数据不足以生成冲突网络" size="small" /></div>
      </div>

      <!-- 弧光编辑视图 -->
      <div v-else-if="viewMode === 'arc'" class="cast-arc-wrap">
        <div class="arc-controls">
          <n-space :size="12">
            <span class="arc-label">卷:</span>
            <n-select v-model:value="arcVolume" :options="volumeOptions" placeholder="选择卷" size="small" style="width:120px" />
            <span class="arc-label">角色:</span>
            <n-select v-model:value="arcCharacter" :options="characterOptions" placeholder="选择角色" size="small" style="width:180px" filterable />
            <n-button size="small" type="primary" @click="loadArcs" :loading="arcsLoading">加载弧光</n-button>
            <n-button size="small" @click="newArc">+ 新建弧光</n-button>
          </n-space>
        </div>
        <div v-if="arcCurveOption" class="arc-chart-wrap">
          <v-chart :option="arcCurveOption" autoresize style="width:100%;height:220px" />
        </div>
        <div v-if="arcsLoading" class="arc-loading"><n-spin size="medium" /><n-text depth="3">加载弧光数据...</n-text></div>
        <div v-else-if="currentArcs.length === 0" class="arc-empty">
          <n-empty description="该卷暂无弧光记录"><template #extra><n-button size="small" @click="newArc">创建弧光</n-button></template></n-empty>
        </div>
        <div v-else class="arc-list">
          <n-card v-for="arc in currentArcs" :key="arc.id" size="medium" class="arc-card">
            <template #header>
              <div class="arc-card-head">
                <n-tag :type="arcTypeColor(arc.arc_type)" size="small" :bordered="false" round>{{ arc.arc_type || '未分类' }}</n-tag>
                <n-text strong>{{ arc.character_name }}</n-text>
                <n-text depth="3" style="font-size:11px">第{{ arc.volume }}卷</n-text>
                <n-space :size="4" style="margin-left:auto">
                  <n-button text size="tiny" @click="editArc(arc)">✎</n-button>
                  <n-button text size="tiny" type="error" @click="removeArc(arc)">删除</n-button>
                  <n-button text size="tiny" type="info" @click="suggestArcEvents(arc)" :loading="arcSuggestLoading">AI建议</n-button>
                </n-space>
              </div>
            </template>
            <div class="arc-body-row">
              <div class="arc-state">
                <div class="arc-state-item"><span class="arc-state-label">起点</span><span class="arc-state-text">{{ arc.start_state }}</span></div>
                <span class="arc-arrow">→</span>
                <div class="arc-state-item"><span class="arc-state-label">终点</span><span class="arc-state-text">{{ arc.end_state }}</span></div>
              </div>
              <div v-if="parsedKeyEvents(arc).length" class="arc-events">
                <n-text depth="3" style="font-size:11px;margin-bottom:4px">关键事件</n-text>
                <div v-for="(ev, idx) in parsedKeyEvents(arc)" :key="idx" class="arc-event-item">
                  <n-tag size="tiny" :bordered="false" type="info" round>ch{{ ev.chapter }}</n-tag>
                  <span>{{ ev.event }}</span>
                </div>
              </div>
              <div v-if="arcSuggestedEvents[arc.id]" class="arc-events" style="margin-top:8px">
                <n-text depth="3" style="font-size:11px;margin-bottom:4px;color:var(--shuxia-accent)">AI 建议事件</n-text>
                <div v-for="(ev, idx) in arcSuggestedEvents[arc.id]" :key="'s'+idx" class="arc-event-item">
                  <n-tag size="tiny" :bordered="false" type="success" round>ch{{ ev.chapter }}</n-tag>
                  <span>{{ ev.event }}</span>
                  <n-tag size="tiny" :bordered="false" :type="ev.emotional_shift > 0 ? 'success' : 'error'" round>{{ ev.emotional_shift > 0 ? '+' : '' }}{{ ev.emotional_shift }}</n-tag>
                </div>
              </div>
            </div>
          </n-card>
        </div>
        <n-drawer v-model:show="showArcDrawer" width="420" placement="right">
          <n-drawer-content :title="editingArc ? '编辑弧光' : '新建弧光'" closable>
            <n-form v-if="arcForm" label-placement="top" :model="arcForm" size="small">
              <n-form-item label="弧光类型"><n-select v-model:value="arcForm.arc_type" :options="arcTypeOptions" /></n-form-item>
              <n-form-item label="起点状态"><n-input v-model:value="arcForm.start_state" type="textarea" :autosize="{minRows:2,maxRows:4}" placeholder="角色在卷初的状态..." /></n-form-item>
              <n-form-item label="终点状态"><n-input v-model:value="arcForm.end_state" type="textarea" :autosize="{minRows:2,maxRows:4}" placeholder="角色在卷末的状态..." /></n-form-item>
              <n-form-item label="关键事件">
                <div v-for="(ev, ei) in arcForm.key_events" :key="ei" style="display:flex;gap:6px;margin-bottom:6px">
                  <n-input-number v-model:value="ev.chapter" size="tiny" style="width:70px" :min="1" placeholder="章号" />
                  <n-input v-model:value="ev.event" size="tiny" style="flex:1" placeholder="事件描述" />
                  <n-button text size="tiny" type="error" @click="arcForm.key_events.splice(ei,1)">×</n-button>
                </div>
                <n-button size="tiny" dashed @click="arcForm.key_events.push({chapter:1,event:''})">+ 添加事件</n-button>
              </n-form-item>
              <n-form-item><n-space><n-button type="primary" size="small" @click="saveArc" :loading="arcSaving">保存</n-button><n-button size="small" @click="showArcDrawer=false">取消</n-button></n-space></n-form-item>
            </n-form>
          </n-drawer-content>
        </n-drawer>
      </div>
      <!-- 卡片视图 -->
      <div v-else class="cast-grid">
        <n-card v-for="ch in filteredCharacters" :key="ch.id" size="medium" class="cast-card" :bordered="true" @click="openCardDetail(ch)">
          <template #header>
            <div class="cast-card-head">
              <div class="cast-card-name-row">
                <span class="cast-card-avatar">{{ (ch.character_name||"?")[0] }}</span>
                <span class="cast-card-name">{{ ch.character_name }}</span>
                <n-tag v-if="(ch as any).role" size="tiny" :bordered="false" type="success" round>{{ (ch as any).role }}</n-tag>
              </div>
              <n-tag size="tiny" :bordered="false" type="info" round>{{ parsedRelations(ch).length }} 关联</n-tag>
              <n-button v-if="editMode" text size="tiny" type="error" @click.stop="deleteCharacter(ch)"><template #icon><n-icon :size="12"><Trash2 /></n-icon></template></n-button>
            </div>
          </template>
          <div v-if="(ch as any).traits" class="cast-card-traits">
            <n-tag v-for="t in (typeof (ch as any).traits==='string' ? (ch as any).traits.split(',').slice(0,6) : ((ch as any).traits||[]).slice(0,6))" :key="t" size="tiny" :bordered="false" type="warning" round>{{ t.trim() }}</n-tag>
          </div>
          <div v-if="parsedRelations(ch).length > 0" class="cast-rels">
            <div v-for="(rel, i) in parsedRelations(ch).slice(0, 5)" :key="i" class="cast-rel-item">
              <span class="cast-rel-arrow">→</span>
              <span class="rel-target">{{ rel.target }}</span>
              <n-tag size="tiny" :bordered="false" :type="relType(rel.type)" round>{{ rel.type }}</n-tag>
              <span v-if="rel.description" class="rel-desc">{{ rel.description }}</span>
            </div>
            <n-text v-if="parsedRelations(ch).length > 5" depth="3" style="font-size:11px">+{{ parsedRelations(ch).length - 5 }} 更多...</n-text>
          </div>
          <n-text v-else depth="3" style="font-size:12px">暂无关系数据</n-text>
        </n-card>
      </div>
    </div>

    <!-- 角色详情抽屉 -->
    <n-drawer v-model:show="showDrawer" width="380" placement="right">
      <n-drawer-content :title="selectedChar?.name || '角色详情'" closable>
        <n-space v-if="selectedChar" vertical :size="16">
          <div class="drawer-hero">
            <span class="drawer-avatar">{{ (selectedChar.name||"?")[0] }}</span>
            <div>
              <n-text strong style="font-size:18px">{{ selectedChar.name }}</n-text>
              <n-text depth="3" style="font-size:12px;display:block">{{ selectedChar.relCount }} 个关联</n-text>
            </div>
          </div>
          <n-divider style="margin:4px 0" />
          <div v-if="selectedChar.relations?.length" class="drawer-rels">
            <n-text depth="2" style="font-size:13px;font-weight:500">关系列表</n-text>
            <div v-for="(rel, i) in selectedChar.relations" :key="i" class="drawer-rel-item">
              <span class="drawer-rel-target">→ {{ rel.target }}</span>
              <n-tag size="tiny" :bordered="false" :type="relType(rel.type)" round>{{ rel.type }}</n-tag>
              <n-text v-if="rel.description" depth="3" style="font-size:11px;flex:1;min-width:0">{{ rel.description }}</n-text>
            </div>
          </div>
          <n-empty v-else description="暂无关系记录" size="small" />
        </n-space>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Plus, Trash2 } from 'lucide-vue-next'
import { useWritingStore } from '../../stores/writing'
import { ArrowLeft } from 'lucide-vue-next'
import VChart from 'vue-echarts'
import 'echarts'
import * as writingApi from '../../api/writing'
import { useToast } from '../../composables/useToast'
import { nanoid } from 'nanoid'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const novelId = computed(() => route.params.novelId as string)

const loading = ref(true)
const searchQuery = ref('')
const viewMode = ref<'graph' | 'cards' | 'conflict' | 'arc'>('graph')
const showDrawer = ref(false)
const selectedChar = ref<any>(null)
const novelTitle = ref('')
const characters = ref<any[]>([])

const REL_COLORS: Record<string, string> = {
  '盟友': '#22C55E', '敌人': '#EF4444', '师徒': '#F59E0B',
  '亲友': '#3B82F6', '恋人': '#EC4899', '同门': '#8B5CF6',
  '上下级': '#64748B', '合作': '#06B6D4', '中立': '#94A3B8',
  '对抗': '#F97316', '追随': '#10B981',
}

const filteredCharacters = computed(() => {
  if (!searchQuery.value.trim()) return characters.value
  const q = searchQuery.value.toLowerCase()
  return characters.value.filter((c: any) => c.character_name?.toLowerCase().includes(q))
})

const totalRelations = computed(() => {
  let sum = 0
  for (const ch of characters.value) sum += parsedRelations(ch).length
  return sum
})

function parsedRelations(ch: any): any[] {
  try { return typeof ch.relations === 'string' ? JSON.parse(ch.relations) : (ch.relations || []) }
  catch { return [] }
}

function relType(type: string): 'success' | 'error' | 'warning' | 'info' | 'default' {
  const danger = ['敌人', '对抗']; const warn = ['师徒', '上下级']
  const succ = ['盟友', '亲友', '恋人', '追随']
  if (danger.includes(type)) return 'error'
  if (warn.includes(type)) return 'warning'
  if (succ.includes(type)) return 'success'
  return 'info'
}

const graphOption = computed(() => {
  const nodes: any[] = []
  const links: any[] = []
  const nameSet = new Set<string>()

  for (const ch of characters.value) {
    if (!nameSet.has(ch.character_name)) {
      nameSet.add(ch.character_name)
      nodes.push({
        name: ch.character_name,
        id: ch.id,
        symbolSize: Math.max(24, Math.min(60, parsedRelations(ch).length * 10 + 24)),
        itemStyle: { color: '#6366F1' },
        label: { show: true, fontSize: 12 },
      })
    }
    for (const rel of parsedRelations(ch)) {
      if (!nameSet.has(rel.target)) {
        nameSet.add(rel.target)
        nodes.push({
          name: rel.target,
          id: rel.target,
          symbolSize: 20,
          itemStyle: { color: '#94A3B8' },
        })
      }
      links.push({
        source: ch.character_name,
        target: rel.target,
        label: { show: true, formatter: rel.type, fontSize: 10 },
        lineStyle: { color: REL_COLORS[rel.type] || '#94A3B8', width: 1.5 },
      })
    }
  }

  if (nodes.length === 0) return null

  return {
    tooltip: {
      formatter: (params: any) => {
        if (params.dataType === 'node') return `<b>${params.name}</b>`
        return `${params.data.source} → ${params.data.target}`
      },
    },
    animation: true,
    animationDuration: 800,
    series: [{
      type: 'graph',
      layout: 'force',
      roam: true,
      draggable: true,
      force: { repulsion: 300, edgeLength: [150, 350], gravity: 0.1 },
      data: nodes,
      links: links,
      emphasis: { focus: 'adjacency', lineStyle: { width: 3 } },
      scaleLimit: { min: 0.3, max: 5 },
    }],
  }
})

function openCardDetail(ch: any) {
  selectedCharRef.value = ch;
  selectedChar.value = {
    name: ch.character_name,
    relCount: parsedRelations(ch).length,
    relations: parsedRelations(ch),
  }
  showDrawer.value = true
}

function handleGraphClick(params: any) {
  if (params.dataType === 'node') {
    const ch = characters.value.find(c => c.character_name === params.name)
    if (ch) {
      selectedChar.value = {
        name: ch.character_name,
        relCount: parsedRelations(ch).length,
        relations: parsedRelations(ch),
      }
      showDrawer.value = true
    }
  }
}


const arcVolume = ref(1)
const arcCharacter = ref('')
const arcsLoading = ref(false)
const arcSaving = ref(false)
const arcSuggestLoading = ref(false)
const arcSuggestedEvents = ref<Record<string, any[]>>({})
const currentArcs = ref<any[]>([])
const showArcDrawer = ref(false)
const editingArc = ref<any>(null)
const arcForm = ref<any>(null)

const volumeOptions = computed(() => {
  const vols: {label:string,value:number}[] = []
  for (let i = 1; i <= 5; i++) vols.push({label: '第'+i+'卷', value: i})
  return vols
})
const characterOptions = computed(() => characters.value.map((c:any) => ({label: c.character_name, value: c.character_name})))
const arcTypeOptions = [
  {label:'成长',value:'growth'},{label:'堕落',value:'fall'},{label:'救赎',value:'redemption'},{label:'悲剧',value:'tragedy'},
]

// 弧光曲线可视化
const arcCurveOption = computed(() => {
  const arcs = currentArcs.value
  if (!arcs.length || !arcCharacter.value) return null
  const arc = arcs[0]
  const events = parsedKeyEvents(arc)
  const suggested = arcSuggestedEvents.value[arc.id] || []
  // Merge: use suggested if available, else key_events
  const allEvents = suggested.length ? suggested : events
  if (!allEvents.length) return null
  const chapters = allEvents.map((e: any) => `Ch${e.chapter}`)
  const values = allEvents.map((e: any) => e.emotional_shift ?? (Math.round(Math.random() * 40 - 20)))
  return {
    grid: { top: 30, right: 20, bottom: 30, left: 40 },
    xAxis: { type: 'category', data: chapters, axisLabel: { fontSize: 10 } },
    yAxis: { type: 'value', min: -100, max: 100, axisLabel: { fontSize: 10 } },
    tooltip: { trigger: 'axis', formatter: (params: any) => {
      const p = params[0]; const ev = allEvents[p.dataIndex]
      return `<b>第${ev.chapter}章</b><br/>${ev.event}<br/>情绪: ${ev.emotional_shift ?? '--'}`
    }},
    series: [{
      data: values,
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 8,
      lineStyle: { color: '#6366F1', width: 2 },
      itemStyle: { color: '#6366F1' },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [
        { offset: 0, color: 'rgba(99,102,241,0.3)' }, { offset: 1, color: 'rgba(99,102,241,0.02)' }
      ]}},
      markPoint: { data: allEvents.filter((e: any) => e.chapter).map((e: any) => ({
        coord: [`Ch${e.chapter}`, e.emotional_shift ?? 0],
        value: e.event?.slice(0, 6) + (e.event?.length > 6 ? '...' : ''),
        symbol: 'pin', symbolSize: 24,
        itemStyle: { color: '#EF4444' },
        label: { fontSize: 9, color: '#fff' }
      })) },
      markLine: { silent: true, data: [{ yAxis: 0, lineStyle: { color: '#94A3B8', type: 'dashed' } }] }
    }]
  }
})
function arcTypeColor(t: string) {
  const m: Record<string,'success'|'warning'|'error'|'info'|'default'> = {growth:'success',fall:'error',redemption:'warning',tragedy:'default'}
  return m[t] || 'info'
}

function parsedKeyEvents(arc: any): any[] {
  try { return typeof arc.key_events === 'string' ? JSON.parse(arc.key_events) : (arc.key_events || []) }
  catch { return [] }
}

async function loadArcs() {
  if (!arcCharacter.value) return
  arcsLoading.value = true
  try {
    const { data } = await writingApi.getArcs(novelId.value)
    const all = (data as any).arcs || []
    currentArcs.value = all.filter((a:any) => a.character_name === arcCharacter.value && a.volume === arcVolume.value)
  } catch(e) { toast.error('加载弧光数据失败') }
  finally { arcsLoading.value = false }
}

function newArc() {
  editingArc.value = null
  arcForm.value = {
    character_name: arcCharacter.value || '',
    volume: arcVolume.value,
    arc_type: 'growth',
    start_state: '',
    end_state: '',
    key_events: [] as {chapter:number,event:string}[],
  }
  showArcDrawer.value = true
}

function editArc(arc: any) {
  editingArc.value = arc
  arcForm.value = {
    character_name: arc.character_name,
    volume: arc.volume,
    arc_type: arc.arc_type || 'growth',
    start_state: arc.start_state || '',
    end_state: arc.end_state || '',
    key_events: parsedKeyEvents(arc),
  }
  showArcDrawer.value = true
}

async function saveArc() {
  if (!arcForm.value) return
  arcSaving.value = true
  try {
    const body = {
      id: editingArc.value?.id || nanoid(8),
      character_name: arcForm.value.character_name || arcCharacter.value,
      volume: arcForm.value.volume,
      arc_type: arcForm.value.arc_type,
      start_state: arcForm.value.start_state,
      end_state: arcForm.value.end_state,
      key_events: JSON.stringify(arcForm.value.key_events),
    }
    if (editingArc.value) {
      await writingApi.updateArc(novelId.value, editingArc.value.id, body)
    } else {
      await writingApi.createArc(novelId.value, body)
    }
    toast.success(editingArc.value ? '弧光更新成功' : '弧光创建成功')
    showArcDrawer.value = false
    await loadArcs()
  } catch(e) { toast.error('保存弧光失败') }
  finally { arcSaving.value = false }
}

async function removeArc(arc: any) {
  if (!confirm('确定删除该弧光记录？')) return
  try {
    await writingApi.deleteArc(novelId.value, arc.id)
    toast.success('弧光已删除')
    await loadArcs()
  } catch(e) { toast.error('删除弧光失败') }
}

async function suggestArcEvents(arc: any) {
  arcSuggestLoading.value = true
  try {
    const { data } = await writingApi.suggestArc(novelId.value, arc.id)
    arcSuggestedEvents.value = { ...arcSuggestedEvents.value, [arc.id]: (data as any).events || [] }
    toast.success('AI 建议已生成')
  } catch(e) { toast.error('AI 建议生成失败') }
  finally { arcSuggestLoading.value = false }
}

const editMode = ref(false)
const selectedCharRef = ref<any>(null)
const store = useWritingStore()

async function deleteCharacter(ch: any) {
  if (!ch.id) return
  if (confirm("确定删除角色 " + (ch.character_name || "?") + "？")) {
    await store.saveCastRelationDelete(novelId.value, ch.id)
    toast.success('角色已删除')
    const idx = characters.value.findIndex((c: any) => c.id === ch.id)
    if (idx >= 0) characters.value.splice(idx, 1)
  }
}
async function addNewCharacter() {
  try {
    const res = await store.saveCastRelationCreate(novelId.value as string, {
      character_name: "新角色",
      relations: [],
    })
    characters.value.push({ id: (res as any).id, character_name: "新角色", relations: "[]", traits: [] })
    toast.success('新角色已添加')
  } catch (e) { toast.error('添加角色失败') }
}

const conflictOption = computed(() => {
  const nodes: any[] = []
  const links: any[] = []
  const nameSet = new Set<string>()
  const CC: Record<string, string> = {
    '对抗': '#EF4444', '竞争': '#F97316', '压制': '#DC2626',
    '合作': '#10B981', '中立': '#94A3B8', '利用': '#8B5CF6',
  }
  for (const ch of characters.value) {
    if (!nameSet.has(ch.character_name)) {
      nameSet.add(ch.character_name)
      nodes.push({name:ch.character_name,id:ch.id,symbolSize:Math.max(24,Math.min(60,parsedRelations(ch).length*10+24)),itemStyle:{color:'#6366F1'},label:{show:true,fontSize:12}})
    }
    for (const rel of parsedRelations(ch)) {
      if (!nameSet.has(rel.target)) { nameSet.add(rel.target); nodes.push({name:rel.target,id:rel.target,symbolSize:20,itemStyle:{color:'#94A3B8'}}) }
      links.push({source:ch.character_name,target:rel.target,label:{show:true,formatter:rel.type,fontSize:10},lineStyle:{color:CC[rel.type]||'#94A3B8',width:2,curveness:0.1}})
    }
  }
  if (!nodes.length) return null
  return {series:[{type:'graph',layout:'force',roam:true,draggable:true,force:{repulsion:350,edgeLength:[120,300],gravity:0.12},data:nodes,links:links,emphasis:{focus:'adjacency',lineStyle:{width:4}},scaleLimit:{min:0.3,max:5}}]}
})

onMounted(async () => {
  try {
    const { data } = await writingApi.getNovelContext(novelId.value); novelTitle.value = data.title || ''
  } catch { /* ignore */ }

  try {
    const res = await writingApi.getCharacters(novelId.value)
    // ponytail: merge cast_relations (name+relations) with imported chars (traits)
    const imported = (res.data as any).characters || []
    const relations = (res.data as any).cast_relations || []
    const charMap = new Map(imported.map((c: any) => [c.name, c]))
    characters.value = relations.map((r: any) => ({
      ...r,
      traits: (charMap.get(r.character_name) as any)?.traits || [],
    }))
    for (const c of imported) {
      if (!relations.some((r: any) => r.character_name === c.name)) {
        characters.value.push({ character_name: c.name, relations: '[]', traits: c.traits || [] })
      }
    }
  } catch (e) { toast.error('加载角色数据失败') }
  finally { loading.value = false }
})
</script>

<style scoped>
.cast-root { height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
.cast-body { flex: 1; overflow: hidden; }

.cast-loading { display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 80px 0; }
.cast-empty { display: flex; justify-content: center; padding: 80px 0; }
.cast-empty-inner { display: flex; justify-content: center; align-items: center; height: 100%; }

/* 关系图 */
.cast-graph-wrap { height: 100%; background: var(--shuxia-bg-base); }

/* 卡片 */
.cast-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 14px; padding: var(--shuxia-space-lg); max-width: 1100px; margin: 0 auto;
  overflow-y: auto; height: 100%; align-content: start;
}

.cast-card { cursor: pointer; transition: box-shadow var(--shuxia-transition-base), transform 0.15s; }
.cast-card:hover { box-shadow: var(--shuxia-shadow-md); transform: translateY(-1px); }
.cast-card-head { display: flex; align-items: center; justify-content: space-between; }
.cast-card-name-row { display: flex; align-items: center; gap: 8px; min-width: 0; }
.cast-card-avatar {
  width: 28px; height: 28px; border-radius: 50%;
  background: var(--shuxia-accent-soft); color: var(--shuxia-accent);
  display: flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 700; flex-shrink: 0;
}
.cast-card-name { font-size: 14px; font-weight: 600; }
.cast-card-traits { display: flex; gap: 4px; flex-wrap: wrap; margin-bottom: 10px; }

.cast-rels { display: flex; flex-direction: column; gap: 8px; }
.cast-rel-item { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.cast-rel-arrow { color: var(--shuxia-text-muted); font-size: 12px; flex-shrink: 0; }
.rel-target { font-size: 13px; font-weight: 500; color: var(--shuxia-text-secondary); min-width: 48px; }
.rel-desc {
  font-size: 11px; color: var(--shuxia-text-muted); flex: 1; min-width: 0;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}

/* Drawer */
.drawer-hero { display: flex; align-items: center; gap: 12px; }
.drawer-avatar {
  width: 44px; height: 44px; border-radius: 50%;
  background: var(--shuxia-accent-soft); color: var(--shuxia-accent);
  display: flex; align-items: center; justify-content: center;
  font-size: 18px; font-weight: 700; flex-shrink: 0;
}
.drawer-rels { display: flex; flex-direction: column; gap: 8px; }
.drawer-rel-item { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.drawer-rel-target { font-size: 13px; font-weight: 500; color: var(--shuxia-text-secondary); }

.cast-legend {
  display: flex; gap: 14px; padding: 6px 16px;
  background: var(--shuxia-bg-surface); border-bottom: 1px solid var(--shuxia-divider);
  flex-wrap: wrap; flex-shrink: 0;
}
.legend-item { display: flex; align-items: center; gap: 4px; font-size: 11px; color: var(--shuxia-text-secondary); }
.legend-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
.legend-label { cursor: default; }

.bar-title { font-weight: 600; font-size: 14px; color: var(--shuxia-text-primary); }

/* Arc editor */
.cast-arc-wrap { padding: var(--shuxia-space-lg); overflow-y: auto; height: 100%; }
.arc-controls { margin-bottom: 16px; }
.arc-label { font-size: 12px; color: var(--shuxia-text-muted); line-height: 28px; }
.arc-loading { display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 60px 0; }
.arc-empty { display: flex; justify-content: center; padding: 60px 0; }
.arc-list { display: flex; flex-direction: column; gap: 12px; max-width: 700px; }
.arc-card-head { display: flex; align-items: center; gap: 8px; }
.arc-body-row { display: flex; flex-direction: column; gap: 12px; }
.arc-state { display: flex; align-items: center; gap: 16px; }
.arc-state-item { display: flex; flex-direction: column; }
.arc-state-label { font-size: 11px; color: var(--shuxia-text-muted); }
.arc-state-text { font-size: 13px; color: var(--shuxia-text-primary); font-weight: 500; }
.arc-arrow { font-size: 16px; color: var(--shuxia-accent); }
.arc-events { display: flex; flex-direction: column; gap: 4px; }
.arc-event-item { display: flex; align-items: center; gap: 8px; font-size: 12px; }
.arc-chart-wrap { margin-bottom: 14px; background: var(--shuxia-bg-surface); border-radius: 8px; padding: 8px; border: 1px solid var(--shuxia-divider); }
</style>
