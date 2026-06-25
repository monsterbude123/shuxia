<template>
  <div class="detail-view" v-if="pkg">
    <div class="detail-header">
      <n-button text @click="router.push('/')">
        <template #icon><n-icon><arrow-left-icon /></n-icon></template>
        返回
      </n-button>
      <n-space>
        <n-button @click="validatePackage" :loading="validating">验证</n-button>
        <n-button @click="reparsePackage" :loading="reparsing">重新解析</n-button>
        <n-button @click="router.push(`/packages/${pkg.id}/graph`)">
          <template #icon><n-icon><git-graph-icon /></n-icon></template>
          依赖图
        </n-button>
        <n-button size="small" @click="toggleMetaEdit">{{ editingMeta ? "保存" : "编辑" }}</n-button>
        <n-button type="primary" @click="exportPackage">导出</n-button>
        <n-dropdown v-if="linkedNovels.length > 0" trigger="click" :options="syncNovelOptions" @select="handleSyncToNovel">
          <n-button :loading="syncingNovel">同步到 Novel</n-button>
        </n-dropdown>
        <n-button v-else-if="linkedNovelsFetched" disabled size="small" secondary>无关联 Novel</n-button>
        <n-popconfirm @positive-click="handleDelete">
          <template #trigger><n-button type="error" secondary>删除</n-button></template>
          确定删除 {{ pkg.name }} 吗？将移除 {{ pkg.entries_count }} 份文档。
        </n-popconfirm>
      </n-space>
    </div>

    <n-card class="meta-card">
      <h2>{{ pkg.name }} <n-tag :bordered="false">v{{ pkg.version }}</n-tag></h2>
      <n-descriptions label-placement="left" :column="2" v-if="manifest">
        <n-descriptions-item label="作者">{{ pkg.author || '-' }}</n-descriptions-item>
        <n-descriptions-item label="文档数">{{ pkg.entries_count }}</n-descriptions-item>
        <n-descriptions-item label="导入时间">{{ formatTime(pkg.import_time) }}</n-descriptions-item>
        <n-descriptions-item label="兼容题材">
          <n-tag v-for="g in pkg.compatible_genres" :key="g" size="small" style="margin-right: 4px">{{ g }}</n-tag>
          <span v-if="!pkg.compatible_genres?.length">-</span>
        </n-descriptions-item>
        <n-descriptions-item label="描述" :span="2">{{ pkg.description || '-' }}</n-descriptions-item>
      </n-descriptions>
    </n-card>

    <n-tabs v-model:value="activeTab" type="line" animated>
      <n-tab-pane name="docs" tab="文档清单">
        <n-card class="docs-card">
          <n-collapse v-if="docsByCategory.length">
            <n-collapse-item v-for="group in docsByCategory" :key="group.key" :title="`${group.label} (${group.docs.length})`">
              <n-list hoverable clickable>
                <n-list-item
                  v-for="doc in group.docs" :key="doc.file"
                  @click="router.push(`/packages/${pkg.id}/docs/${encodeURIComponent(doc.file)}`)"
                >
                  <n-thing :title="doc.title || doc.file" :description="doc.description">
                    <template #header-extra>
                      <n-tag v-for="t in doc.load_triggers" :key="t" size="tiny" style="margin-left: 4px">{{ t }}</n-tag>
                    </template>
                  </n-thing>
                </n-list-item>
              </n-list>
            </n-collapse-item>
          </n-collapse>
          <n-empty v-else description="暂无文档" class="no-docs" />
        </n-card>
      </n-tab-pane>

      <n-tab-pane name="concepts" tab="概念注册表">
        <n-card class="docs-card">
          <n-empty description="管理世界观的术语定义和概念注册" size="small">
            <template #extra>
              <n-button type="primary" @click="router.push(`/packages/${pkg.id}/concepts`)">打开概念注册表</n-button>
            </template>
          </n-empty>
        </n-card>
      </n-tab-pane>

      <n-tab-pane name="dimensions" tab="维度管理">
        <n-card class="docs-card">
          <div class="dim-layout">
            <!-- 左侧维度列表 -->
            <div class="dim-list">
              <div class="dim-list-head">
                <n-text strong>维度列表</n-text>
                <n-button size="tiny" type="primary" @click="startAddDimension">新增维度</n-button>
              </div>
              <n-data-table
                :columns="dimColumns"
                :data="dimensions"
                :row-key="(row: DimItem) => row.key"
                :single-line="false"
                size="small"
                max-height="400"
                :row-props="(row: DimItem) => ({ style: 'cursor:pointer', onClick: () => selectDimension(row) })"
              />
            </div>
            <!-- 右侧编辑面板 -->
            <div class="dim-editor">
              <n-text strong>{{ editingDim ? (isNewDim ? '新增维度' : '编辑维度') : '选择一个维度' }}</n-text>
              <n-form v-if="editingDim" :model="editingDim" label-placement="top" size="small" class="dim-form">
                <n-form-item label="Key（标识符）">
                  <n-input v-model:value="editingDim.key" :disabled="!isNewDim" placeholder="如 world_law" />
                </n-form-item>
                <n-form-item label="Label（显示名）">
                  <n-input v-model:value="editingDim.label" placeholder="如 世界法则" />
                </n-form-item>
                <n-form-item label="Category（分类）">
                  <n-input v-model:value="editingDim.category" placeholder="如 core / magic / social" />
                </n-form-item>
                <n-form-item label="Description（描述）">
                  <n-input v-model:value="editingDim.description" type="textarea" :rows="3" placeholder="维度说明…" />
                </n-form-item>
                <n-space>
                  <n-button type="primary" size="small" @click="saveDimension" :loading="savingDim">保存</n-button>
                  <n-popconfirm v-if="!isNewDim" @positive-click="confirmDeleteDim">
                    <template #trigger><n-button type="error" size="small" secondary>删除</n-button></template>
                    确定删除维度 "{{ editingDim.label }}" 吗？
                  </n-popconfirm>
                  <n-button size="small" @click="cancelEditDim">取消</n-button>
                </n-space>
              </n-form>
            </div>
          </div>
        </n-card>
      </n-tab-pane>
    </n-tabs>

    <!-- 验证报告弹窗 -->
    <n-modal v-model:show="showReport" title="验证报告" style="width: 700px">
      <div v-if="report" class="report-content">
        <div class="report-score" :class="scoreClass">{{ report.total_score?.toFixed(1) || 0 }} / 100</div>
        <div v-for="(dim, key) in report.dimensions" :key="key" class="dim-row">
          <span class="dim-label">{{ dim.label }}</span>
          <n-progress type="line" :percentage="(dim.score / dim.max) * 100" :height="20"
            :color="dim.score / dim.max > 0.6 ? '#18a058' : '#f0a020'" />
          <span class="dim-score">{{ dim.score }}/{{ dim.max }}</span>
        </div>
        <div v-if="report.term_violations?.length" class="violations">
          <h4>术语违规 ({{ report.term_violations.length }})</h4>
          <n-tag v-for="(v, i) in report.term_violations.slice(0, 10)" :key="i" type="warning" size="small" style="margin: 2px">
            {{ v.file }}:{{ v.line }} — "{{ v.alias }}" → {{ v.canonical }}
          </n-tag>
        </div>
      </div>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NButton, NIcon, NDropdown, useMessage } from 'naive-ui'
import type { DataTableColumn } from 'naive-ui'
import { ArrowLeft, GitGraph, RefreshCw } from 'lucide-vue-next'
import api from '../api/client'
import { usePackagesStore } from '../stores/packages'

interface DocEntry {
  file: string
  title?: string
  description?: string
  category?: string
  load_triggers?: string[]
}

interface PackageDetail {
  id: string
  name: string
  version: string
  author?: string
  entries_count: number
  import_time: string
  description?: string
  compatible_genres?: string[]
}

interface ManifestCategory {
  key: string
  label: string
}

interface ManifestData {
  docs?: {
    categories?: ManifestCategory[]
  }
}

interface DimReport {
  label: string
  score: number
  max: number
}

interface TermViolation {
  file: string
  line: number
  alias: string
  canonical: string
}

interface ValidationReport {
  total_score: number
  dimensions: Record<string, DimReport>
  term_violations: TermViolation[]
}

interface DimItem {
  key: string
  label: string
  category: string
  description: string
}

const route = useRoute()
const router = useRouter()
const store = usePackagesStore()
const message = useMessage()

const arrowLeftIcon = ArrowLeft
const gitGraphIcon = GitGraph

const activeTab = ref('docs')
const pkg = ref<PackageDetail | null>(null)
const manifest = ref<ManifestData | null>(null)
const docsList = ref<DocEntry[]>([])
const loading = ref(true)
const editingMeta = ref(false)
const editName = ref("")
const editVersion = ref("")
const editAuthor = ref("")
const editDescription = ref("")
const validating = ref(false)
const reparsing = ref(false)

// ── 同步到 Novel ──
const syncingNovel = ref(false)
const linkedNovels = ref<Array<{id: string, title: string}>>([])
const linkedNovelsFetched = ref(false)
const showReport = ref(false)
const report = ref<ValidationReport | null>(null)

// ── 维度管理 ──
const dimensions = ref<DimItem[]>([])
const editingDim = ref<DimItem | null>(null)
const isNewDim = ref(false)
const savingDim = ref(false)

const dimColumns: DataTableColumn<DimItem>[] = [
  { title: 'Key', key: 'key', ellipsis: true, width: 120 },
  { title: 'Label', key: 'label', ellipsis: true, width: 120 },
  { title: 'Category', key: 'category', width: 100 },
]

const docsByCategory = computed(() => {
  const groups: Record<string, { key: string; label: string; docs: DocEntry[] }> = {}
  const catLabels: Record<string, string> = {}
  if (manifest.value?.docs?.categories) {
    for (const c of manifest.value.docs.categories) {
      catLabels[c.key] = c.label
    }
  }
  for (const doc of docsList.value) {
    const cat = doc.category || 'other'
    if (!groups[cat]) groups[cat] = { key: cat, label: catLabels[cat] || cat, docs: [] }
    groups[cat].docs.push(doc)
  }
  return Object.values(groups)
})

const scoreClass = computed(() => {
  if (!report.value) return ''
  const s = report.value.total_score || 0
  return s >= 80 ? 'score-pass' : s >= 60 ? 'score-warn' : 'score-fail'
})

function selectDimension(row: DimItem) {
  editingDim.value = { ...row }
  isNewDim.value = false
}

function startAddDimension() {
  editingDim.value = { key: '', label: '', category: '', description: '' }
  isNewDim.value = true
}

async function saveDimension() {
  if (!editingDim.value || !editingDim.value.key || !editingDim.value.label) return
  savingDim.value = true
  try {
    const payload = { ...editingDim.value }
    if (isNewDim.value) {
      await api.post(`/packages/${route.params.id}/dimensions`, payload)
    } else {
      await api.put(`/packages/${route.params.id}/dimensions/${payload.key}`, payload)
    }
    await loadDimensions()
    editingDim.value = null
    isNewDim.value = false
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || '保存维度失败')
  } finally {
    savingDim.value = false
  }
}

async function confirmDeleteDim() {
  if (!editingDim.value) return
  try {
    await api.delete(`/packages/${route.params.id}/dimensions/${editingDim.value.key}`)
    await loadDimensions()
    editingDim.value = null
    isNewDim.value = false
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || '删除维度失败')
  }
}

function cancelEditDim() {
  editingDim.value = null
  isNewDim.value = false
}


const syncNovelOptions = computed(() =>
  linkedNovels.value.map(n => ({
    label: n.title,
    key: n.id,
  }))
)

async function fetchLinkedNovels() {
  try {
    const res = await api.get("/writing/novels")
    const novels = res.data.novels || []
    linkedNovels.value = novels.filter((n: any) => n.subculture_package_id === route.params.id)
  } catch { linkedNovels.value = [] }
  finally { linkedNovelsFetched.value = true }
}

async function handleSyncToNovel(novelId: string) {
  syncingNovel.value = true
  try {
    const res = await api.post(`/packages/${route.params.id}/sync-to-novel/${novelId}`)
    message.success(`已同步 ${res.data.package_name} → Novel`)
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || "同步失败")
  } finally { syncingNovel.value = false }
}

async function loadDimensions() {
  try {
    const res = await api.get(`/packages/${route.params.id}/dimensions`)
    dimensions.value = res.data.dimensions || []
  } catch { /* ignore */ }
}

async function toggleMetaEdit() {
  if (editingMeta.value) {
    try {
      await api.patch(`/packages/${route.params.id}`, {
        name: editName.value,
        version: editVersion.value,
        author: editAuthor.value,
        description: editDescription.value,
      })
      if (pkg.value) { pkg.value.name = editName.value; pkg.value.version = editVersion.value; pkg.value.author = editAuthor.value; pkg.value.description = editDescription.value }
      message.success("元数据已更新")
      editingMeta.value = false
    } catch (e: unknown) { message.error("保存失败") }
  } else {
    editName.value = pkg.value?.name || ""
    editVersion.value = pkg.value?.version || ""
    editAuthor.value = pkg.value?.author || ""
    editDescription.value = pkg.value?.description || ""
    editingMeta.value = true
  }
}

onMounted(async () => {
  fetchLinkedNovels()
  try {
    const res = await api.get(`/packages/${route.params.id}`)
    pkg.value = res.data.package
    manifest.value = res.data.manifest
    docsList.value = res.data.docs_list || []
  } catch {
    pkg.value = null
  } finally {
    loading.value = false
  }
  loadDimensions()
})

async function validatePackage() {
  validating.value = true
  try {
    const res = await api.post(`/packages/${route.params.id}/validate`)
    report.value = res.data.report
    showReport.value = true
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || '验证失败')
  } finally {
    validating.value = false
  }
}

async function reparsePackage() {
  reparsing.value = true
  try {
    const res = await api.post(`/packages/${route.params.id}/reparse`)
    message.success(`已重新解析 ${res.data.reclassified} 份文档`)
    const reload = await api.get(`/packages/${route.params.id}`)
    pkg.value = reload.data.package
    manifest.value = reload.data.manifest
    docsList.value = reload.data.docs_list || []
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || '重新解析失败')
  } finally {
    reparsing.value = false
  }
}

async function exportPackage() {
  try {
    const res = await api.get(`/packages/${route.params.id}/export`, { responseType: 'blob' })
    const url = URL.createObjectURL(res.data as Blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `package_${route.params.id as string}.zip`
    a.click()
    URL.revokeObjectURL(url)
  } catch {
    // 错误已由拦截器统一上报
  }
}

async function handleDelete() {
  try {
    await store.deletePackage(route.params.id as string)
    router.push('/')
  } catch {
    // 错误已由拦截器统一上报
  }
}

function formatTime(iso: string) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.detail-view { padding: var(--shuxia-space-xl); max-width: 1000px; margin: 0 auto; }
.detail-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.meta-card { margin-bottom: 20px; border: 1px solid var(--shuxia-border); }
.meta-card h2 { margin: 0 0 16px 0; display: flex; align-items: center; gap: 8px; font-family: var(--shuxia-font-heading); }
.docs-card { border: 1px solid var(--shuxia-border); }
.no-docs { padding: 40px 0; }
.report-content { padding: 8px 0; }
.report-score { font-size: 36px; font-weight: 700; text-align: center; margin-bottom: 20px; font-family: var(--shuxia-font-mono); }
.score-pass { color: #34D399; }
.score-warn { color: #FBBF24; }
.score-fail { color: #F87171; }
.dim-row { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.dim-label { width: 90px; flex-shrink: 0; font-weight: 500; }
.dim-score { width: 60px; text-align: right; flex-shrink: 0; font-family: var(--shuxia-font-mono); }
.violations { margin-top: 16px; }
.violations h4 { margin: 8px 0; }

/* 维度管理布局 */
.dim-layout { display: flex; gap: 24px; }
.dim-list { flex: 0 0 320px; }
.dim-list-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.dim-editor { flex: 1; }
.dim-editor > :first-child { display: block; margin-bottom: 12px; }
.dim-form { max-width: 400px; }
</style>
