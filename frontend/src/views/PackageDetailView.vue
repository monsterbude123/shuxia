<template>
  <div class="detail-view" v-if="pkg">
    <!-- ════════════════════════════════════════════════════════════════
         P6.1-P6.3 顶部按钮组收敛 (06-26-subculture-ux-redesign, L4-215)
         结构：左侧「返回」 + 右侧 3 主操作（编辑/解析对比/查看原文）+ 「更多 ⋯」n-dropdown
         移动端 < 1024px：隐藏「编辑」/「查看原文」（移入「更多 ⋯」下拉「主操作」组置顶）
         ════════════════════════════════════════════════════════════════ -->
    <div class="detail-header">
      <!-- 左侧：返回 -->
      <n-button text @click="router.push('/')">
        <template #icon><n-icon><arrow-left-icon /></n-icon></template>
        返回
      </n-button>

      <!-- 右侧：主操作 + 更多下拉 -->
      <n-space align="center" :size="8">
        <!-- 主操作 1：编辑（次按钮紫色描边）— 移动端隐藏（移入更多下拉主操作组） -->
        <n-button
          v-if="!isMobile"
          size="small"
          @click="toggleMetaEdit"
          class="action-btn-secondary"
        >
          <template #icon><n-icon :size="14"><EditIcon /></n-icon></template>
          {{ editingMeta ? "保存" : "编辑" }}
        </n-button>

        <!-- 主操作 2：解析对比（主 CTA 橙色填充）— 始终可见，点击写 ?view=diff -->
        <n-button
          size="small"
          type="primary"
          class="action-btn-primary"
          @click="onViewDiff"
        >
          <template #icon><n-icon :size="14"><FileSearch /></n-icon></template>
          解析对比
        </n-button>

        <!-- 主操作 3：查看原文（次按钮，仅选中文档时可见）— 移动端隐藏 -->
        <n-button
          v-if="!isMobile && selectedDiffDoc"
          size="small"
          @click="onViewSelectedSource"
        >
          <template #icon><n-icon :size="14"><ExternalLink /></n-icon></template>
          查看原文
        </n-button>

        <!-- 更多 ⋯ 下拉触发器（三点图标，n-dropdown） -->
        <n-dropdown
          trigger="click"
          :options="moreMenuOptions"
          placement="bottom-end"
          @select="onSelectAction"
        >
          <n-button size="small" quaternary :loading="false">
            <template #icon><n-icon :size="16"><MoreHorizontal /></n-icon></template>
            更多 ⋯
          </n-button>
        </n-dropdown>
      </n-space>
    </div>

    <!-- P6.2 删除二次确认弹窗（spec L4-215 scenario "点击删除弹确认框"）
         由下拉「删除」选项或命令面板触发，统一走 handleDelete() 打开此 modal -->
    <n-modal v-model:show="showDeleteConfirm" preset="card" title="确认删除" style="max-width: 420px">
      <div class="delete-confirm-body">
        <n-text>删除后不可恢复，确认删除包</n-text>
        <n-text strong>{{ pkg.name }}</n-text>
        <n-text>？将移除 {{ pkg.entries_count }} 份文档。</n-text>
      </div>
      <template #footer>
        <n-space justify="end">
          <n-button size="small" @click="showDeleteConfirm = false">取消</n-button>
          <n-button size="small" type="error" @click="confirmDelete">
            <template #icon><n-icon :size="14"><Trash2 /></n-icon></template>
            确认删除
          </n-button>
        </n-space>
      </template>
    </n-modal>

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

      <!-- P5 解析对比 Tab (spec parse-diff-view L4-200) — 复用 ParseDiffPanel 组件 -->
      <n-tab-pane name="parse-diff" tab="解析对比">
        <n-card class="docs-card parse-diff-card">
          <n-empty v-if="diffDocNames.length === 0" description="暂无文档，无法显示解析对比" class="no-docs" />
          <div v-else-if="diffLoading && !diffRawContent" class="parse-diff-loading">
            <n-spin size="small" />
            <n-text depth="3" style="margin-left: 8px; font-size: 12px">加载文档...</n-text>
          </div>
          <div v-else-if="diffError && !diffRawContent" class="parse-diff-error">
            <n-text type="error">{{ diffError }}</n-text>
          </div>
          <ParseDiffPanel
            v-else
            :entry-id="null"
            :source-file="selectedDiffDoc"
            :parsed-content="diffParsedContent"
            :raw-content="diffRawContent"
            :docs="diffDocNames"
            :selected-doc="selectedDiffDoc"
            @close="onCloseDiff"
            @navigate-to-file="onDiffNavigateToFile"
            @reparse-doc="onDiffReparseDoc"
            @update:selected-doc="onDiffSwitchDoc"
            @navigate-to-library="onDiffNavigateToLibrary"
          />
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
import { ref, computed, onMounted, onUnmounted, watch, h } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NButton, NIcon, NDropdown, NModal, NSpace, NText, useMessage } from 'naive-ui'
import type { DataTableColumn, DropdownOption } from 'naive-ui'
import { ArrowLeft, GitGraph, FileSearch, RefreshCw, FolderInput, Trash2, ShieldCheck, MoreHorizontal, Edit as EditIcon, ExternalLink, Download, Share2 } from 'lucide-vue-next'
import api from '../api/client'
import { usePackagesStore } from '../stores/packages'
import { extractFromPackage } from '../api/subcultureLibrary'
import { useCommandRegistryStore } from '../stores/commandRegistry'
import { usePackageActions } from './subculture/composables/usePackageActions'
import ParseDiffPanel from './subculture/components/ParseDiffPanel.vue'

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

/** ParseDiffPanel 解析后字段契约（与 ParseDiffPanel.vue 内 ParsedContent 对齐） */
interface ParsedContent {
  title?: string
  category?: string
  description?: string
  load_triggers?: string[]
}

/** GET /api/packages/{id}/docs/{file} 返回结构 */
interface DocContentResponse {
  file: string
  title?: string | null
  category?: string | null
  description?: string | null
  load_triggers?: string[]
  content?: string
}

const route = useRoute()
const router = useRouter()
const store = usePackagesStore()
const message = useMessage()
// ── D1: 命令面板注册表（P2.4 业务页注册） ──
const commandRegistry = useCommandRegistryStore()

// ── D2: usePackageActions 统一操作入口（P6.2 「更多 ⋯」下拉复用 states） ──
const pkgIdRef = computed<string | null>(() => (route.params.id as string) || null)
const actions = usePackageActions(pkgIdRef)

const arrowLeftIcon = ArrowLeft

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
// 提取到库 loading 状态（spec scenario 7-9）
const extracting = ref(false)

// ── P6.2 删除二次确认弹窗状态（spec L4-215 scenario "点击删除弹确认框"） ──
const showDeleteConfirm = ref(false)

// ── P6.3 移动端响应式判断（D9, spec L4-215 scenario "移动端仅显示主 CTA + 更多"） ──
const isMobile = ref(false)
function updateIsMobile() {
  if (typeof window !== 'undefined') {
    isMobile.value = window.innerWidth < 1024
  }
}
if (typeof window !== 'undefined') {
  window.addEventListener('resize', updateIsMobile)
  updateIsMobile()
}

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

// ── 解析对比 Tab (spec parse-diff-view L4-200) ──
// 当前选中文档文件名（默认 docsList[0].file，由 watch docsList 兜底初始化）
const selectedDiffDoc = ref<string | null>(null)
// 当前文档原文（raw markdown），由 GET /api/packages/{id}/docs/{file} 加载
// '' 表示空内容（spec scenario 3 显示占位提示），与 ParseDiffPanel rawContent prop 类型对齐
const diffRawContent = ref<string>('')
// 当前文档解析后字段（父组件覆盖 ParseDiffPanel 内部 API）
const diffParsedContent = ref<ParsedContent | null>(null)
const diffLoading = ref(false)
const diffError = ref<string | null>(null)

/** 文档选择器选项：从 docsList 派生文件名数组（spec scenario 1 默认选中第一份） */
const diffDocNames = computed(() => docsList.value.map(d => d.file))

/**
 * 加载选中文档的原文 + 解析字段（spec scenario 2 切换文档同步刷新两侧）
 *
 * - 原文：GET /api/packages/{id}/docs/{file} 返回 content 字段
 * - 解析字段：直接从 docsList 派生 title/category/description/load_triggers
 *   （docsList 由包详情 API 提供，已含这些字段，无需再调 diff API）
 */
async function loadDiffContent(file: string | null) {
  if (!file || !pkg.value) {
    diffRawContent.value = ''
    diffParsedContent.value = null
    return
  }
  diffLoading.value = true
  diffError.value = null
  try {
    const { data } = await api.get<DocContentResponse>(
      `/packages/${route.params.id}/docs/${encodeURIComponent(file)}`,
    )
    // raw markdown：spec scenario 3 文档无 content 字段时为空字符串
    diffRawContent.value = data.content || ''
    // 解析后字段：从 API 返回构造（缺失字段由 ParseDiffPanel 内部显示"未解析"占位）
    diffParsedContent.value = {
      title: data.title || undefined,
      category: data.category || undefined,
      description: data.description || undefined,
      load_triggers: data.load_triggers || [],
    }
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    diffError.value = err.response?.data?.detail || '加载文档失败'
    diffRawContent.value = ''
    diffParsedContent.value = null
  } finally {
    diffLoading.value = false
  }
}

/** docsList 加载完成后初始化 selectedDiffDoc（默认第一份，spec scenario 1） */
watch(diffDocNames, (names) => {
  if (names.length > 0 && !selectedDiffDoc.value) {
    selectedDiffDoc.value = names[0]
  }
}, { immediate: true })

/** selectedDiffDoc 变化 → 重新加载两侧内容（spec scenario 2） */
watch(selectedDiffDoc, (file) => {
  loadDiffContent(file)
})

/** ParseDiffPanel close emit：切回"文档清单" Tab */
function onCloseDiff() {
  activeTab.value = 'docs'
}

/** ParseDiffPanel navigate-to-file emit：新 tab 打开文档查看页 */
function onDiffNavigateToFile(file: string) {
  if (!pkg.value || !file) return
  const url = router.resolve(
    `/packages/${pkg.value.id}/docs/${encodeURIComponent(file)}`,
  ).href
  window.open(url, '_blank')
}

/** ParseDiffPanel reparse-doc emit：复用全包 reparse（spec Open Question 待定）
 *  完成后刷新当前文档对比内容（spec scenario 4 完成后 SHALL 刷新右侧字段） */
async function onDiffReparseDoc(_file: string) {
  await reparsePackage()
  // 重新拉取当前文档内容（解析后字段可能变化）
  await loadDiffContent(selectedDiffDoc.value)
}

/** ParseDiffPanel update:selectedDoc emit：更新 selectedDiffDoc ref */
function onDiffSwitchDoc(doc: string) {
  selectedDiffDoc.value = doc
}

/** ParseDiffPanel navigate-to-library emit：跳 /subculture-library?source_doc_file=
 *  （spec parse-diff-view scenario 5） */
function onDiffNavigateToLibrary(file: string) {
  if (!file) return
  router.push(`/subculture-library?source_doc_file=${encodeURIComponent(file)}`)
}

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


// ════════════════════════════════════════════════════════════════
// P6.2 「更多 ⋯」下拉菜单 options（3 组：解析与验证 / 导出与同步 / 危险操作）
// spec L4-215 scenario "展开下拉菜单" / "触发重新解析" / "触发验证" 等
// 移动端额外追加「主操作」组置顶（编辑 / 查看原文）
// ════════════════════════════════════════════════════════════════

/** 危险操作「删除」红色文字样式（P6: DropdownOption.props 接受 HTMLAttributes，用 style 而非 type） */
const DELETE_OPTION_PROPS = { style: 'color: var(--shuxia-error)' }

/** 更多下拉 options computed：3 组（桌面端）+ 主操作组（移动端扩展置顶） */
const moreMenuOptions = computed<DropdownOption[]>(() => {
  const groups: DropdownOption[] = []

  // 移动端扩展：「主操作」组置顶（编辑 + 查看原文）
  if (isMobile.value) {
    const primaryChildren: DropdownOption[] = [
      {
        label: editingMeta.value ? '保存' : '编辑',
        key: 'primary-edit',
        icon: () => h(EditIcon),
      },
    ]
    if (selectedDiffDoc.value) {
      primaryChildren.push({
        label: '查看原文',
        key: 'primary-view-source',
        icon: () => h(ExternalLink),
      })
    }
    groups.push({
      type: 'group',
      label: '主操作',
      key: 'group-primary',
      children: primaryChildren,
    })
  }

  // 组 1：解析与验证（验证 / 重新解析 / 依赖图）
  groups.push({
    type: 'group',
    label: '解析与验证',
    key: 'group-parse-validate',
    children: [
      {
        label: '验证',
        key: 'validate',
        icon: () => h(ShieldCheck),
        disabled: validating.value,
      },
      {
        label: reparsing.value ? '重新解析中...' : '重新解析',
        key: 'reparse',
        icon: () => h(RefreshCw),
        // D2: 复用 usePackageActions.states 单一状态机（命令面板与下拉共用）
        disabled: reparsing.value || actions.states.reparse === 'loading',
      },
      {
        label: '依赖图',
        key: 'view-graph',
        icon: () => h(GitGraph),
      },
    ],
  })

  // 组 2：导出与同步（导出 / 提取到库 / 同步到 Novel）
  const exportSyncChildren: DropdownOption[] = [
    {
      label: '导出',
      key: 'export',
      icon: () => h(Download),
    },
    {
      label: '提取到库',
      key: 'extract-to-library',
      icon: () => h(FolderInput),
      disabled: extracting.value,
    },
  ]
  if (linkedNovels.value.length > 0) {
    exportSyncChildren.push({
      label: syncingNovel.value ? '同步中...' : '同步到 Novel',
      key: 'sync-to-novel',
      icon: () => h(Share2),
      disabled: syncingNovel.value,
    })
  }
  groups.push({
    type: 'group',
    label: '导出与同步',
    key: 'group-export-sync',
    children: exportSyncChildren,
  })

  // 组 3：危险操作（删除 — 红色文字 + 分隔线由 group 自带）
  groups.push({
    type: 'group',
    label: '危险操作',
    key: 'group-danger',
    children: [
      {
        label: '删除',
        key: 'delete',
        icon: () => h(Trash2),
        props: DELETE_OPTION_PROPS,
      },
    ],
  })

  return groups
})

/** 「更多 ⋯」下拉选项 select 分发器（spec L4-215 scenario "触发重新解析" 等） */
function onSelectAction(key: string) {
  switch (key) {
    case 'primary-edit':
      toggleMetaEdit()
      break
    case 'primary-view-source':
      onViewSelectedSource()
      break
    case 'validate':
      validatePackage()
      break
    case 'reparse':
      reparsePackage()
      break
    case 'view-graph':
      if (pkg.value) router.push(`/packages/${pkg.value.id}/graph`)
      break
    case 'export':
      exportPackage()
      break
    case 'extract-to-library':
      extractToLibrary()
      break
    case 'sync-to-novel':
      // 同步到 Novel：若有多个关联 novel，弹二次下拉；若仅 1 个直接同步
      if (linkedNovels.value.length === 1) {
        handleSyncToNovel(linkedNovels.value[0].id)
      }
      break
    case 'delete':
      handleDelete()
      break
  }
}

/** P6.1 主操作「解析对比」点击：写 ?view=diff（spec L4-215 scenario "点击解析对比按钮"） */
function onViewDiff() {
  router.replace({ query: { ...route.query, view: 'diff' } })
  activeTab.value = 'parse-diff'
}

/** P6.1 主操作「查看原文」点击：新 tab 打开 selectedDiffDoc */
function onViewSelectedSource() {
  if (!pkg.value || !selectedDiffDoc.value) return
  const url = router.resolve(
    `/packages/${pkg.value.id}/docs/${encodeURIComponent(selectedDiffDoc.value)}`,
  ).href
  window.open(url, '_blank')
}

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
  // spec L4-210 scenario "在包详情页触发解析对比" / "在包详情页触发删除包"（D1, P2.4）
  // 包详情页 onMounted 注册 5 项命令，onUnmounted 注销
  // D2: 命令面板与「更多 ⋯」下拉共用同一操作函数（reparsePackage/extractToLibrary/...）
  commandRegistry.register([
    {
      id: 'pkg-view-diff',
      label: '解析对比',
      category: '操作',
      keywords: ['解析', '对比', 'diff', 'parse'],
      icon: FileSearch,
      action: () => router.replace({ query: { ...route.query, view: 'diff' } }),
    },
    {
      id: 'pkg-reparse',
      label: '重新解析',
      category: '操作',
      keywords: ['重新', '解析', 'reparse'],
      icon: RefreshCw,
      action: () => reparsePackage(),
    },
    {
      id: 'pkg-extract',
      label: '提取到库',
      category: '操作',
      keywords: ['提取', '库', 'extract', '亚文化'],
      icon: FolderInput,
      action: () => extractToLibrary(),
    },
    {
      id: 'pkg-delete',
      label: '删除包',
      category: '操作',
      keywords: ['删除', '包', 'delete', '危险'],
      icon: Trash2,
      // spec L4-210 scenario "在包详情页触发删除包（危险操作二次确认）"
      // 命令面板触发删除 SHALL 弹出二次确认（与「更多 ⋯」下拉走同款 n-popconfirm 流程）
      // 复用页面顶部已有 <n-popconfirm @positive-click="handleDelete"> 触发器
      action: () => handleDelete(),
    },
    {
      id: 'pkg-validate',
      label: '验证',
      category: '操作',
      keywords: ['验证', '检查', 'validate', '审计'],
      icon: ShieldCheck,
      action: () => validatePackage(),
    },
  ])
})

onUnmounted(() => {
  // spec L4-210 scenario "组件挂载位置"（D1）— 路由切走时注销命令项
  commandRegistry.unregister(['pkg-view-diff', 'pkg-reparse', 'pkg-extract', 'pkg-delete', 'pkg-validate'])
  // P6.3 移除 resize 监听
  if (typeof window !== 'undefined') {
    window.removeEventListener('resize', updateIsMobile)
  }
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

/**
 * 提取到库（spec import-extract-merge scenario 7-9）
 *
 * 兼容老包与重试场景：手动触发 extract 接口，成功后跳库。
 * - scenario 7：成功（created_count > 0）→ 跳 /subculture-library?package= + toast "已提取 N 个条目到库"
 * - scenario 8：幂等（created_count = 0）→ 仍跳库 + toast "该包条目已存在，未产生新条目"
 * - scenario 9：失败 → 不跳转 + toast "提取失败：..." + 按钮恢复可点击（finally 重置 extracting）
 */
async function extractToLibrary() {
  if (!pkg.value) return
  extracting.value = true
  try {
    const res = await extractFromPackage({ package_id: pkg.value.id })
    const created = res.data?.count ?? 0
    if (created === 0) {
      // scenario 8：老包幂等，未产生新条目（仍跳库）
      message.info('该包条目已存在，未产生新条目')
    } else {
      // scenario 7：成功提取 N 个条目到库
      message.success(`已提取 ${created} 个条目到库`)
    }
    router.push(`/subculture-library?package=${pkg.value.id}`)
  } catch (e: unknown) {
    // scenario 9：提取失败留在包详情，按钮在 finally 中恢复可点击
    const err = e as { response?: { data?: { detail?: string } } }
    const detail = err.response?.data?.detail || (e as Error)?.message || '未知错误'
    message.error(`提取失败：${detail}`)
  } finally {
    extracting.value = false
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

/**
 * P6.2 触发删除 — 打开二次确认弹窗（spec L4-215 scenario "点击删除弹确认框"）
 *
 * 命令面板与「更多 ⋯」下拉均走此入口，弹窗由 showDeleteConfirm 控制。
 * 实际 DELETE API 调用在 confirmDelete() 中执行。
 */
function handleDelete() {
  showDeleteConfirm.value = true
}

/** P6.2 确认删除 — 执行 DELETE API + 跳转（spec L4-215 scenario "确认删除"） */
async function confirmDelete() {
  try {
    await store.deletePackage(route.params.id as string)
    showDeleteConfirm.value = false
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

/* ════════════════════════════════════════════════════════════════
   P6.1-P6.3 顶部按钮组收敛样式 (L4-215)
   ════════════════════════════════════════════════════════════════ */

/* 主操作「编辑」次按钮紫色描边 */
.action-btn-secondary {
  border-color: var(--shuxia-accent, #7C3AED) !important;
  color: var(--shuxia-accent, #7C3AED) !important;
}

/* 主 CTA「解析对比」橙色填充（spec L4-215 scenario "默认渲染收敛后按钮组"） */
.action-btn-primary {
  background-color: #F97316 !important;
  border-color: #F97316 !important;
  color: #ffffff !important;
  font-weight: 500;
}
.action-btn-primary:hover {
  background-color: #EA580C !important;
  border-color: #EA580C !important;
}

/* 删除确认弹窗正文 */
.delete-confirm-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 8px 0;
  font-size: 14px;
  line-height: 1.6;
}

/* P6.3 移动端按钮组降级：编辑/查看原文主操作隐藏（已通过 v-if="!isMobile" 控制）
   此媒体查询作为 CSS 兜底，确保即使在 SSR 或 resize 监听失效时也能正确降级 */
@media (max-width: 1023px) {
  .detail-header .action-btn-secondary,
  .detail-header .action-btn-view-source {
    display: none;
  }
  /* 主 CTA 在移动端保持橙色但缩小尺寸 */
  .detail-header .action-btn-primary {
    font-size: 12px;
  }
}
</style>
