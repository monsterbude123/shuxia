<script setup lang="ts">
import { ref, computed, onMounted, h } from 'vue'
import { useRoute } from 'vue-router'
import {
  NDataTable, NButton, NTag, NDrawer, NDrawerContent, NForm, NFormItem,
  NInput, NSelect, NSpace, NIcon, NTooltip, NPopconfirm, useMessage,
} from 'naive-ui'
import { Lock, Search } from 'lucide-vue-next'
import {
  listConcepts, searchConcepts, createConcept, updateConcept, deleteConcept,
  type ConceptData, type CreateConceptPayload, type UpdateConceptPayload,
} from '../api/concepts'
import type { DataTableColumn } from 'naive-ui'

const route = useRoute()
const message = useMessage()
const packageId = route.params.id as string

const concepts = ref<[string, ConceptData][]>([])
const loading = ref(false)
const searchQuery = ref('')

// 筛选
const filterProvenance = ref<string | null>(null)
const filterCategory = ref<string | null>(null)

const provenanceOptions = [
  { label: '作者种子', value: 'author_seed' },
  { label: '世界观推导', value: 'worldbuilding' },
  { label: '宪法公理', value: 'constitutional' },
  { label: '实验', value: 'experimental_' },
]
const categoryOptions = [
  { label: '角色', value: 'character' },
  { label: '世界观', value: 'worldbuilding' },
  { label: '法则', value: 'principle' },
  { label: '技法', value: 'technique' },
  { label: '装备', value: 'equipment' },
  { label: '情节道具', value: 'plot_item' },
]

// 抽屉状态
const showDrawer = ref(false)
const isEditing = ref(false)
const editingName = ref('')
const formData = ref({
  provenance: 'worldbuilding' as string,
  category: 'worldbuilding' as string,
  canonical: '',
  defined_in: '',
  keywords: '',
  deprecated_aliases: '',
  related: '',
})
const saving = ref(false)
const isAuthorSeed = computed(() => formData.value.provenance === 'author_seed' && isEditing.value)

const filteredConcepts = computed(() => {
  let list = concepts.value
  if (filterProvenance.value) {
    if (filterProvenance.value === 'experimental_') {
      list = list.filter(([, c]) => c.provenance.startsWith('experimental_'))
    } else {
      list = list.filter(([, c]) => c.provenance === filterProvenance.value)
    }
  }
  if (filterCategory.value) {
    list = list.filter(([, c]) => c.category === filterCategory.value)
  }
  return list
})

const columns: DataTableColumn<[string, ConceptData]>[] = [
  {
    title: '名称',
    key: 'name',
    width: 160,
    ellipsis: true,
    render(row) {
      const [name, entry] = row
      const nodes = [h('span', null, name)]
      if (entry.provenance === 'author_seed') {
        nodes.push(
          h(NTooltip, null, {
            trigger: () => h(NIcon, { size: 14, style: { marginLeft: '4px', color: '#F59E0B' } }, () => h(Lock)),
            default: () => '作者种子 — 不可修改 canonical/defined_in',
          }),
        )
      }
      return h('span', null, nodes)
    },
  },
  {
    title: '来源',
    key: 'provenance',
    width: 100,
    render(row) {
      const p = row[1].provenance
      const map: Record<string, string> = {
        author_seed: '作者种子',
        worldbuilding: '世界观',
        constitutional: '宪法',
      }
      const label = map[p] || (p.startsWith('experimental_') ? `实验 ${p.slice(13)}` : p)
      return h(NTag, { size: 'small', bordered: false }, () => label)
    },
  },
  {
    title: '分类',
    key: 'category',
    width: 90,
    render(row) {
      const map: Record<string, string> = {
        character: '角色', worldbuilding: '世界观', principle: '法则',
        technique: '技法', equipment: '装备', plot_item: '情节道具',
      }
      return h(NTag, { size: 'small', type: 'info', bordered: false }, () => map[row[1].category] || row[1].category)
    },
  },
  { title: '规范定义', key: 'canonical', ellipsis: true, render: (row) => row[1].canonical },
  { title: '定义来源', key: 'defined_in', width: 120, ellipsis: true, render: (row) => row[1].defined_in },
  {
    title: '操作',
    key: 'actions',
    width: 140,
    render(row) {
      const [name] = row
      return h(NSpace, null, () => [
        h(NButton, { size: 'tiny', onClick: () => openEdit(name) }, () => '编辑'),
        h(NPopconfirm, { onPositiveClick: () => handleDelete(name) }, {
          trigger: () => h(NButton, { size: 'tiny', type: 'error', secondary: true }, () => '删除'),
          default: () => `确定删除概念 "${name}"？`,
        }),
      ])
    },
  },
]

function parseTags(raw: string): string[] {
  return raw
    .split(/[,，\n]/)
    .map((s) => s.trim())
    .filter(Boolean)
}

function tagsToString(tags: string[]): string {
  return (tags || []).join(', ')
}

function openCreate() {
  isEditing.value = false
  editingName.value = ''
  formData.value = {
    provenance: 'worldbuilding',
    category: 'worldbuilding',
    canonical: '',
    defined_in: '',
    keywords: '',
    deprecated_aliases: '',
    related: '',
  }
  showDrawer.value = true
}

function openEdit(name: string) {
  const entry = concepts.value.find(([n]) => n === name)?.[1]
  if (!entry) return
  isEditing.value = true
  editingName.value = name
  formData.value = {
    provenance: entry.provenance,
    category: entry.category,
    canonical: entry.canonical,
    defined_in: entry.defined_in,
    keywords: tagsToString(entry.keywords),
    deprecated_aliases: tagsToString(entry.deprecated_aliases),
    related: tagsToString(entry.related),
  }
  showDrawer.value = true
}

async function handleSave() {
  saving.value = true
  try {
    const keywords = parseTags(formData.value.keywords)
    const deprecated_aliases = parseTags(formData.value.deprecated_aliases)
    const related = parseTags(formData.value.related)

    if (isEditing.value) {
      const payload: UpdateConceptPayload = {
        provenance: formData.value.provenance,
        category: formData.value.category,
        keywords,
        deprecated_aliases,
        related,
      }
      // author_seed 不传 canonical/defined_in
      const entry = concepts.value.find(([n]) => n === editingName.value)?.[1]
      if (entry?.provenance !== 'author_seed') {
        payload.canonical = formData.value.canonical
        payload.defined_in = formData.value.defined_in
      }
      await updateConcept(packageId, editingName.value, payload)
      message.success('概念已更新')
    } else {
      if (!formData.value.canonical || !formData.value.defined_in) {
        message.warning('规范定义和定义来源为必填项')
        return
      }
      const payload: CreateConceptPayload = {
        name: editingName.value || formData.value.canonical.slice(0, 20),
        provenance: formData.value.provenance,
        category: formData.value.category,
        canonical: formData.value.canonical,
        defined_in: formData.value.defined_in,
        keywords,
        deprecated_aliases,
        related,
      }
      // 如果名称未填，用 canonical 前20字
      if (!payload.name) {
        payload.name = formData.value.canonical.slice(0, 20).replace(/[，。！？、\s]/g, '')
      }
      await createConcept(packageId, payload)
      message.success('概念已创建')
    }
    showDrawer.value = false
    await loadConcepts()
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

async function handleDelete(name: string) {
  try {
    await deleteConcept(packageId, name)
    message.success('概念已删除')
    await loadConcepts()
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || '删除失败')
  }
}

async function handleSearch() {
  if (!searchQuery.value.trim()) {
    await loadConcepts()
    return
  }
  loading.value = true
  try {
    const res = await searchConcepts(packageId, searchQuery.value.trim())
    const data = res.data.concepts || {}
    concepts.value = Object.entries(data)
  } catch {
    // 错误已由拦截器上报
  } finally {
    loading.value = false
  }
}

async function loadConcepts() {
  loading.value = true
  try {
    const res = await listConcepts(packageId)
    const data = res.data.concepts || {}
    concepts.value = Object.entries(data)
  } catch {
    concepts.value = []
  } finally {
    loading.value = false
  }
}

onMounted(loadConcepts)
</script>

<template>
  <div class="concept-view">
    <div class="toolbar">
      <NSpace>
        <NInput
          v-model:value="searchQuery"
          placeholder="搜索概念..."
          clearable
          style="width: 220px"
          @keyup.enter="handleSearch"
        >
          <template #suffix>
            <NIcon :component="Search" @click="handleSearch" style="cursor: pointer" />
          </template>
        </NInput>
        <NSelect
          v-model:value="filterProvenance"
          placeholder="来源筛选"
          :options="provenanceOptions"
          clearable
          style="width: 130px"
        />
        <NSelect
          v-model:value="filterCategory"
          placeholder="分类筛选"
          :options="categoryOptions"
          clearable
          style="width: 120px"
        />
      </NSpace>
      <NButton type="primary" @click="openCreate">+ 新建概念</NButton>
    </div>

    <NDataTable
      :columns="columns"
      :data="filteredConcepts"
      :row-key="(row: [string, ConceptData]) => row[0]"
      :loading="loading"
      :single-line="false"
      size="small"
      max-height="500"
    />

    <NDrawer v-model:show="showDrawer" :width="480" placement="right">
      <NDrawerContent :title="isEditing ? `编辑概念: ${editingName}` : '新建概念'" closable>
        <NForm label-placement="top">
          <NFormItem v-if="!isEditing" label="概念名称" required>
            <NInput v-model:value="editingName" placeholder="唯一概念名，如 严峰、灵子" />
          </NFormItem>

          <NFormItem label="来源 (provenance)" required>
            <NSelect
              v-model:value="formData.provenance"
              :options="provenanceOptions"
            />
          </NFormItem>

          <NFormItem label="分类 (category)" required>
            <NSelect
              v-model:value="formData.category"
              :options="categoryOptions"
            />
          </NFormItem>

          <NFormItem label="规范定义 (canonical)" required>
            <NInput
              v-model:value="formData.canonical"
              type="textarea"
              :autosize="{ minRows: 2, maxRows: 4 }"
              placeholder="一句话规范定义"
              :disabled="isAuthorSeed"
            />
            <template v-if="isAuthorSeed" #feedback>
              <span style="color: #F59E0B">🔒 author_seed 类型不可修改规范定义</span>
            </template>
          </NFormItem>

          <NFormItem label="定义来源 (defined_in)" required>
            <NInput
              v-model:value="formData.defined_in"
              placeholder="docs/xxx.md"
              :disabled="isAuthorSeed"
            />
            <template v-if="isAuthorSeed" #feedback>
              <span style="color: #F59E0B">🔒 author_seed 类型不可修改定义来源</span>
            </template>
          </NFormItem>

          <NFormItem label="关键词 (keywords)">
            <NInput
              v-model:value="formData.keywords"
              type="textarea"
              :autosize="{ minRows: 1, maxRows: 3 }"
              placeholder="逗号分隔，如 灵能,L能量,灵力"
            />
          </NFormItem>

          <NFormItem label="废弃别名 (deprecated_aliases)">
            <NInput
              v-model:value="formData.deprecated_aliases"
              type="textarea"
              :autosize="{ minRows: 1, maxRows: 3 }"
              placeholder="逗号分隔，如 灵压,灵力值"
            />
          </NFormItem>

          <NFormItem label="关联概念 (related)">
            <NInput
              v-model:value="formData.related"
              type="textarea"
              :autosize="{ minRows: 1, maxRows: 3 }"
              placeholder="逗号分隔，如 严峰,万象宗,清洗司"
            />
          </NFormItem>
        </NForm>

        <template #footer>
          <NSpace justify="end">
            <NButton @click="showDrawer = false">取消</NButton>
            <NButton type="primary" :loading="saving" @click="handleSave">保存</NButton>
          </NSpace>
        </template>
      </NDrawerContent>
    </NDrawer>
  </div>
</template>

<style scoped>
.concept-view {
  padding: 0;
}
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
</style>
