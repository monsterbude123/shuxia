<template>
  <div class="doc-viewer">
    <!-- 左侧文档列表 -->
    <div class="doc-sidebar">
      <div class="sidebar-header">
        <n-button text @click="router.push(`/packages/${route.params.id}`)">
          <template #icon><n-icon><ArrowLeft /></n-icon></template>
        </n-button>
        <n-input v-model:value="searchQuery" placeholder="搜索文档..." size="small" clearable />
      </div>

      <!-- 加载骨架 -->
      <div v-if="docsLoading" class="sidebar-skeleton">
        <n-skeleton v-for="i in 5" :key="i" text width="80%" :sharp="false" style="margin:12px 16px" />
      </div>

      <!-- 错误态 -->
      <div v-else-if="docsError" class="sidebar-error">
        <n-text depth="3" style="font-size:12px;text-align:center;display:block;padding:16px">{{ docsError }}</n-text>
        <n-button size="tiny" text type="primary" block @click="loadDocList">重试</n-button>
      </div>

      <!-- 空态 -->
      <div v-else-if="docsList.length === 0" class="sidebar-empty">
        <n-empty description="暂无文档" size="small" />
      </div>

      <!-- 文档菜单 -->
      <n-menu v-else :value="currentDoc" :options="docMenuOptions" @update:value="navigateDoc" />
    </div>

    <!-- 中间渲染内容 -->
    <div class="doc-content" v-if="doc">
      <!-- 面包屑 -->
      <div class="content-breadcrumb">
        <n-breadcrumb>
          <n-breadcrumb-item @click="router.push('/')">首页</n-breadcrumb-item>
          <n-breadcrumb-item @click="router.push(`/packages/${route.params.id}`)">{{ pkgName || '包详情' }}</n-breadcrumb-item>
          <n-breadcrumb-item>{{ doc.title || doc.file }}</n-breadcrumb-item>
        </n-breadcrumb>
      </div>

      <div class="content-header">
        <h1>{{ doc.title }}</h1>
        <n-space :size="6" align="center">
          <n-tag :bordered="false" size="small">{{ doc.category }}</n-tag>
          <n-tag v-for="t in doc.load_triggers" :key="t" size="tiny" :bordered="false" type="info">{{ t }}</n-tag>
        </n-space>
        <div class="flex-1" />
        <n-button-group size="small">
          <n-button :type="!editMode ? 'primary' : 'default'" @click="editMode = false">阅读</n-button>
          <n-button :type="editMode ? 'primary' : 'default'" @click="enterEditMode">编辑</n-button>
        </n-button-group>
      </div>

      <!-- 编辑模式 -->
      <div v-if="editMode" class="content-edit">
        <n-form label-placement="top" size="medium">
          <n-form-item label="Markdown 内容">
            <n-input
              v-model:value="editContent"
              type="textarea"
              :autosize="{ minRows: 20, maxRows: 40 }"
              placeholder="输入 Markdown 内容..."
            />
          </n-form-item>
          <n-form-item label="分类">
            <n-select v-model:value="editCategory" :options="categoryOptions" placeholder="选择分类" clearable />
          </n-form-item>
          <n-form-item label="触发词">
            <n-dynamic-tags v-model:value="editTriggers" />
          </n-form-item>
          <n-form-item>
            <n-space>
              <n-button type="primary" :loading="saving" @click="saveDoc">保存</n-button>
              <n-button @click="editMode = false">取消</n-button>
            </n-space>
          </n-form-item>
        </n-form>
      </div>

      <!-- 阅读模式 - 内容加载态 -->
      <div v-else-if="docLoading" class="content-loading">
        <n-skeleton text :repeat="12" />
      </div>

      <!-- 阅读模式 - 内容错误态 -->
      <div v-else-if="docError" class="content-error">
        <n-result status="error" :title="docError" size="small">
          <template #footer>
            <n-button @click="loadDoc(currentDoc)">重试</n-button>
          </template>
        </n-result>
      </div>

      <!-- 阅读模式 - 渲染内容 -->
      <div v-else class="content-body" v-html="renderedHtml" ref="contentRef"></div>

      <!-- 上下篇导航 -->
      <div v-if="prevDoc || nextDoc" class="content-nav">
        <n-button v-if="prevDoc" text @click="navigateDoc(prevDoc.file)">
          <template #icon><n-icon><ChevronLeft /></n-icon></template>
          {{ prevDoc.title || prevDoc.file }}
        </n-button>
        <div class="flex-1" />
        <n-button v-if="nextDoc" text @click="navigateDoc(nextDoc.file)">
          {{ nextDoc.title || nextDoc.file }}
          <template #icon><n-icon><ChevronRight /></n-icon></template>
        </n-button>
      </div>
    </div>

    <!-- 未选择文档 -->
    <div v-else class="doc-empty">
      <n-empty description="选择一份文档查看" size="large">
        <template #extra>
          <n-text depth="3">左侧列表中选择文档开始阅读</n-text>
        </template>
      </n-empty>
    </div>

    <!-- 右侧元数据 -->
    <div class="doc-meta" v-if="doc">
      <n-card title="元数据" size="small" :bordered="false">
        <n-descriptions label-placement="top" :column="1" size="small">
          <n-descriptions-item label="分类">{{ doc.category || '-' }}</n-descriptions-item>
          <n-descriptions-item label="描述">{{ doc.description || '-' }}</n-descriptions-item>
          <n-descriptions-item label="文件">{{ doc.file || '-' }}</n-descriptions-item>
        </n-descriptions>
      </n-card>

      <n-card v-if="doc.load_triggers?.length" title="触发词" size="small" :bordered="false" style="margin-top:8px">
        <n-space :size="4">
          <n-tag v-for="t in doc.load_triggers" :key="t" size="tiny" :bordered="false" type="info">{{ t }}</n-tag>
        </n-space>
      </n-card>

      <!-- 管线影响卡片 -->
      <n-card v-if="engineMapping" title="管线影响" size="small" :bordered="false" style="margin-top:8px">
        <n-space :size="4" style="margin-bottom:8px" align="center">
          <n-tag :bordered="false" size="small" :type="layerTagType(engineMapping.layer)">
            {{ engineMapping.layer }}
          </n-tag>
          <n-text depth="3" style="font-size:12px">消费层级</n-text>
        </n-space>
        <n-text depth="3" style="font-size:12px;display:block;margin-bottom:4px">提取目标</n-text>
        <n-space :size="4" wrap>
          <n-tag v-for="field in engineMapping.consumed_by" :key="field" size="tiny" :bordered="false" type="success">
            {{ fieldLabel(field) }}
          </n-tag>
        </n-space>
      </n-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick, h } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NIcon } from 'naive-ui'
import { ArrowLeft, ChevronLeft, ChevronRight, FileText } from 'lucide-vue-next'
import { marked } from 'marked'
import hljs from 'highlight.js'
import 'highlight.js/styles/github-dark-dimmed.css'
import api from '../api/client'
import { useToast } from '../composables/useToast'
import type { MenuOption } from 'naive-ui'

const route = useRoute()
const router = useRouter()
const toast = useToast()

// Edit mode
const editMode = ref(false)
const editContent = ref('')
const editCategory = ref('')
const editTriggers = ref<string[]>([])
const saving = ref(false)
const categoryOptions = ref<{ label: string; value: string }[]>([])

// Markdown
marked.use({
  renderer: {
    code(token: { text: string; lang?: string }) {
      const { text, lang } = token
      const language = (lang && hljs.getLanguage(lang)) ? lang : undefined
      const highlighted = language
        ? hljs.highlight(text, { language }).value
        : hljs.highlightAuto(text).value
      return `<pre><code class="hljs${language ? ` language-${language}` : ''}">${highlighted}</code></pre>`
    }
  }
})

const doc = ref<any>(null)
const docsList = ref<any[]>([])
const docsLoading = ref(true)
const docsError = ref('')
const docLoading = ref(false)
const docError = ref('')
const renderedHtml = ref('')
const searchQuery = ref('')
const contentRef = ref<HTMLElement>()
const currentDoc = ref('')
const pkgName = ref('')

// 管线影响数据
const previewData = ref<any>(null)
const engineMapping = computed(() => {
  if (!previewData.value?.doc_engine_mapping || !currentDoc.value) return null
  return previewData.value.doc_engine_mapping[currentDoc.value] || null
})

function layerTagType(layer: string): 'success' | 'warning' | 'error' | 'info' {
  const map: Record<string, 'success' | 'warning' | 'error' | 'info'> = {
    T0: 'error', T1: 'warning', T2: 'info', T3: 'success',
  }
  return map[layer] || 'info'
}

function fieldLabel(field: string): string {
  const map: Record<string, string> = {
    taboos: '硬约束', style_convention: '文风公约', characters: '角色',
    world_info: '世界信息', foreshadows: '伏笔', review_rules: '审查规则',
  }
  return map[field] || field
}

const docMenuOptions = computed<MenuOption[]>(() => {
  const q = searchQuery.value.toLowerCase()
  const filtered = q ? docsList.value.filter(d =>
    (d.title || d.file).toLowerCase().includes(q)
  ) : docsList.value
  return filtered.map(d => ({
    label: d.title || d.file,
    key: d.file,
    icon: () => h(NIcon, null, { default: () => h(FileText) }),
  }))
})

const currentIndex = computed(() => docsList.value.findIndex(d => d.file === currentDoc.value))
const prevDoc = computed(() => currentIndex.value > 0 ? docsList.value[currentIndex.value - 1] : null)
const nextDoc = computed(() => currentIndex.value < docsList.value.length - 1 ? docsList.value[currentIndex.value + 1] : null)

async function loadDocList() {
  docsLoading.value = true; docsError.value = ''
  try {
    const res = await api.get(`/packages/${route.params.id}/docs`)
    docsList.value = res.data.docs || []
    if (res.data.name) pkgName.value = res.data.name
  } catch (e: unknown) {
    docsError.value = '加载文档列表失败'
    console.warn('[DocViewer] loadDocList failed:', e)
  } finally {
    docsLoading.value = false
  }
}

async function loadDoc(fileName: string) {
  docLoading.value = true; docError.value = ''
  try {
    const res = await api.get(`/packages/${route.params.id}/docs/${encodeURIComponent(fileName)}`)
    doc.value = res.data
    renderedHtml.value = marked.parse(res.data.content || '') as string
    currentDoc.value = fileName
    await nextTick()
    contentRef.value?.querySelectorAll('pre code').forEach((block) => {
      if (!block.parentElement?.querySelector('.copy-btn')) {
        const btn = document.createElement('button')
        btn.className = 'copy-btn'
        btn.textContent = '复制'
        btn.onclick = () => {
          navigator.clipboard.writeText(block.textContent || '')
          btn.textContent = '已复制'
          setTimeout(() => btn.textContent = '复制', 2000)
        }
        block.parentElement!.style.position = 'relative'
        block.parentElement!.appendChild(btn)
      }
    })
  } catch (e: unknown) {
    docError.value = '加载文档内容失败'
    console.warn('[DocViewer] loadDoc failed:', e)
  } finally {
    docLoading.value = false
  }
}

function navigateDoc(fileName: string) {
  router.push(`/packages/${route.params.id}/docs/${encodeURIComponent(fileName)}`)
}

async function loadCategoryOptions() {
  try {
    const res = await api.get(`/packages/${route.params.id}`)
    const manifest = res.data.manifest
    if (manifest?.docs?.categories) {
      categoryOptions.value = manifest.docs.categories.map((c: { key: string; label: string }) => ({
        label: c.label,
        value: c.key,
      }))
    }
  } catch {
    categoryOptions.value = []
  }
}

async function loadPreview() {
  try {
    const res = await api.get(`/packages/${route.params.id}/preview`)
    previewData.value = res.data?.preview || null
  } catch {
    previewData.value = null
  }
}

function enterEditMode() {
  if (!doc.value) return
  editContent.value = doc.value.content || ''
  editCategory.value = doc.value.category || ''
  editTriggers.value = [...(doc.value.load_triggers || [])]
  editMode.value = true
}

async function saveDoc() {
  if (!doc.value) return
  saving.value = true
  try {
    await api.patch(`/packages/${route.params.id}/docs/${encodeURIComponent(doc.value.file)}`, {
      content: editContent.value,
      category: editCategory.value,
      load_triggers: editTriggers.value,
    })
    doc.value.content = editContent.value
    doc.value.category = editCategory.value
    doc.value.load_triggers = editTriggers.value
    renderedHtml.value = marked.parse(editContent.value || '') as string
    editMode.value = false
    toast.success('保存成功')
  } catch {
    toast.error('保存失败')
  } finally {
    saving.value = false
  }
}

watch(() => route.params.docId, (newId) => {
  if (newId) loadDoc(decodeURIComponent(newId as string))
})

onMounted(async () => {
  await loadDocList()
  loadCategoryOptions()
  loadPreview()
  if (route.params.docId) {
    await loadDoc(decodeURIComponent(route.params.docId as string))
  }
})
</script>

<style scoped>
.doc-viewer { display: flex; height: calc(100vh - 60px); }
.doc-sidebar {
  width: 260px; border-right: 1px solid var(--shuxia-border);
  overflow-y: auto; flex-shrink: 0; background: var(--shuxia-bg-surface);
}
.sidebar-header { padding: 12px; display: flex; align-items: center; gap: 8px; border-bottom: 1px solid var(--shuxia-border); }
.sidebar-skeleton { padding: 8px 0; }
.sidebar-error, .sidebar-empty { padding: 32px 16px; display: flex; flex-direction: column; align-items: center; gap: 8px; }

.doc-content {
  flex: 1; overflow-y: auto; padding: 20px 32px 32px;
  background: var(--shuxia-bg-base); min-width: 0;
}
.content-breadcrumb { margin-bottom: 16px; }
.content-header { display: flex; align-items: center; gap: 12px; margin-bottom: 24px; flex-wrap: wrap; }
.content-header h1 { margin: 0; font-size: 24px; font-weight: 700; font-family: var(--shuxia-font-heading); }
.content-loading { padding: 24px 0; }
.content-error { display: flex; justify-content: center; padding: 48px 0; }
.content-body { line-height: 1.8; font-size: 15px; color: var(--shuxia-text-primary); }
.content-edit { max-width: 860px; }

.content-nav {
  display: flex; align-items: center; gap: 12px; margin-top: 32px;
  padding-top: 20px; border-top: 1px solid var(--shuxia-divider);
}
.flex-1 { flex: 1; }

.doc-meta {
  width: 220px; border-left: 1px solid var(--shuxia-border);
  padding: 12px; overflow-y: auto; flex-shrink: 0; background: var(--shuxia-bg-surface);
}
.doc-empty { flex: 1; display: flex; align-items: center; justify-content: center; }

.content-body :deep(h2) {
  margin-top: 32px; border-bottom: 1px solid var(--shuxia-border);
  padding-bottom: 8px; font-family: var(--shuxia-font-heading);
}
.content-body :deep(h3) { margin-top: 24px; font-family: var(--shuxia-font-heading); }
.content-body :deep(pre) { border-radius: 8px; margin: 16px 0; }
.content-body :deep(code) { font-family: var(--shuxia-font-mono); font-size: 13px; }
.content-body :deep(table) { border-collapse: collapse; width: 100%; margin: 16px 0; }
.content-body :deep(th), .content-body :deep(td) { border: 1px solid var(--shuxia-border); padding: 8px 12px; text-align: left; }
.content-body :deep(th) { background: var(--shuxia-bg-elevated); font-weight: 600; }
.content-body :deep(blockquote) { border-left: 3px solid var(--shuxia-accent); padding-left: 16px; color: var(--shuxia-text-secondary); }
.content-body :deep(p) { margin: 12px 0; }

.copy-btn {
  position: absolute; top: 8px; right: 8px;
  background: var(--shuxia-accent); color: #fff; border: none;
  border-radius: 4px; padding: 4px 8px; font-size: 12px;
  cursor: pointer; opacity: 0; transition: opacity 0.2s;
}
.content-body :deep(pre):hover .copy-btn { opacity: 1; }
</style>
