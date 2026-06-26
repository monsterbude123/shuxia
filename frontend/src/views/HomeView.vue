<template>
  <div class="home-root">
    <!-- U04: 删除首页顶栏 KPI 4 卡（侧栏 3 KPI 已覆盖同一数据，重复展示）
         U07: 删除首页 P0-P4 创作流水线（侧栏 menuitem 已展示 P0-P4，重复）
         06-27 修复：保留首页快捷操作 + 书目管理（数据不重复展示） -->

    <n-alert v-if="loadError" type="error" :title="loadError" closable @close="loadError = ''" class="home-error" />

    <!-- 首次使用欢迎引导 -->
    <section v-if="!statsLoading && stats.total_novels === 0 && novels.length === 0 && !novelsLoading" class="welcome-banner">
      <n-card :bordered="false" class="welcome-card">
        <div class="welcome-content">
          <div class="welcome-icon"><n-icon :size="32"><Rocket /></n-icon></div>
          <div class="welcome-text">
            <h3 class="welcome-title">欢迎使用书侠 ShuXia</h3>
            <p>三步开始你的写作之旅：</p>
            <div class="welcome-steps">
              <div class="ws-step">
                <span class="ws-num">1</span>
                <div>
                  <strong>导入世界观</strong>
                  <p>从「导入世界观」按钮导入 PlotPilot 格式的亚文化包</p>
                </div>
              </div>
              <div class="ws-step">
                <span class="ws-num">2</span>
                <div>
                  <strong>创建 Novel</strong>
                  <p>选择亚文化世界观包，输入书名即可开始写作</p>
                </div>
              </div>
              <div class="ws-step">
                <span class="ws-num">3</span>
                <div>
                  <strong>开始写作</strong>
                  <p>进入写作工作台，AI 逐章辅助完成小说</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </n-card>
    </section>

    <section class="quick-actions">
      <n-button size="large" type="primary" round @click="scrollToCreate">
        <template #icon><n-icon :size="18"><Plus /></n-icon></template>
        开始新作
      </n-button>
      <n-button size="large" secondary round @click="router.push('/writing/novels')">
        <template #icon><n-icon :size="18"><BookOpen /></n-icon></template>
        全部书目
      </n-button>
      <n-button size="large" secondary round @click="router.push('/import')">
        <template #icon><n-icon :size="18"><Upload /></n-icon></template>
        导入世界观
      </n-button>
    </section>

    <!-- R2+R3: "已导入世界观" — 展开包 → 文档清单 → 点击跳 doc 预览页 -->
    <section v-if="packages.length > 0" class="pkgs-section">
      <div class="section-head">
        <h3 class="section-title">已导入世界观</h3>
        <n-button text size="small" @click="router.push('/subculture-library')">查看全部包 →</n-button>
      </div>
      <div class="pkg-grid">
        <n-card v-for="pkg in packages.slice(0, 4)" :key="pkg.id" size="small" class="pkg-card" :bordered="true">
          <!-- 点击展开/折叠文档清单 -->
          <div class="pkg-head" @click="togglePkgDocs(pkg.id)" style="cursor:pointer">
            <span class="pkg-name">
              <n-icon :size="14" style="margin-right:4px;transition:transform .15s" :style="{ transform: expandedPkg === pkg.id ? 'rotate(90deg)': 'rotate(0deg)' }">
                <ChevronRight />
              </n-icon>
              {{ pkg.name }}
            </span>
            <n-tag size="tiny" :bordered="false" type="info">{{ pkg.version }}</n-tag>
          </div>
          <n-text depth="3" class="pkg-desc">
            {{ pkg.description || '暂无描述' }}
          </n-text>

          <!-- 文档清单（展开时显示） -->
          <n-collapse-transition :show="expandedPkg === pkg.id && !pkgDocLoading[pkg.id]">
            <div v-if="expandedPkg === pkg.id" class="pkg-docs-list">
              <n-spin v-if="pkgDocLoading[pkg.id]" size="small" class="pkg-docs-loading" />
              <template v-else-if="pkgDocs[pkg.id]?.length">
                <div
                  v-for="doc in pkgDocs[pkg.id]"
                  :key="doc.file"
                  class="pkg-doc-item"
                  @click="router.push(`/packages/${pkg.id}/docs/${encodeURIComponent(doc.file)}`)"
                >
                  <n-icon :size="14" color="var(--shuxia-accent)" style="margin-right:6px;flex-shrink:0"><FileText /></n-icon>
                  <div class="pkg-doc-info">
                    <span class="pkg-doc-title">{{ doc.title || doc.file }}</span>
                    <span class="pkg-doc-file">{{ doc.file }}</span>
                  </div>
                </div>
              </template>
              <n-empty v-else description="暂无文档" size="small" />
            </div>
          </n-collapse-transition>
          <div class="pkg-card-footer">
            <n-button text size="tiny" type="primary" @click.stop="router.push(`/packages/${pkg.id}`)">
              查看详情 →
            </n-button>
          </div>
        </n-card>
      </div>
    </section>

        <n-card id="create-section" class="create-card" :bordered="false">
      <div class="create-head">
        <span class="create-icon">+</span>
        <div>
          <h3 class="create-title">新建书目</h3>
          <n-text depth="3" class="create-sub">选择亚文化世界观包，输入书名即可开始写作</n-text>
        </div>
      </div>

      <n-space vertical :size="18" class="create-form">
        <!-- Step 1: 选择亚文化包 -->
        <div class="create-step">
          <div class="create-step-label">1. 选择亚文化包</div>
          <div v-if="pkgStore.packages.length === 0" class="create-no-pkg">
            <n-empty description="还没有导入亚文化包" size="small">
              <template #extra><n-button size="small" type="primary" @click="router.push('/import')">去导入</n-button></template>
            </n-empty>
          </div>
          <div v-else class="pkg-select-grid">
            <div
              v-for="pkg in pkgStore.packages" :key="pkg.id"
              class="pkg-select-card"
              :class="{ 'pkg-selected': form.packageId === pkg.id }"
              @click="selectPackage(pkg)"
            >
              <div class="psc-top">
                <span class="psc-name">{{ pkg.name }}</span>
                <n-tag size="tiny" :bordered="false" type="info">{{ pkg.entries_count }} 份文档</n-tag>
              </div>
              <span class="psc-desc">{{ pkg.description || '无描述' }}</span>
              <span v-if="pkg.compatible_genres" class="psc-genre">{{ pkg.compatible_genres }}</span>
            </div>
          </div>
        </div>

        <!-- Step 2: 包摘要 -->
        <div v-if="form.packageId && selectedPkg" class="create-step">
          <div class="create-step-label">2. 世界观包摘要</div>
          <n-card size="small" :bordered="true" class="pkg-summary-card">
            <n-descriptions label-placement="left" :column="2" size="small">
              <n-descriptions-item label="名称">{{ selectedPkg.name }}</n-descriptions-item>
              <n-descriptions-item label="文档数">{{ selectedPkg.entries_count }}</n-descriptions-item>
              <n-descriptions-item v-if="selectedPkg.compatible_genres" label="适配题材" :span="2">{{ selectedPkg.compatible_genres }}</n-descriptions-item>
              <n-descriptions-item v-if="selectedPkg.description" label="包描述" :span="2">{{ selectedPkg.description }}</n-descriptions-item>
            </n-descriptions>
          </n-card>
        </div>

        <!-- Step 3: 书名 + 直接创建 -->
        <div v-if="form.packageId" class="create-step">
          <div class="create-step-label">3. 书名</div>
          <div class="title-input-row">
            <n-input
              v-model:value="form.title"
              :placeholder="'如《' + (selectedPkg?.name || '作品') + '》'"
              size="large"
              :disabled="creating"
              @keyup.enter="handleCreate"
              clearable
              class="title-input"
            />
            <n-button
              type="primary"
              size="large"
              round
              :loading="creating"
              :disabled="!form.title.trim()"
              @click="handleCreate"
            >
              <template #icon><n-icon :size="16"><SparklesIcon /></n-icon></template>
              开始写作
            </n-button>
          </div>
        </div>

        <n-alert v-if="createError" type="error" :show-icon="false" style="margin-top:8px">{{ createError }}</n-alert>
        <n-alert v-if="createOk" type="success" :show-icon="false" style="margin-top:8px">{{ createOk }}</n-alert>
      </n-space>
    </n-card>

    <!-- 📚 我的作品 -->
    <section class="novels-section">
      <div class="section-head">
        <div class="section-head-left">
          <h3 class="section-title">📚 我的作品</h3>
          <n-tag size="small" :bordered="false" type="info">{{ novels.length }}</n-tag>
        </div>
        <div class="section-head-right">
          <n-button size="small" secondary @click="loadNovels" :loading="novelsLoading">刷新</n-button>
        </div>
      </div>

      <div v-if="novelsLoading && novels.length === 0" class="novels-skeleton">
        <n-skeleton v-for="i in 3" :key="i" text :repeat="3" class="skeleton-card" />
      </div>

      <div v-else-if="!novelsLoading && novels.length === 0" class="empty-block">
        <span class="empty-icon">—</span>
        <h4 class="empty-title">还没有作品</h4>
        <p class="empty-desc">在上方创建你的第一部小说</p>
      </div>

      <n-data-table
        v-else
        :columns="novelTableColumns"
        :data="novels"
        :row-key="(row: any) => row.id"
        :bordered="false"
        size="small"
      />
    </section>

    <section class="novels-section">
      <div class="section-head">
        <div class="section-head-left">
          <h3 class="section-title">最近作品</h3>
          <n-tag size="small" :bordered="false" type="info">{{ novels.length }}</n-tag>
        </div>
        <div class="section-head-right">
          <n-input v-model:value="searchQuery" placeholder="搜索..." clearable size="small" style="width:160px" />
          <n-button size="small" secondary @click="loadNovels" :loading="novelsLoading">刷新</n-button>
        </div>
      </div>

      <div v-if="novelsLoading && novels.length === 0" class="novels-skeleton">
        <n-skeleton v-for="i in 3" :key="i" text :repeat="4" class="skeleton-card" />
      </div>

      <div v-else-if="!novelsLoading && filteredNovels.length === 0" class="empty-block">
        <div class="empty-icon"><n-icon :size="40"><Library /></n-icon></div>
        <h4 class="empty-title">{{ searchQuery ? '未找到匹配作品' : '还没有作品' }}</h4>
        <p class="empty-desc">{{ searchQuery ? '试试换个关键词' : '在上面输入梗概，创建你的第一部小说' }}</p>
        <n-button v-if="!searchQuery" type="primary" @click="scrollToCreate">开始创作</n-button>
      </div>

      <div v-else class="novels-scroll">
        <div v-for="(novel, idx) in filteredNovels" :key="novel.id" class="novel-card-h" :style="{ animationDelay: idx * 0.05 + 's' }" @click="router.push('/writing/' + novel.id)">
          <div class="nc-head">
            <div class="nc-title-row">
              <span class="nc-dot" :class="'dot-' + novel.status" />
              <span class="nc-title">{{ novel.title }}</span>
            </div>
            <n-tag :type="statusType(novel.status)" size="tiny" :bordered="false" round>{{ statusLabel(novel.status) }}</n-tag>
          </div>
          <div class="nc-progress">
            <n-progress type="line" :percentage="novelChapterPercent(novel)" :height="6" :border-radius="3" :show-indicator="false" :color="novel.status === 'completed' ? '#10B981' : undefined" processing />
          </div>
          <div class="nc-meta">
            <div class="nc-meta-item"><span class="nc-meta-val">{{ novel.chapter_count || 0 }}</span><span class="nc-meta-label">章节</span></div>
            <div class="nc-meta-item"><span class="nc-meta-val">{{ fmtWords(novel.total_words || 0) }}</span><span class="nc-meta-label">字数</span></div>
            <div class="nc-meta-item"><span class="nc-meta-val">{{ fmtDate(novel.updated_at) }}</span><span class="nc-meta-label">更新</span></div>
          </div>
          <div class="nc-actions" @click.stop>
            <n-button size="tiny" @click="router.push('/writing/design/' + novel.id)">剧情</n-button>
            <n-button size="tiny" type="primary" @click="router.push('/writing/' + novel.id)">写作</n-button>
            <n-button size="tiny" secondary @click="router.push('/writing/pipeline?novel=' + novel.id)">管线</n-button>
          </div>
        </div>
      </div>

      <div v-if="novels.length > 8 && !searchQuery" class="show-more">
        <n-button text type="primary" @click="router.push('/writing/novels')">
          查看全部 {{ novels.length }} 部作品 →
        </n-button>
      </div>
    </section>

  </div>
</template>
<script setup lang="ts">
import { ref, reactive, computed, onMounted, h } from 'vue'
import { useRouter } from 'vue-router'
import {
  NButton, NIcon, NCard, NInput, NText, NTag, NSpace, NAlert, NEmpty, NSkeleton,
  NDataTable, NSpin, NCollapseTransition,
} from 'naive-ui'
import { Plus, Sparkles, Rocket, Library, BookOpen, Upload, ChevronRight, FileText } from 'lucide-vue-next'
import { useWritingStore } from '../stores/writing'
import { usePackagesStore } from '../stores/packages'
import * as writingApi from '../api/writing'
import api from '../api/client'
import type { Novel } from '../api/writing'

const router = useRouter()
const SparklesIcon = Sparkles
const loadError = ref("")
const store = useWritingStore()
const pkgStore = usePackagesStore()

const stats = ref({ total_novels: 0, total_chapters: 0, total_words: 0, completed_chapters: 0, total_packages: 0 })
const statsLoading = ref(true)

async function loadStats() {
  try { const res = await writingApi.getGlobalStats(); stats.value = res.data }
  catch { /* silent */ }
  finally { statsLoading.value = false }
}

// ponytail: U04 修复 — statItems 移除（首页顶栏 KPI 已删除，统计在侧栏展示）
// 触发条件: 决定恢复首页 KPI 时，删除此占位并参考 docs/modules/frontend-overview §2.3
void stats

// ponytail: U07 修复 — pipelineStages 移除（首页 P0-P4 流水线已删除，侧栏 menuitem 保留）
// 触发条件: 若需要单独展示 P0-P4 流程图，参考 docs/modules/workbench-layout §3
void stats

const creating = ref(false)
const createError = ref('')
const createOk = ref('')

const form = reactive({
  title: '', length: 'medium' as string,
  genre: '', packageId: '', totalChapters: 100, wordsPerChapter: 3000,
})

const selectedPkg = computed(() => {
  if (!form.packageId) return null
  return pkgStore.packages.find((p: any) => p.id === form.packageId) || null
})

function selectPackage(pkg: any) {
  form.packageId = pkg.id
  if (!form.title) form.title = pkg.name
  createError.value = ''
}

async function handleCreate() {
  if (!form.packageId) { createError.value = '请先选择一个亚文化包'; return }
  if (!form.title.trim()) { createError.value = '请输入书名'; return }
  const packageId = form.packageId
  if (!packageId) { createError.value = '请先导入一个亚文化包（点击上方"导入世界观"）'; return }
  creating.value = true; createError.value = ''; createOk.value = ''
  try {
    const result = await store.createNovel({ title: form.title || '未命名作品', package_id: packageId, novel_id: undefined })
    createOk.value = '创建成功，跳转中...'
    form.title = ''
    const novelId = result?.novel_id || result?.id
    if (novelId) setTimeout(() => { router.push('/writing/' + novelId) }, 600)
    await loadNovels(); await loadStats()
  } catch (e: any) { createError.value = e?.response?.data?.detail || String(e) }
  finally { creating.value = false }
}

const searchQuery = ref('')
const novelsLoading = ref(false)
const novels = ref<Novel[]>([])

const filteredNovels = computed(() => {
  if (!searchQuery.value.trim()) return novels.value.slice(0, 6)
  const q = searchQuery.value.toLowerCase()
  return novels.value.filter(n => n.title?.toLowerCase().includes(q))
})

async function loadNovels() {
  novelsLoading.value = true
  try { const res = await writingApi.listNovels(); novels.value = res.data.novels || [] }
  catch { /* silent */ }
  finally { novelsLoading.value = false }
}

// ── 我的作品表格 ──
function goToPlotDesign(novelId: string) {
  router.push('/writing/design/' + novelId)
}

const deleteLoading = ref<Record<string, boolean>>({})

async function handleDeleteNovel(novel: Novel) {
  deleteLoading.value[novel.id] = true
  try {
    await writingApi.deleteNovel(novel.id)
    await loadNovels()
    await loadStats()
  } catch (e: any) {
    console.warn('[HomeView] delete failed:', e)
  } finally {
    deleteLoading.value[novel.id] = false
  }
}

const novelTableColumns = computed(() => [
  {
    title: '标题',
    key: 'title',
    width: 200,
    ellipsis: { tooltip: true },
    render(row: Novel) {
      return h('span', {
        style: { cursor: 'pointer', color: 'var(--shuxia-accent)', fontWeight: 600 },
        onClick: () => goToPlotDesign(row.id),
      }, row.title)
    },
  },
  {
    title: '状态',
    key: 'status',
    width: 90,
    render(row: Novel) {
      const labelMap: Record<string, string> = { draft: '草稿', planning: '规划中', designing: '设计中', writing: '写作中', completed: '已完成', paused: '已暂停', error: '异常' }
      return h('span', {}, [
        h('span', {
          style: {
            display: 'inline-block', width: '8px', height: '8px', borderRadius: '50%',
            marginRight: '6px',
            background: ({
              draft: 'var(--shuxia-info)', planning: 'var(--shuxia-info)',
              designing: 'var(--shuxia-warning)', writing: 'var(--shuxia-success)',
              completed: 'var(--shuxia-success)', paused: 'var(--shuxia-text-muted)',
              error: 'var(--shuxia-error)',
            })[row.status] || 'var(--shuxia-text-muted)',
            animation: row.status === 'writing' ? 'pulse-glow 2s infinite' : 'none',
          },
        }),
        h('span', {}, labelMap[row.status] || row.status),
      ])
    },
  },
  {
    title: '章节',
    key: 'chapters',
    width: 100,
    render(row: Novel) {
      return `${row.completed_chapters || 0} / ${row.chapter_count || 0}`
    },
  },
  {
    title: '字数',
    key: 'words',
    width: 80,
    render(row: Novel) { return fmtWords(row.total_words || 0) },
  },
  {
    title: '操作',
    key: 'actions',
    width: 140,
    render(row: Novel) {
      return h('div', { style: { display: 'flex', gap: '6px' } }, [
        h('button', {
          onClick: (e: Event) => { e.stopPropagation(); goToPlotDesign(row.id) },
          style: { cursor: 'pointer', fontSize: '12px', padding: '2px 8px', border: '1px solid var(--shuxia-accent-border)', borderRadius: '4px', background: 'transparent', color: 'var(--shuxia-accent)' },
        }, '打开'),
        h('button', {
          onClick: (e: Event) => { e.stopPropagation(); handleDeleteNovel(row) },
          disabled: deleteLoading.value[row.id],
          style: { cursor: 'pointer', fontSize: '12px', padding: '2px 8px', border: `1px solid var(--shuxia-error)`, borderRadius: '4px', background: 'transparent', color: 'var(--shuxia-error)' },
        }, deleteLoading.value[row.id] ? '...' : '删除'),
      ])
    },
  },
])

const packages = computed(() => pkgStore.packages)

// ── R2+R3: 世界观包展开 → 文档清单 ──
interface DocEntry { file: string; title?: string; description?: string }
const expandedPkg = ref<string | null>(null)
const pkgDocs = ref<Record<string, DocEntry[]>>({})
const pkgDocLoading = ref<Record<string, boolean>>({})

async function togglePkgDocs(pkgId: string) {
  if (expandedPkg.value === pkgId) { expandedPkg.value = null; return }
  expandedPkg.value = pkgId
  if (pkgDocs.value[pkgId]) return // 已缓存
  pkgDocLoading.value[pkgId] = true
  try {
    const { data } = await api.get(`/packages/${pkgId}`)
    pkgDocs.value[pkgId] = data.docs_list || data.docs || data.documents || []
  } catch { /* silent */ }
  finally { pkgDocLoading.value[pkgId] = false }
}

function fmtWords(n: number): string {
  if (!n) return '0'
  if (n >= 10000) return (n / 10000).toFixed(1) + 'w'
  if (n >= 1000) return (n / 1000).toFixed(1) + 'k'
  return String(n)
}

function fmtDate(d: string): string {
  if (!d) return ''
  return new Date(d).toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
}

function statusType(s: string): 'info' | 'success' | 'warning' | 'error' | 'default' {
  const m: Record<string, 'info' | 'success' | 'warning' | 'error' | 'default'> = {
    draft: 'info', planning: 'info', designing: 'warning', writing: 'success',
    completed: 'success', paused: 'warning', error: 'error',
  }
  return m[s] || 'default'
}

function statusLabel(s: string): string {
  const m: Record<string, string> = {
    draft: '草稿', planning: '规划中', designing: '设计中',
    writing: '写作中', completed: '已完成', paused: '已暂停', error: '异常',
  }
  return m[s] || s
}

function novelChapterPercent(n: Novel): number {
  if (n.status === 'completed') return 100
  if (!n.chapter_count) return 0
  return Math.min(99, Math.round((n.completed_chapters / Math.max(n.chapter_count, 1)) * 100))
}

function scrollToCreate() {
  document.getElementById('create-section')?.scrollIntoView({ behavior: 'smooth' })
}

// ponytail: U07 修复 — pipelineStages 移除（首页 P0-P4 流水线已删除，侧栏 menuitem 保留）
// 触发条件: 若需要单独展示 P0-P4 流程图，参考 docs/modules/workbench-layout §3
void router

onMounted(() => { loadStats(); loadNovels(); pkgStore.fetchPackages() })
</script>
<style scoped>
.home-root { padding: var(--shuxia-space-xl); max-width: 1100px; margin: 0 auto; }

.dash-stats {
  display: grid; grid-template-columns: repeat(4, 1fr);
  gap: 14px; margin-bottom: 24px;
}
.dash-card {
  display: flex; align-items: center; gap: 14px;
  padding: 18px 22px; background: var(--shuxia-bg-surface);
  border-radius: var(--shuxia-radius-md); border: 1px solid var(--shuxia-border);
  transition: box-shadow 0.15s;
}
.dash-card:hover { box-shadow: var(--shuxia-shadow-sm); }
.dash-accent { border-left: 3px solid var(--shuxia-accent); }
.dash-icon { width: 44px; height: 44px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.dash-body { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.dash-val { font-size: 22px; font-weight: 700; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-primary); }
.dash-label { font-size: 12px; color: var(--shuxia-text-muted); }

.quick-actions { display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 28px; }

.create-card { border-radius: var(--shuxia-radius-lg) !important; border: 1px solid var(--shuxia-accent-border) !important; background: var(--shuxia-bg-surface) !important; margin-bottom: 28px; }
.create-head { display: flex; gap: 12px; align-items: center; margin-bottom: 20px; }
.create-icon { width: 42px; height: 42px; border-radius: 12px; background: var(--shuxia-accent-soft); color: var(--shuxia-accent); display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 700; flex-shrink: 0; }
.create-title { margin: 0 0 2px; font-size: 18px; font-weight: 700; }
.create-sub { font-size: 13px; }

.create-step { margin-bottom: 4px; }
.create-step-label { font-size: 14px; font-weight: 600; margin-bottom: 10px; color: var(--shuxia-text-primary); }
.create-no-pkg { padding: 20px 0; display: flex; justify-content: center; }

.pkg-select-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px; }
.pkg-select-card { padding: 14px 16px; border: 1.5px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md); cursor: pointer; transition: all 0.15s; display: flex; flex-direction: column; gap: 6px; }
.pkg-select-card:hover { border-color: var(--shuxia-accent-border); }
.pkg-selected { border-color: var(--shuxia-accent) !important; background: var(--shuxia-accent-soft) !important; }
.psc-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.psc-name { font-size: 14px; font-weight: 600; }
.psc-desc { font-size: 12px; color: var(--shuxia-text-muted); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.psc-genre { font-size: 11px; color: var(--shuxia-accent); margin-top: 2px; }

.pkg-summary-card { margin-top: 2px; background: var(--shuxia-bg-surface) !important; }

.section-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.section-head-left { display: flex; align-items: center; gap: 8px; }
.section-head-right { display: flex; align-items: center; gap: 8px; }
.section-title { font-size: 16px; font-weight: 700; margin: 0; }

.novels-section { margin-bottom: 32px; }
.novels-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 14px; }

.novel-card { background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md); padding: 16px 18px; display: flex; flex-direction: column; gap: 12px; cursor: pointer; transition: box-shadow var(--shuxia-transition-base), transform 0.15s, border-color 0.15s; }
.novel-card:hover { box-shadow: var(--shuxia-shadow-md); transform: translateY(-2px); border-color: var(--shuxia-accent-border); }
.nc-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
.nc-title-row { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.nc-title { font-size: 15px; font-weight: 600; color: var(--shuxia-text-primary); line-height: 1.4; }
.nc-id { font-size: 10px; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-muted); flex-shrink: 0; }
.nc-meta { display: flex; gap: 18px; }
.nc-meta-item { display: flex; flex-direction: column; gap: 1px; }
.nc-meta-val { font-size: 14px; font-weight: 600; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-secondary); }
.nc-meta-label { font-size: 10px; color: var(--shuxia-text-muted); }
.nc-actions { display: flex; gap: 6px; padding-top: 8px; border-top: 1px solid var(--shuxia-divider); }
.show-more { display: flex; justify-content: center; margin-top: 16px; }

.pkgs-section { margin-bottom: 24px; }
.pkg-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 10px; }
.pkg-card { cursor: pointer; transition: transform 0.15s, box-shadow 0.15s; }
.pkg-card:hover { transform: translateY(-2px); box-shadow: var(--shuxia-shadow-md); }
.pkg-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px; }
.pkg-name { font-size: 14px; font-weight: 600; }
.pkg-actions { display: flex; gap: 4px; padding-top: 6px; border-top: 1px solid var(--shuxia-divider); margin-top: 4px; }
.pkg-desc { font-size: 12px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.pkg-card-footer { margin-top: 6px; padding-top: 6px; border-top: 1px solid var(--shuxia-divider); }

/* R2+R3: 世界观包展开 → 文档清单 */
.pkg-docs-list { margin-top: 8px; border-top: 1px solid var(--shuxia-divider); padding-top: 8px; }
.pkg-docs-loading { display: flex; justify-content: center; padding: 8px 0; }
.pkg-doc-item {
  display: flex; align-items: center; padding: 4px 6px; border-radius: 4px;
  cursor: pointer; transition: background .12s; margin-bottom: 2px;
}
.pkg-doc-item:hover { background: var(--shuxia-bg-hover); }
.pkg-doc-info { display: flex; flex-direction: column; min-width: 0; }
.pkg-doc-title { font-size: 12px; font-weight: 500; color: var(--shuxia-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.pkg-doc-file { font-size: 10px; color: var(--shuxia-text-muted); }

.nc-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.dot-draft, .dot-planning { background: var(--shuxia-info); }
.dot-designing { background: var(--shuxia-warning); }
.dot-writing { background: var(--shuxia-success); animation: pulse-glow 2s infinite; }
.dot-completed { background: var(--shuxia-success); }
.dot-paused { background: var(--shuxia-text-muted); }
.dot-error { background: var(--shuxia-error); }

.home-error { margin-bottom: 16px; }

/* P0-P4 流水线 */
.pipeline-section { margin-bottom: 24px; }
.pipeline-strip {
  display: flex; gap: 10px; overflow-x: auto;
  padding-bottom: 4px;
}
.pipeline-stage {
  flex: 1; min-width: 140px; display: flex; align-items: center; gap: 10px;
  padding: 12px 14px; background: var(--shuxia-bg-surface);
  border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md);
  cursor: pointer; transition: all 0.15s;
}
.pipeline-stage:hover { border-color: var(--shuxia-accent-border); box-shadow: var(--shuxia-shadow-sm); }
.ps-icon { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.ps-body { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.ps-phase { font-size: 12px; font-weight: 700; font-family: var(--shuxia-font-mono); color: var(--shuxia-accent); }
.ps-name { font-size: 13px; color: var(--shuxia-text-primary); white-space: nowrap; }

.dash-skeleton { display: flex; align-items: center; gap: 12px; padding: 16px 18px; background: var(--shuxia-bg-surface); border-radius: var(--shuxia-radius-md); border: 1px solid var(--shuxia-border); }

/* 欢迎引导 */
.welcome-banner { margin-bottom: 24px; }
.welcome-card { background: linear-gradient(135deg, var(--shuxia-accent-soft) 0%, transparent 100%) !important; border: 1px solid var(--shuxia-accent-border) !important; border-radius: var(--shuxia-radius-lg) !important; }
.welcome-content { display: flex; gap: 20px; align-items: flex-start; }
.welcome-icon { font-size: 40px; width: 60px; height: 60px; display: flex; align-items: center; justify-content: center; background: var(--shuxia-bg-surface); border-radius: 50%; flex-shrink: 0; }
.welcome-text { flex: 1; }
.welcome-title { margin: 0 0 6px; font-size: 18px; font-weight: 700; color: var(--shuxia-accent); }
.welcome-text p { margin: 0 0 12px; font-size: 13px; color: var(--shuxia-text-secondary); }
.welcome-steps { display: flex; flex-direction: column; gap: 10px; }
.ws-step { display: flex; gap: 12px; align-items: flex-start; }
.ws-num { width: 26px; height: 26px; border-radius: 50%; background: var(--shuxia-accent); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 700; flex-shrink: 0; }
.ws-step strong { font-size: 13px; color: var(--shuxia-text-primary); }
.ws-step p { margin: 2px 0 0; font-size: 12px; color: var(--shuxia-text-muted); }

/* 篇幅选择卡片 */

/* 横向滑动书卡 */
.novels-scroll {
  display: flex; gap: 14px; overflow-x: auto; overflow-y: hidden;
  padding-bottom: 8px; scrollbar-width: thin;
  -webkit-overflow-scrolling: touch;
}
.novels-scroll::-webkit-scrollbar { height: 4px; }
.novels-scroll::-webkit-scrollbar-thumb { background: var(--shuxia-border); border-radius: 2px; }

.novel-card-h {
  flex: 0 0 auto; width: 260px; max-width: 82vw;
  padding: 18px 20px; background: var(--shuxia-bg-surface);
  border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-lg);
  cursor: pointer; display: flex; flex-direction: column; gap: 12px;
  transition: all 0.2s ease; animation: fade-up 0.4s ease both;
}
.novel-card-h:hover { border-color: var(--shuxia-accent-border); box-shadow: var(--shuxia-shadow-md); transform: translateY(-2px); }

@keyframes fade-up { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }

.title-input-row {
  display: flex; gap: 12px; align-items: center;
}
.title-input { flex: 1; }
.create-status-msg { display: block; margin-top: 6px; }

@media (max-width: 768px) {
  .home-root { padding: var(--shuxia-space-md); }
  .dash-stats { grid-template-columns: repeat(2, 1fr); }
  .novels-grid { grid-template-columns: 1fr; }
  .quick-actions { flex-direction: column; }
}
</style>
