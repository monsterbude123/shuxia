<template>
  <div class="page">
    <div class="page-header">
      <n-button text @click="router.push('/writing/novels')" size="small">
        <template #icon><n-icon :size="16"><ArrowLeftIcon /></n-icon></template>
        返回书目
      </n-button>
      <div>
        <h2>管线状态面板</h2>
        <n-text depth="3">LangGraph 运行状态</n-text>
      </div>
    </div>

    <n-card segmented size="medium" class="select-card">
      <template #header>
        <n-space align="center" :size="8">
          <n-icon :size="18" color="var(--shuxia-accent)"><BookIcon /></n-icon>
          <span class="card-title">选择作品</span>
        </n-space>
      </template>
      <n-space align="center">
        <n-select v-model:value="selectedNovelId" :options="novelOptions" placeholder="选择 Novel" style="width: 300px" filterable :loading="store.novelsLoading" />
        <n-button @click="loadState" :loading="loading" type="primary" :disabled="!selectedNovelId" round>
          <template #icon><n-icon :size="16"><SearchIcon /></n-icon></template>
          查询状态
        </n-button>
        <n-button v-if="stateData" ghost @click="loadState" :loading="loading" size="small" round>
          <template #icon><n-icon :size="14"><RefreshCwIcon /></n-icon></template>
        </n-button>
        <n-button v-if="stateData" @click="toggleAutoRefresh" :type="autoRefresh ? 'primary' : 'default'" size="small" round :secondary="!autoRefresh">
          <template #icon><n-icon :size="14"><RefreshCwIcon :class="{ 'spin-icon': autoRefresh }" /></n-icon></template>
          {{ autoRefresh ? '自动刷新中' : '自动刷新' }}
        </n-button>
      </n-space>
    </n-card>

    <div v-if="loading" class="loading-area">
      <n-skeleton text :repeat="3" />
    </div>

    <n-card v-if="!stateData && !loading" segmented size="medium" class="empty-card">
      <n-empty description="选择作品并点击「查询状态」开始" size="medium">
        <template #extra>
          <n-button type="primary" size="small" @click="router.push('/writing/novels')" round>
            <template #icon><n-icon :size="14"><BookOpenIcon /></n-icon></template>
            书目管理
          </n-button>
        </template>
      </n-empty>
    </n-card>

    <template v-if="stateData && !loading">
      <n-card segmented size="medium" class="overview-card">
        <template #header>
          <n-space align="center" :size="10">
            <n-icon :size="18" :color="stateData.has_state ? 'var(--shuxia-success)' : 'var(--shuxia-text-muted)'">
              <ActivityIcon />
            </n-icon>
            <span class="card-title">管线概览</span>
            <n-tag :type="stateData.has_state ? 'success' : 'default'" :bordered="false" round size="small">
              {{ stateData.has_state ? '运行中' : '空闲' }}
            </n-tag>
          </n-space>
        </template>
        <n-space vertical :size="16">
          <n-space justify="center" :size="40">
            <div class="status-circle" :class="stateData.has_state ? 'active' : 'idle'">
              <span class="sc-label">管线</span>
              <span class="sc-value">{{ stateData.has_state ? '活跃' : '空闲' }}</span>
            </div>
            <div class="status-circle" :class="stateData.next?.length ? 'pending' : 'idle'">
              <span class="sc-label">待执行</span>
              <span class="sc-value">{{ stateData.next?.length || 0 }}</span>
            </div>
            <div class="status-circle" :class="chapterList.length ? 'done' : 'idle'">
              <span class="sc-label">已完成</span>
              <span class="sc-value">{{ chapterList.length }}</span>
            </div>
            <div class="status-circle" :class="stateData.error ? 'error' : 'idle'">
              <span class="sc-label">错误</span>
              <span class="sc-value">{{ stateData.error ? '!' : '0' }}</span>
            </div>
          </n-space>

          <div v-if="stateData.next?.length" class="info-block">
            <n-text depth="2" class="info-label">待执行节点</n-text>
            <n-space :size="6" style="margin-top:6px">
              <n-tag v-for="(node, i) in stateData.next" :key="i" type="info" size="small" :bordered="false" round>
                {{ node }}
              </n-tag>
            </n-space>
          </div>

          <div v-if="stateData.state_keys?.length" class="info-block">
            <n-text depth="2" class="info-label">状态键</n-text>
            <n-text depth="3" style="font-size:12px;margin-top:2px;display:block">
              {{ stateData.state_keys.join(', ') }}
            </n-text>
          </div>

          <n-alert v-if="stateData.error" type="error" :show-icon="true" style="margin-top:4px">
            {{ stateData.error }}
          </n-alert>
        </n-space>
      </n-card>

      <n-card v-if="chapterList.length > 0" segmented size="medium" class="chapters-card">
        <template #header>
          <n-space align="center" :size="8">
            <n-icon :size="18" color="var(--shuxia-accent)"><FileTextIcon /></n-icon>
            <span class="card-title">章稿列表</span>
            <n-tag size="small" :bordered="false" type="info" round>{{ chapterList.length }} 章</n-tag>
          </n-space>
        </template>
        <div class="chapter-list">
          <div v-for="(ch, i) in chapterList" :key="ch.id || ch.number" class="chapter-row" :style="{ animationDelay: (i * 0.03) + 's' }">
            <div class="ch-num">{{ ch.number || '?' }}</div>
            <div class="ch-info">
              <span class="ch-title">{{ ch.title || '未命名' }}</span>
              <span class="ch-meta">
                <n-tag :type="ch.status === 'completed' ? 'success' : ch.status === 'in_progress' ? 'warning' : 'default'" :bordered="false" size="tiny" round>
                  {{ ch.status || '未知' }}
                </n-tag>
              </span>
                <span v-if="ch.created_at" style="margin-left:8px;font-size:11px;color:var(--shuxia-text-muted)">
                  {{ ch.created_at }}
                </span>
            </div>
            <n-button v-if="ch.novelId || selectedNovelId" text size="tiny" type="primary"
              @click="router.push('/writing/chapter/' + (ch.novelId || selectedNovelId) + '?ch=' + ch.number)">
              <template #icon><n-icon :size="14"><EditIcon /></n-icon></template>
            </n-button>
          </div>
        </div>
      </n-card>

      <n-card v-if="stateData.has_state && !chapterList.length" segmented size="medium" class="empty-card">
        <n-empty description="暂未生成章节" size="small">
          <template #icon>
            <n-icon :size="36" color="var(--shuxia-text-muted)"><FileIcon /></n-icon>
          </template>
        </n-empty>
      </n-card>
    </template>

    <n-alert v-if="errorMsg" type="error" :title="errorMsg" closable @close="errorMsg = ''" style="margin-top:16px" />
  </div>

</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from "vue"
import { useRouter, useRoute } from "vue-router"
import { ArrowLeft, Search, BookOpen, Activity, FileText, Edit, File, RefreshCw, Book } from "lucide-vue-next"
import * as writingApi from "../../api/writing"
import { useWritingStore } from "../../stores/writing"
import { getPipelineState } from "../../api/writing"

const ArrowLeftIcon = ArrowLeft
const SearchIcon = Search
const BookOpenIcon = BookOpen
const ActivityIcon = Activity
const FileTextIcon = FileText
const EditIcon = Edit
const FileIcon = File
const RefreshCwIcon = RefreshCw
const BookIcon = Book

const router = useRouter()
const route = useRoute()
const store = useWritingStore()

const selectedNovelId = ref<string | null>(null)
const stateData = ref<any>(null)
const chapterList = ref<any[]>([])
const loading = ref(false)
const errorMsg = ref("")

const novelOptions = computed(() =>
  store.novels.map(n => ({ label: n.title, value: n.id }))
)

async function loadState() {
  if (!selectedNovelId.value) return
  loading.value = true; errorMsg.value = ""
  try {
    const [stateRes, chs] = await Promise.all([
      getPipelineState(selectedNovelId.value).catch(() => ({ data: { has_state: false } })),
      fetchChapters(selectedNovelId.value),
    ])
    stateData.value = (stateRes as any).data
    chapterList.value = chs
  } catch (e: any) { errorMsg.value = String(e) }
  finally { loading.value = false }
}

async function fetchChapters(novelId: string): Promise<any[]> {
  try {
    const { data } = await writingApi.getNovelContext(novelId)
    return data.chapters || []
  } catch { return [] }
}

const autoRefresh = ref(false)
let refreshTimer: ReturnType<typeof setInterval> | null = null

function toggleAutoRefresh() {
  autoRefresh.value = !autoRefresh.value
  if (autoRefresh.value) {
    refreshTimer = setInterval(() => {
      if (selectedNovelId.value) loadState()
    }, 10000)
  } else {
    if (refreshTimer) { clearInterval(refreshTimer); refreshTimer = null }
  }
}

onMounted(() => {
  store.fetchNovels()
  const novelFromUrl = route.query.novel as string
  if (novelFromUrl) {
    selectedNovelId.value = novelFromUrl
    nextTick(() => loadState())
  }
})
onUnmounted(() => {
  if (refreshTimer) { clearInterval(refreshTimer); refreshTimer = null }
})
</script>

<style scoped>
.page { padding: var(--shuxia-space-xl); max-width: 900px; margin: 0 auto; }
.page-header { display: flex; align-items: flex-start; gap: 12px; margin-bottom: 20px; }
.page-header h2 { margin: 0 0 4px; font-family: var(--shuxia-font-heading); font-size: 24px; }
.card-title { font-weight: 600; font-size: 14px; color: var(--shuxia-text-primary); }

.select-card { border: 1px solid var(--shuxia-border); margin-bottom: 20px; }
.overview-card { border: 1px solid var(--shuxia-accent-border); margin-bottom: 20px; }
.chapters-card { border: 1px solid var(--shuxia-border); }
.empty-card { border: 1px solid var(--shuxia-border); }
.loading-area { padding: 16px 0; }

/* Status Circles */
.status-circle {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  width: 90px; height: 90px; border-radius: 50%;
  border: 3px solid var(--shuxia-border); background: var(--shuxia-bg-elevated);
  transition: all var(--shuxia-transition-base);
}
.status-circle.active { border-color: var(--shuxia-success); background: var(--shuxia-success-soft); }
.status-circle.pending { border-color: var(--shuxia-warning); background: var(--shuxia-warning-soft); }
.status-circle.done { border-color: var(--shuxia-accent); background: var(--shuxia-accent-soft); }
.status-circle.error { border-color: var(--shuxia-error); background: var(--shuxia-error-soft); }
.sc-label { font-size: 11px; color: var(--shuxia-text-muted); margin-bottom: 2px; }
.sc-value { font-size: 22px; font-weight: 700; color: var(--shuxia-text-primary); font-family: var(--shuxia-font-mono); }

.info-block { padding: 8px 0; }
.info-label { font-weight: 500; font-size: 13px; }

/* Chapter List */
.chapter-list { display: flex; flex-direction: column; gap: 6px; }
.chapter-row {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 14px; border-radius: var(--shuxia-radius-md);
  background: var(--shuxia-bg-elevated); border: 1px solid transparent;
  transition: all var(--shuxia-transition-fast);
  animation: fade-up 0.3s ease both;
}
.chapter-row:hover { border-color: var(--shuxia-border); box-shadow: var(--shuxia-shadow-sm); }
.ch-num {
  width: 36px; height: 36px; display: flex; align-items: center; justify-content: center;
  border-radius: 50%; background: var(--shuxia-accent-soft);
  font-weight: 700; font-size: 14px; color: var(--shuxia-accent);
  font-family: var(--shuxia-font-mono); flex-shrink: 0;
}
.ch-info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.ch-title { font-weight: 500; font-size: 13px; color: var(--shuxia-text-primary); }
.ch-meta { display: flex; align-items: center; }

@keyframes fade-up {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
.spin-icon { animation: spin 2s linear infinite; }
</style>