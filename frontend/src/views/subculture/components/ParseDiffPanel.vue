<template>
  <div class="parse-diff-panel">
    <!-- 顶部操作栏 -->
    <div class="parse-diff-panel__header">
      <n-space align="center" :size="8">
        <n-text depth="2" class="parse-diff-panel__title">解析对比</n-text>
        <n-tag v-if="sourceFile" size="tiny" :bordered="false" type="info">{{ sourceFile }}</n-tag>
      </n-space>
      <n-space :size="4">
        <n-button
          v-if="sourceFile"
          size="tiny"
          quaternary
          @click="onReparseDoc"
        >
          重新解析此文档
        </n-button>
        <n-button size="tiny" quaternary @click="onClose">关闭</n-button>
      </n-space>
    </div>

    <!-- P5.1 文档选择器 (spec scenario 1-2)：docs 非空时渲染，默认选中第一份文档 -->
    <div v-if="docs && docs.length > 0" class="parse-diff-panel__doc-selector">
      <n-text depth="3" class="parse-diff-panel__doc-label">文档：</n-text>
      <n-select
        :value="currentSelectedDoc"
        :options="docOptions"
        size="small"
        style="width: 240px"
        @update:value="onSwitchDoc"
      />
    </div>

    <!-- 左右分栏：原文 ↔ 解析后字段 -->
    <div class="parse-diff-panel__grid">
      <!-- 左侧：原文 (Raw Markdown) -->
      <div class="parse-diff-panel__col parse-diff-panel__col--raw">
        <div class="parse-diff-panel__col-title">原文 (Raw Markdown)</div>
        <div class="parse-diff-panel__col-body">
          <!-- P5.2 加载中状态 -->
          <div v-if="sourceLoading" class="parse-diff-panel__loading">
            <n-spin size="small" />
            <n-text depth="3" style="margin-left: 8px; font-size: 12px">加载原文...</n-text>
          </div>
          <!-- P5.2 错误状态 -->
          <n-text v-else-if="sourceError" type="error" class="parse-diff-panel__error">
            {{ sourceError }}
          </n-text>
          <template v-else>
            <!-- 原文文件链接（v-if 守卫：effectiveSourceFile 非空才渲染） -->
            <a
              v-if="effectiveSourceFile"
              class="parse-diff-panel__source-link"
              @click="onNavigateFile"
            >
              <n-icon :size="12"><FileText /></n-icon>
              <span>{{ effectiveSourceFile }}</span>
            </a>
            <pre v-if="effectiveRawContent" class="parse-diff-panel__raw">{{ effectiveRawContent }}</pre>
            <n-text v-else depth="3" class="parse-diff-panel__empty">
              该文档无 raw markdown 内容
            </n-text>
          </template>
        </div>
      </div>

      <!-- 右侧：解析后字段 -->
      <div class="parse-diff-panel__col parse-diff-panel__col--parsed">
        <div class="parse-diff-panel__col-title">解析后字段</div>
        <div class="parse-diff-panel__col-body">
          <!-- P5.3 加载中状态 -->
          <div v-if="diffLoading" class="parse-diff-panel__loading">
            <n-spin size="small" />
            <n-text depth="3" style="margin-left: 8px; font-size: 12px">加载解析字段...</n-text>
          </div>
          <!-- P5.3 错误状态 -->
          <n-text v-else-if="diffError" type="error" class="parse-diff-panel__error">
            {{ diffError }}
          </n-text>
          <template v-else>
            <!-- P5.3 referenced_count > 0 时显示"该文档已贡献到 N 个库条目"链接 (spec scenario 5) -->
            <a
              v-if="referencedCount > 0"
              class="parse-diff-panel__contribute-link"
              @click="onNavigateToLibrary"
            >
              <n-icon :size="12"><LinkIcon /></n-icon>
              <span>该文档已贡献到 {{ referencedCount }} 个库条目 →</span>
            </a>
            <n-descriptions label-placement="top" :column="1" size="small" bordered>
              <n-descriptions-item label="title">
                <n-text v-if="effectiveParsedContent?.title">{{ effectiveParsedContent.title }}</n-text>
                <n-text v-else depth="3" class="parse-diff-panel__placeholder">未解析</n-text>
              </n-descriptions-item>
              <n-descriptions-item label="category">
                <n-text v-if="effectiveParsedContent?.category">{{ effectiveParsedContent.category }}</n-text>
                <n-text v-else depth="3" class="parse-diff-panel__placeholder">未解析</n-text>
              </n-descriptions-item>
              <n-descriptions-item label="description">
                <n-text v-if="effectiveParsedContent?.description">{{ effectiveParsedContent.description }}</n-text>
                <n-text v-else depth="3" class="parse-diff-panel__placeholder">未解析</n-text>
              </n-descriptions-item>
              <n-descriptions-item label="load_triggers">
                <template v-if="effectiveParsedContent?.load_triggers && effectiveParsedContent.load_triggers.length > 0">
                  <n-tag
                    v-for="t in effectiveParsedContent.load_triggers"
                    :key="t"
                    size="tiny"
                    :bordered="false"
                    type="info"
                  >{{ t }}</n-tag>
                </template>
                <n-text v-else depth="3" class="parse-diff-panel__placeholder">未解析</n-text>
              </n-descriptions-item>
            </n-descriptions>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * ParseDiffPanel.vue — 可复用解析对比面板 (D5)
 *
 * 左右分栏：原文 (Raw Markdown) ↔ 解析后字段
 * 使用点：
 *  - PackageDetailView 解析对比 Tab（多文档场景，通过 docs prop + v-model:selectedDoc 切换）
 *  - SubcultureLibrary 右栏详情子面板（单文档场景，由 entry 决定 sourceFile）
 *
 * P5.2: 调 GET /v1/subculture/entries/{entry_id}/source 获取 raw_markdown
 * P5.3: 调 GET /v1/subculture/entries/{entry_id}/diff 获取 parsed 字段 + referenced_count
 *
 * 关联 spec: parse-diff-view scenario 1-7
 * 关联决策: design.md D5
 */
import { computed, onMounted, ref, watch } from 'vue'
import { NButton, NText, NTag, NSpace, NIcon, NDescriptions, NDescriptionsItem, NSelect, NSpin } from 'naive-ui'
import { FileText, Link2 as LinkIcon } from 'lucide-vue-next'
import api from '../../../api/client'

// ── 类型 ──

interface ParsedContent {
  title?: string
  category?: string
  description?: string
  load_triggers?: string[]
}

interface SourceResponse {
  entry_id: string
  source_doc_file?: string | null
  source_package_id?: string | null
  content?: string | null
  exists?: boolean
}

interface DiffResponse {
  entry_id: string
  source_doc_file?: string | null
  raw_markdown?: string | null
  parsed?: ParsedContent | null
  referenced_count?: number
}

// ── Props / Emits ──

const props = defineProps<{
  entryId: string | null
  sourceFile: string | null
  parsedContent: ParsedContent | null
  rawContent?: string
  /** P5.1: 可选文档列表，非空时渲染顶部 n-select 文档选择器（spec scenario 1） */
  docs?: string[]
  /** P5.1: 当前选中文档（v-model:selectedDoc），未提供时默认 docs[0] */
  selectedDoc?: string | null
}>()

const emit = defineEmits<{
  close: []
  'navigate-to-file': [file: string]
  'reparse-doc': [file: string]
  /** P5.1: v-model 协议，文档切换时触发（spec scenario 2） */
  'update:selectedDoc': [doc: string]
  /** P5.3: 双向跳转 file → entry，点击"该文档已贡献到 N 个库条目"链接时触发（spec scenario 5） */
  'navigate-to-library': [file: string]
}>()

// ── P5.1 文档选择器 ──

/** n-select 选项：将 docs 字符串数组映射为 { label, value } */
const docOptions = computed(() =>
  (props.docs || []).map(d => ({ label: d, value: d })),
)

/** 当前选中文档：优先 selectedDoc prop，否则取 docs[0]（spec scenario 1 默认选中第一份） */
const currentSelectedDoc = computed(() => {
  if (props.selectedDoc) return props.selectedDoc
  if (props.docs && props.docs.length > 0) return props.docs[0]
  return null
})

/** 切换文档：emit update:selectedDoc，父组件响应新文档加载两侧内容（spec scenario 2） */
function onSwitchDoc(doc: string) {
  emit('update:selectedDoc', doc)
}

// ── P5.2 解析前原文：调 source API ──

const sourceLoading = ref(false)
const sourceError = ref<string | null>(null)
const sourceData = ref<SourceResponse | null>(null)

/** 实际渲染的原文：优先 rawContent prop（父组件覆盖），否则用 API 返回 content */
const effectiveRawContent = computed(() => {
  if (props.rawContent !== undefined) return props.rawContent
  return sourceData.value?.content || ''
})

/** 实际渲染的 source 文件：优先 sourceFile prop，否则用 API 返回 source_doc_file */
const effectiveSourceFile = computed(() => {
  if (props.sourceFile) return props.sourceFile
  return sourceData.value?.source_doc_file || null
})

/** P5.2: 调 GET /v1/subculture/entries/{entry_id}/source 获取原文（spec scenario 2-3） */
async function fetchSource() {
  // 守卫：entryId 为 null 时不调 API（避免无效请求）
  if (!props.entryId) return
  // 守卫：rawContent prop 已提供时跳过 API（父组件覆盖）
  if (props.rawContent !== undefined) return

  sourceLoading.value = true
  sourceError.value = null
  try {
    const { data } = await api.get<SourceResponse>(
      `/v1/subculture/entries/${props.entryId}/source`,
    )
    sourceData.value = data
  } catch (err) {
    sourceError.value = err instanceof Error ? err.message : '加载原文失败'
    sourceData.value = null
  } finally {
    sourceLoading.value = false
  }
}

// ── P5.3 解析后字段：调 diff API ──

const diffLoading = ref(false)
const diffError = ref<string | null>(null)
const diffData = ref<DiffResponse | null>(null)

/** 实际渲染的解析后字段：优先 parsedContent prop（父组件覆盖），否则用 API 返回 parsed */
const effectiveParsedContent = computed<ParsedContent | null>(() => {
  if (props.parsedContent) return props.parsedContent
  return diffData.value?.parsed || null
})

/** 该文档已被多少个库条目引用（spec scenario 5） */
const referencedCount = computed<number>(() => {
  return diffData.value?.referenced_count || 0
})

/** P5.3: 调 GET /v1/subculture/entries/{entry_id}/diff 获取 parsed 字段 + referenced_count */
async function fetchDiff() {
  // 守卫：entryId 为 null 时不调 API
  if (!props.entryId) return
  // 守卫：parsedContent prop 已提供时跳过 API（父组件覆盖）— 但 referenced_count 仍需 API
  // 这里仍然调 API 取 referenced_count，effectiveParsedContent 会优先用 prop

  diffLoading.value = true
  diffError.value = null
  try {
    const { data } = await api.get<DiffResponse>(
      `/v1/subculture/entries/${props.entryId}/diff`,
    )
    diffData.value = data
  } catch (err) {
    diffError.value = err instanceof Error ? err.message : '加载解析字段失败'
    diffData.value = null
  } finally {
    diffLoading.value = false
  }
}

// ── 交互处理 ──

function onClose() {
  emit('close')
}

function onNavigateFile() {
  const file = effectiveSourceFile.value
  if (file) {
    emit('navigate-to-file', file)
  }
}

function onReparseDoc() {
  const file = effectiveSourceFile.value
  if (file) {
    emit('reparse-doc', file)
  }
}

/** P5.3: 点击"该文档已贡献到 N 个库条目"链接，触发 navigate-to-library 事件（spec scenario 5） */
function onNavigateToLibrary() {
  const file = effectiveSourceFile.value
  if (file) {
    emit('navigate-to-library', file)
  }
}

// P5.1/P5.2/P5.3 onMounted：默认选中第一份文档 + 触发 source/diff API 调用
onMounted(() => {
  // 默认选中第一份文档（若 selectedDoc 未提供且有 docs）
  if (!props.selectedDoc && props.docs && props.docs.length > 0) {
    emit('update:selectedDoc', props.docs[0])
  }
  // P5.2: 触发原文 API 调用
  fetchSource()
  // P5.3: 触发解析字段 API 调用
  fetchDiff()
})

// watch entryId 变化重新加载（spec scenario 2 切换文档同步刷新两侧）
watch(
  () => props.entryId,
  () => {
    fetchSource()
    fetchDiff()
  },
)
</script>

<style scoped>
.parse-diff-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  border: 1px solid var(--shuxia-border, #e5e7eb);
  border-radius: var(--shuxia-radius-sm, 6px);
  overflow: hidden;
}

.parse-diff-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-bottom: 1px solid var(--shuxia-border, #e5e7eb);
  background: var(--shuxia-bg-elevated, #fafafa);
}

/* P5.1 文档选择器 */
.parse-diff-panel__doc-selector {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-bottom: 1px solid var(--shuxia-border, #e5e7eb);
  background: var(--shuxia-bg, #ffffff);
}

.parse-diff-panel__doc-label {
  font-size: 12px;
  font-family: var(--shuxia-font-mono, "Fira Code", monospace);
  white-space: nowrap;
}

.parse-diff-panel__title {
  font-size: 13px;
  font-weight: 500;
}

/* P5.1 (06-26-subculture-ux-redesign) split-view 6fr/6fr — D6/D7 */
.parse-diff-panel__grid {
  display: grid;
  grid-template-columns: 6fr 6fr;
  gap: 12px;
  height: 100%;
  background: var(--shuxia-border, #e5e7eb);
  flex: 1;
  min-height: 0;
}

.parse-diff-panel__col {
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg, #ffffff);
  min-height: 0;
  /* P5.1 中间分隔条视觉强化：1px 紫色边框（D6/D7） */
  border-right: 1px solid var(--shuxia-accent, #7c3aed);
}
.parse-diff-panel__col:last-child {
  border-right: none;
}

/* P5.1 窄屏回退（< 1024px）：split-view 回退为上下堆叠（spec L4-211 "split-view 窄屏回退"） */
@media (max-width: 1023px) {
  .parse-diff-panel__grid {
    grid-template-columns: 1fr;
    grid-template-rows: 1fr 1fr;
  }
  .parse-diff-panel__col {
    border-right: none;
    border-bottom: 1px solid var(--shuxia-accent, #7c3aed);
  }
  .parse-diff-panel__col:last-child {
    border-bottom: none;
  }
}

.parse-diff-panel__col-title {
  padding: 8px 12px;
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-2, #666);
  border-bottom: 1px solid var(--shuxia-border, #e5e7eb);
  font-family: var(--shuxia-font-mono, "Fira Code", monospace);
}

.parse-diff-panel__col-body {
  flex: 1;
  overflow: auto;
  padding: 12px;
  min-height: 0;
}

.parse-diff-panel__source-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--shuxia-accent, #7c3aed);
  cursor: pointer;
  font-size: 12px;
  margin-bottom: 8px;
  font-family: var(--shuxia-font-mono, "Fira Code", monospace);
}

.parse-diff-panel__source-link:hover {
  text-decoration: underline;
}

/* P5.3 贡献链接：点击跳转到 /subculture-library?source_doc_file={file} */
.parse-diff-panel__contribute-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--shuxia-cta, #f97316);
  cursor: pointer;
  font-size: 12px;
  margin-bottom: 12px;
  padding: 4px 8px;
  background: var(--shuxia-bg-elevated, #fafafa);
  border-radius: 4px;
  border: 1px solid var(--shuxia-border, #e5e7eb);
  transition: background var(--shuxia-transition-fast, 150ms);
}

.parse-diff-panel__contribute-link:hover {
  background: var(--shuxia-bg-hover, #f3f4f6);
  text-decoration: underline;
}

/* P5.2/P5.3 加载与错误状态 */
.parse-diff-panel__loading {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 0;
}

.parse-diff-panel__error {
  display: block;
  text-align: center;
  padding: 16px 0;
  font-size: 12px;
}

.parse-diff-panel__raw {
  margin: 0;
  padding: 8px;
  background: var(--shuxia-bg-elevated, #fafafa);
  border-radius: 4px;
  font-size: 12px;
  font-family: var(--shuxia-font-mono, "Fira Code", monospace);
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 100%;
  overflow: auto;
}

.parse-diff-panel__empty {
  display: block;
  text-align: center;
  padding: 24px 0;
  font-size: 12px;
}

.parse-diff-panel__placeholder {
  font-size: 12px;
  font-style: italic;
}
</style>
