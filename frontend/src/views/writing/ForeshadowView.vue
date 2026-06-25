<template>
  <div class="fs-root">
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
        <div @click="statusFilter = ''" class="stat-item" :class="{ 'stat-active': statusFilter === '' }"><span class="stat-value">{{ foreshadows.length }}</span><span class="stat-label">总计</span></div>
        <div @click="statusFilter = 'planted'" class="stat-item" :class="{ 'stat-active': statusFilter === 'planted' }"><span class="stat-value">{{ plantedCount }}</span><span class="stat-label">已埋设</span></div>
        <div @click="statusFilter = 'triggered'" class="stat-item" :class="{ 'stat-active': statusFilter === 'triggered' }"><span class="stat-value">{{ triggeredCount }}</span><span class="stat-label">已触发</span></div>
        <div @click="statusFilter = 'resolved'" class="stat-item" :class="{ 'stat-active': statusFilter === 'resolved' }"><span class="stat-value">{{ resolvedCount }}</span><span class="stat-label">已回收</span></div>
      </div>
      <div class="stats-bar-right">
        <n-space :size="4">
          <n-button size="small" :type="editMode ? 'primary' : 'default'" @click="editMode = !editMode">✎ 编辑</n-button>
          <n-button v-if="editMode" size="small" type="success" @click="addNewForeshadow"><template #icon><n-icon :size="12"><Plus /></n-icon></template>新增</n-button>
          <n-button size="small" @click="showStatsDetail = !showStatsDetail" :type="showStatsDetail ? 'info' : 'default'">📊 分布</n-button>
          <n-button size="small" @click="loadSeedingPlan" :loading="loadingPlan" type="warning">🌱 播种计划</n-button>
        </n-space>
        <n-input v-model:value="searchQuery" placeholder="搜索伏笔..." size="small" clearable style="width:150px" />
      </div>
    </div>

    <div class="fs-body">
      <div v-if="loading" class="fs-loading">
        <n-spin size="medium" />
        <n-text depth="3">加载伏笔数据...</n-text>
      </div>

      <div v-else-if="filteredForeshadows.length === 0" class="fs-empty">
        <n-empty description="暂无伏笔数据">
          <template #extra>
            <n-text depth="3">请先运行剧情设计以生成伏笔规划</n-text>
            <n-button style="margin-top:12px" type="primary" @click="router.push('/writing/design/' + novelId)">前往剧情设计</n-button>
          </template>
        </n-empty>
      </div>

      <!-- Coverage Dashboard -->
      <div v-if="foreshadows.length > 0" class="fs-coverage-bar">
        <div class="fs-coverage-ring">
          <v-chart :option="coverageOption" autoresize style="width:80px;height:80px" />
          <span class="fs-coverage-pct" :class="{ 'fs-coverage-low': coveragePct < 70 }">{{ coveragePct }}%</span>
        </div>
        <div class="fs-coverage-info">
          <span class="fs-coverage-label">伏笔覆盖度</span>
          <div class="fs-coverage-legend">
            <span class="fs-cov-dot cov-planted"></span>已埋设 {{ plantedCount }}
            <span class="fs-cov-dot cov-triggered"></span>已触发 {{ triggeredCount }}
            <span class="fs-cov-dot cov-resolved"></span>已回收 {{ resolvedCount }}
          </div>
          <n-text v-if="coveragePct < 70" type="error" depth="2" style="font-size:11px">⚠ 覆盖度不足，建议补充伏笔回收计划</n-text>
        </div>
      </div>

      <!-- Stats Detail: category + volume distribution -->
      <div v-if="showStatsDetail && stats" class="fs-stats-detail">
        <div class="fs-stats-section">
          <span class="fs-stats-section-title">分类分布</span>
          <div v-for="(cnt, cat) in stats.by_category" :key="cat" class="fs-stats-row">
            <span class="fs-stats-cat">{{ cat }}</span>
            <span class="fs-stats-bar-wrap">
              <span class="fs-stats-bar" :style="{ width: (cnt / stats.total * 100).toFixed(0) + '%' }"></span>
            </span>
            <span class="fs-stats-val">{{ cnt }}</span>
          </div>
        </div>
        <div class="fs-stats-section">
          <span class="fs-stats-section-title">分卷分布</span>
          <div v-for="(cnt, vol) in stats.by_volume" :key="vol" class="fs-stats-row">
            <span class="fs-stats-cat">卷 {{ vol }}</span>
            <span class="fs-stats-bar-wrap">
              <span class="fs-stats-bar" :style="{ width: (cnt / stats.total * 100).toFixed(0) + '%' }"></span>
            </span>
            <span class="fs-stats-val">{{ cnt }}</span>
          </div>
        </div>
        <div class="fs-stats-summary">
          <span>未回收率 {{ (stats.unresolved_ratio * 100).toFixed(1) }}%</span>
          <span>覆盖率 {{ stats.coverage_pct }}%</span>
        </div>
      </div>

      <div v-else class="fs-timeline">
        <div v-for="fs in filteredForeshadows" :key="fs.id" class="fs-item" @click="openForeshadowDetail(fs)" :class="'fs-' + fs.status">
          <div class="fs-dot" :class="'dot-' + fs.status" />
          <div class="fs-card">
            <div class="fs-card-head">
              <n-button v-if="editMode" text size="tiny" type="error" @click.stop="deleteForeshadow(fs)" style="position:absolute;right:4px;top:4px"><template #icon><n-icon :size="12"><Trash2 /></n-icon></template></n-button>
              <span class="fs-desc">{{ fs.description }}</span>
              <n-tag :type="fsStatusType(fs.status)" size="tiny" :bordered="false" round>
                {{ fsStatusLabel(fs.status) }}
              </n-tag>
            </div>
            <div class="fs-meta">
              <span class="fs-chapter">Ch.{{ fs.planted_chapter }} 埋设</span>
              <span v-if="fs.trigger_chapter" class="fs-chapter">→ Ch.{{ fs.trigger_chapter }} 触发</span>
              <span v-if="fs.resolved_chapter" class="fs-chapter">→ Ch.{{ fs.resolved_chapter }} 回收</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <n-drawer v-model:show="showDrawer" width="380" placement="right">
      <n-drawer-content :title="selectedFs?.description?.slice(0, 30) || '伏笔详情'">
        <n-descriptions v-if="selectedFs" label-placement="top" :column="1" size="small" bordered>
          <n-descriptions-item label="描述">
            <span v-if="!editMode">{{ selectedFs.description }}</span>
            <InlineEditor v-if="editMode" v-model="selectedFs.description" type="textarea" placeholder="伏笔描述" />
          </n-descriptions-item>
          <n-descriptions-item label="状态">
            <n-select v-if="editMode" v-model:value="selectedFs.status" :options="[{label:'已埋设',value:'planted'},{label:'已触发',value:'triggered'},{label:'已回收',value:'resolved'}]" size="small" @update:value="(v: string) => saveFsField(selectedFs!, 'status', v)" />
            <n-tag v-else :type="fsStatusType(selectedFs.status)" size="small" :bordered="false" round>{{ fsStatusLabel(selectedFs.status) }}</n-tag>
          </n-descriptions-item>
          <n-descriptions-item label="埋设章节">{{ selectedFs.planted_chapter ? 'Ch.' + selectedFs.planted_chapter : '-' }}</n-descriptions-item>
          <n-descriptions-item label="触发章节">{{ selectedFs.trigger_chapter ? 'Ch.' + selectedFs.trigger_chapter : '-' }}</n-descriptions-item>
          <n-descriptions-item label="回收章节">{{ selectedFs.resolved_chapter ? 'Ch.' + selectedFs.resolved_chapter : '-' }}</n-descriptions-item>
        </n-descriptions>
        <div v-if="selectedFs" style="margin-top:14px">
          <n-space :size="8">
            <n-button v-if="selectedFs.planted_chapter" size="small" @click="goToChapter(selectedFs.planted_chapter)" secondary>前往埋设章节</n-button>
            <n-button v-if="selectedFs.resolved_chapter" size="small" @click="goToChapter(selectedFs.resolved_chapter)" secondary>前往回收章节</n-button>
          </n-space>
        </div>
      </n-drawer-content>
    </n-drawer>

    <!-- Seeding Plan Drawer -->
    <n-drawer v-model:show="showSeedingPlanDrawer" width="520" placement="right">
      <n-drawer-content title="伏笔播种计划">
        <div v-if="seedingPlan.length === 0" style="padding:40px 0;text-align:center">
          <n-text depth="3">暂无播种计划数据，请确保该小说已有章节</n-text>
        </div>
        <div v-for="item in seedingPlan" :key="item.volume" class="sp-item">
          <div class="sp-item-head">
            <span class="sp-vol">卷 {{ item.volume }}</span>
            <n-tag v-if="item.needed > 0" type="warning" size="small">需 {{ item.needed }} 条</n-tag>
            <n-tag v-else type="success" size="small">✓ 已达标</n-tag>
          </div>
          <div class="sp-progress">
            <span class="sp-bar-track">
              <span class="sp-bar-fill" :style="{ width: item.target > 0 ? (item.existing / item.target * 100).toFixed(0) + '%' : '0%' }"></span>
            </span>
            <span class="sp-count">{{ item.existing }}/{{ item.target }}</span>
          </div>
          <div class="sp-cats">
            <span v-for="(tgt, cat) in item.category_targets" :key="cat" class="sp-cat">{{ cat }}: {{ tgt }}</span>
          </div>
        </div>
        <n-divider />
        <n-text depth="3" style="font-size:11px">类别比例: character 30% | event 30% | worldbuilding 25% | emotional 15% (±5% 容差)</n-text>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import VChart from 'vue-echarts'
import { NButton, NIcon, NText, NTag, NDivider, NEmpty, NSpin, NDrawer, NDrawerContent, NDescriptions, NDescriptionsItem, NSpace, NSelect } from 'naive-ui'
import { ArrowLeft, Plus, Trash2 } from 'lucide-vue-next'
import { useWritingStore } from '../../stores/writing'
import * as writingApi from '../../api/writing'
import type { Foreshadow, ForeshadowStats, SeedingPlanItem } from '../../api/writing'
import InlineEditor from "../../components/shared/InlineEditor.vue"

const route = useRoute()
const router = useRouter()
const novelId = computed(() => route.params.novelId as string)

const loading = ref(true)
const novelTitle = ref('')
const foreshadows = ref<Foreshadow[]>([])
const stats = ref<ForeshadowStats | null>(null)
const seedingPlan = ref<SeedingPlanItem[]>([])
const loadingPlan = ref(false)
const showStatsDetail = ref(false)
const showSeedingPlanDrawer = ref(false)

const plantedCount = computed(() => foreshadows.value.filter(f => f.status === 'planted').length)
const triggeredCount = computed(() => foreshadows.value.filter(f => f.status === 'triggered').length)
const resolvedCount = computed(() => foreshadows.value.filter(f => f.status === 'resolved').length)

const searchQuery = ref('')
const statusFilter = ref('')
const showDrawer = ref(false)
const selectedFs = ref<Foreshadow | null>(null)

const coveragePct = computed(() => {
  if (!foreshadows.value.length) return 0
  // 覆盖度 = (已回收 + 已触发*0.5) / 总计 * 100
  const score = (resolvedCount.value + triggeredCount.value * 0.5) / foreshadows.value.length * 100
  return Math.round(score)
})

const coverageOption = computed(() => ({
  series: [{
    type: 'pie',
    radius: ['60%', '85%'],
    avoidLabelOverlap: false,
    silent: true,
    itemStyle: { borderColor: 'transparent', borderWidth: 2 },
    label: { show: false },
    data: [
      { value: resolvedCount.value, name: '已回收', itemStyle: { color: '#10B981' } },
      { value: triggeredCount.value, name: '已触发', itemStyle: { color: '#F59E0B' } },
      { value: plantedCount.value, name: '已埋设', itemStyle: { color: '#6366F1' } },
    ].filter(d => d.value > 0),
  }],
}))

const filteredForeshadows = computed(() => {
  let list = foreshadows.value
  if (statusFilter.value) list = list.filter(f => f.status === statusFilter.value)
  if (searchQuery.value.trim()) {
    const q = searchQuery.value.toLowerCase()
    list = list.filter(f => f.description.toLowerCase().includes(q))
  }
  return list
})

function fsStatusType(s: string): 'info' | 'success' | 'warning' | 'default' {
  const m: Record<string, 'info' | 'success' | 'warning' | 'default'> = {
    planted: 'info', triggered: 'warning', resolved: 'success',
  }
  return m[s] || 'default'
}

function fsStatusLabel(s: string): string {
  const m: Record<string, string> = {
    planted: '已埋设', triggered: '已触发', resolved: '已回收',
  }
  return m[s] || s
}

function openForeshadowDetail(fs: Foreshadow) {
  selectedFs.value = fs
  showDrawer.value = true
}

function goToChapter(chapterNum: number) {
  router.push('/writing/chapter/' + novelId.value + '?ch=' + chapterNum)
}

const editMode = ref(false)
const editStore = useWritingStore()

async function addNewForeshadow() {
  try {
    const res = await editStore.saveForeshadowCreate(novelId.value as string, {
      description: "新伏笔",
      planted_chapter: 1,
      status: "planted",
    })
    foreshadows.value.push({
      id: (res as any).id,
      novel_id: novelId.value,
      description: "新伏笔",
      planted_chapter: 1,
      trigger_chapter: null,
      resolved_chapter: null,
      status: "planted",
      created_at: new Date().toISOString(),
    } as Foreshadow)
  } catch (e) { console.warn("[ForeshadowView] add failed", e) }
}

async function deleteForeshadow(fs: Foreshadow) {
  if (!fs.id) return
  if (confirm("确定删除伏笔 \"" + fs.description.slice(0, 30) + "\"？")) {
    await editStore.saveForeshadowDelete(novelId.value as string, fs.id)
    const idx = foreshadows.value.findIndex(f => f.id === fs.id)
    if (idx >= 0) foreshadows.value.splice(idx, 1)
  }
}

async function saveFsField(fs: Foreshadow, field: string, value: any) {
  if (!fs.id) return
  await editStore.saveForeshadowPatch(novelId.value, fs.id, { [field]: value })
}

async function loadStats() {
  try {
    const { data } = await writingApi.getForeshadowStats(novelId.value)
    stats.value = data
  } catch (e) { console.warn("[ForeshadowView] loadStats failed", e) }
}

async function loadSeedingPlan() {
  loadingPlan.value = true
  try {
    const { data } = await writingApi.generateSeedingPlan(novelId.value)
    seedingPlan.value = data.plan || []
    showSeedingPlanDrawer.value = true
  } catch (e) { console.warn("[ForeshadowView] loadSeedingPlan failed", e) }
  finally { loadingPlan.value = false }
}

onMounted(async () => {
  try {
    const { data } = await writingApi.getNovelContext(novelId.value); novelTitle.value = data.title || ''
  } catch (e) { console.warn("[ForeshadowView] loadTitle failed", e) }

  try {
    const res = await writingApi.getForeshadows(novelId.value)
    foreshadows.value = res.data.foreshadows || []
  } catch (e) { console.warn("[ForeshadowView] loadForeshadows failed", e) }
  finally { loading.value = false }

  loadStats()
})
</script>

<style scoped>
.fs-root { height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
.fs-body { flex: 1; overflow-y: auto; padding: var(--shuxia-space-lg); max-width: 800px; margin: 0 auto; width: 100%; }

.fs-loading { display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 80px 0; }
.fs-empty { display: flex; justify-content: center; padding: 80px 0; }

.fs-timeline { display: flex; flex-direction: column; position: relative; padding-left: 24px; }
.fs-timeline::before { content: ''; position: absolute; left: 5px; top: 0; bottom: 0; width: 2px; background: var(--shuxia-border); }

.fs-item { display: flex; cursor: pointer; align-items: flex-start; gap: 16px; margin-bottom: 16px; }
.fs-dot { width: 12px; height: 12px; border-radius: 50%; flex-shrink: 0; margin-top: 6px; margin-left: -29px; border: 2px solid var(--shuxia-bg-surface); z-index: 1; }
.dot-planted { background: var(--shuxia-info); }
.dot-triggered { background: var(--shuxia-warning); }
.dot-resolved { background: var(--shuxia-success); }

.fs-card { flex: 1; min-width: 0; padding: 12px 14px; background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md); }
.fs-card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; margin-bottom: 6px; }
.fs-desc { font-size: 14px; font-weight: 500; color: var(--shuxia-text-primary); line-height: 1.5; flex: 1; }
.fs-meta { display: flex; gap: 12px; flex-wrap: wrap; }
.fs-chapter { font-size: 11px; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-muted); }

.bar-title { font-weight: 600; font-size: 14px; color: var(--shuxia-text-primary); }
</style>

.fs-coverage-bar {
  display: flex; align-items: center; gap: 16px;
  padding: 12px 16px; margin-bottom: 16px;
  background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
}
.fs-coverage-ring { position: relative; display: flex; align-items: center; justify-content: center; }
.fs-coverage-pct {
  position: absolute; font-size: 20px; font-weight: 700; font-family: var(--shuxia-font-mono);
  color: var(--shuxia-success);
}
.fs-coverage-low { color: var(--shuxia-error); }
.fs-coverage-info { display: flex; flex-direction: column; gap: 4px; }
.fs-coverage-label { font-size: 14px; font-weight: 600; }
.fs-coverage-legend { display: flex; gap: 12px; font-size: 11px; color: var(--shuxia-text-secondary); }
.fs-cov-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 4px; }
.cov-planted { background: #6366F1; }
.cov-triggered { background: #F59E0B; }
.cov-resolved { background: #10B981; }

.fs-stats-detail {
  padding: 12px 16px; margin-bottom: 16px;
  background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
  display: flex; flex-direction: column; gap: 12px;
}
.fs-stats-section { display: flex; flex-direction: column; gap: 4px; }
.fs-stats-section-title { font-size: 12px; font-weight: 600; color: var(--shuxia-text-secondary); margin-bottom: 2px; }
.fs-stats-row { display: flex; align-items: center; gap: 8px; }
.fs-stats-cat { font-size: 11px; color: var(--shuxia-text-primary); width: 80px; text-align: right; flex-shrink: 0; }
.fs-stats-bar-wrap { flex: 1; height: 8px; background: var(--shuxia-bg-hover); border-radius: 4px; overflow: hidden; }
.fs-stats-bar { height: 100%; background: var(--shuxia-primary); border-radius: 4px; transition: width 0.3s; min-width: 2px; }
.fs-stats-val { font-size: 11px; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-secondary); width: 30px; }
.fs-stats-summary { display: flex; gap: 16px; font-size: 11px; color: var(--shuxia-text-muted); }

.sp-item { padding: 12px 14px; margin-bottom: 8px; background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md); }
.sp-item-head { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.sp-vol { font-weight: 600; font-size: 15px; }
.sp-progress { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.sp-bar-track { flex: 1; height: 8px; background: var(--shuxia-bg-hover); border-radius: 4px; overflow: hidden; }
.sp-bar-fill { height: 100%; background: var(--shuxia-warning); border-radius: 4px; transition: width 0.3s; }
.sp-count { font-size: 12px; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-secondary); }
.sp-cats { display: flex; gap: 10px; flex-wrap: wrap; }
.sp-cat { font-size: 10px; color: var(--shuxia-text-muted); background: var(--shuxia-bg-hover); padding: 1px 6px; border-radius: 3px; }
