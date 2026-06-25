<template>
  <div class="page">
    <div class="page-head">
      <div class="head-left">
        <h2>亚文化库</h2>
        <n-text depth="3">管理亚文化术语、梗、风格、参考作品和圈层偏好，支持从亚文化包批量导入</n-text>
      </div>
      <n-space>
        <n-button quaternary size="small" @click="openImportPack">
          <template #icon><n-icon :size="16"><PackageOpen /></n-icon></template>
          从亚文化包提取
        </n-button>
        <n-button type="primary" size="small" @click="openCreate">
          <template #icon><n-icon :size="16"><Plus /></n-icon></template>
          新建条目
        </n-button>
      </n-space>
    </div>

    <!-- 加载 -->
    <div v-if="loading" style="display:flex; justify-content:center; padding:40px 0"><n-spin size="small" /></div>

    <!-- 分类 Tab -->
    <n-card v-else segmented size="medium" style="margin-top:20px">
      <n-tabs v-model:value="activeTab" type="segment" animated>
        <n-tab-pane v-for="tab in tabs" :key="tab.key" :name="tab.key" :tab="tab.label">
          <div class="tab-head">
            <n-text depth="3">{{ filteredItems.length }} 个条目</n-text>
          </div>
          <div v-if="filteredItems.length === 0" class="empty-hint">
            <n-text depth="3">暂无条目，点击"新建条目"或"从亚文化包提取"添加</n-text>
          </div>
          <div v-else class="entry-list">
            <div v-for="item in filteredItems" :key="item.id" class="entry-row" @click="openEdit(item)">
              <div class="entry-main">
                <n-text depth="1" class="entry-name">{{ item.name }}</n-text>
                <div v-if="item.content.entries && item.content.entries.length > 0" class="entry-entries">
                  <n-text v-for="(e, ei) in item.content.entries" :key="ei" depth="3" class="entry-line">
                    {{ e.key }}：{{ e.value }}
                  </n-text>
                </div>
              </div>
              <n-space :size="4">
                <n-tag v-for="tag in item.tags" :key="tag" size="tiny" :bordered="false" type="info">{{ tag }}</n-tag>
              </n-space>
              <n-popconfirm @positive-click="onRemove(item.id)">
                <template #trigger>
                  <n-button text size="tiny" type="error" @click.stop>
                    <template #icon><n-icon :size="14"><Trash2 /></n-icon></template>
                  </n-button>
                </template>
                确定删除此条目？此操作不可撤销。
              </n-popconfirm>
            </div>
          </div>
        </n-tab-pane>
      </n-tabs>
    </n-card>

    <!-- 条目编辑器弹窗 -->
    <n-modal v-model:show="editorOpen" preset="card" :title="editorTitle" style="width:640px" :mask-closable="false">
      <n-form label-placement="top" size="small">
        <n-form-item label="类型" required>
          <n-select v-model:value="editorForm.type" :options="typeOptions" />
        </n-form-item>
        <n-form-item label="名称" required>
          <n-input v-model:value="editorForm.name" placeholder="条目名称（最多 32 字符）" :maxlength="32" show-count />
        </n-form-item>
        <n-form-item label="内容条目 (entries)">
          <div v-for="(entry, ei) in editorForm.entries" :key="ei" class="entry-edit-row">
            <n-input-group>
              <n-input v-model:value="entry.key" placeholder="Key" style="width:30%" />
              <n-input v-model:value="entry.value" placeholder="Value" style="width:50%" />
              <n-button size="tiny" quaternary type="error" @click="editorForm.entries.splice(ei, 1)">✕</n-button>
            </n-input-group>
          </div>
          <n-button size="tiny" quaternary @click="editorForm.entries.push({ key: '', value: '' })">+ 添加条目</n-button>
        </n-form-item>
        <n-form-item label="标签 (Tags)">
          <n-dynamic-tags v-model:value="editorForm.tags" />
        </n-form-item>
      </n-form>
      <template #footer>
        <n-space justify="end">
          <n-button size="small" @click="editorOpen = false">取消</n-button>
          <n-button size="small" type="primary" @click="saveItem" :disabled="!editorForm.name.trim() || !editorForm.type" :loading="saving">
            <template #icon><n-icon :size="14"><Save /></n-icon></template>
            保存
          </n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- 从亚文化包提取弹窗 -->
    <n-modal v-model:show="importModalOpen" preset="card" title="从亚文化包提取" style="width:720px" :mask-closable="false">
      <!-- 步骤 1：选包 -->
      <template v-if="importStep === 0">
        <n-text depth="3" style="display:block; margin-bottom:12px">选择要提取的亚文化包：</n-text>
        <div v-if="packagesLoading" style="text-align:center; padding:20px"><n-spin size="small" /></div>
        <n-list v-else hoverable clickable>
          <n-list-item v-for="pkg in availablePackages" :key="pkg.id" @click="selectedPackageId = pkg.id" :class="{ 'selected-pkg': selectedPackageId === pkg.id }">
            <template #prefix>
              <n-icon :size="18" color="var(--shuxia-accent)"><PackageIcon /></n-icon>
            </template>
            <n-thing :title="pkg.name" :description="pkg.description || '无描述'" />
          </n-list-item>
        </n-list>
        <n-empty v-if="!packagesLoading && availablePackages.length === 0" description="无可用亚文化包" size="small" />
      </template>

      <!-- 步骤 2：预览提取结果 -->
      <template v-if="importStep === 1">
        <n-text depth="2" style="display:block; margin-bottom:8px">
          预览提取结果 — <n-text type="info">{{ selectedPkgName }}</n-text>
        </n-text>
        <n-table :single-line="false" size="small">
          <thead>
            <tr>
              <th>分类</th>
              <th>名称</th>
              <th>Tags</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in extractedItems" :key="item.id">
              <td>
                <n-tag size="tiny" :bordered="false" :type="typeTagType(item.type)">{{ typeLabel(item.type) }}</n-tag>
              </td>
              <td><n-text depth="1" style="font-size:12px">{{ item.name }}</n-text></td>
              <td>
                <n-space :size="2">
                  <n-tag v-for="t in item.tags" :key="t" size="tiny" :bordered="false">{{ t }}</n-tag>
                </n-space>
              </td>
            </tr>
          </tbody>
        </n-table>
      </template>

      <template #footer>
        <div class="import-footer">
          <n-space justify="space-between" align="center">
            <n-button v-if="importStep === 1" @click="importStep = 0">返回选包</n-button>
            <n-space>
              <n-button @click="importModalOpen = false">取消</n-button>
              <n-button v-if="importStep === 0" type="primary" :disabled="!selectedPackageId" @click="doExtract" :loading="extracting">
                预览提取结果
              </n-button>
              <n-button v-if="importStep === 1" type="primary" @click="confirmImport" :loading="importing">
                <template #icon><n-icon :size="14"><Check /></n-icon></template>
                确认导入 ({{ extractedItems.length }} 条)
              </n-button>
            </n-space>
          </n-space>
          <n-text v-if="importStep === 0 && !selectedPackageId" depth="3" class="pkg-hint">请先选择亚文化包</n-text>
        </div>
      </template>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { NIcon, useMessage } from 'naive-ui'
import { Plus, Trash2, Save, PackageOpen, Check } from 'lucide-vue-next'
import { Package as PackageIcon } from 'lucide-vue-next'
import {
  listSubcultureItems, createSubcultureItem, updateSubcultureItem, deleteSubcultureItem,
  extractFromPackage, type SubcultureLibraryItem, type SubcultureType,
} from '../../api/subcultureLibrary'
import { listPackages } from '../../api/packages'
import type { Package } from '../../api/packages'

const message = useMessage()

// ── 类型定义 ──
const tabs = [
  { key: 'terminology' as SubcultureType, label: '术语' },
  { key: 'meme' as SubcultureType, label: '梗' },
  { key: 'style' as SubcultureType, label: '风格' },
  { key: 'reference' as SubcultureType, label: '参考作品' },
  { key: 'preference' as SubcultureType, label: '圈层偏好' },
]

const typeOptions = tabs.map(t => ({ label: t.label, value: t.key }))

function typeLabel(t: string): string {
  const found = tabs.find(x => x.key === t)
  return found?.label || t
}

function typeTagType(t: string): 'info' | 'success' | 'warning' | 'error' | 'default' {
  switch (t) {
    case 'terminology': return 'info'
    case 'meme': return 'success'
    case 'style': return 'warning'
    case 'reference': return 'error'
    default: return 'default'
  }
}

const activeTab = ref<SubcultureType>('terminology')

// ── 列表状态 ──
const items = ref<SubcultureLibraryItem[]>([])
const loading = ref(false)

async function loadItems() {
  loading.value = true
  try {
    const { data } = await listSubcultureItems()
    items.value = data.items || []
  } catch { /* */ }
  finally { loading.value = false }
}

onMounted(loadItems)

const filteredItems = computed(() =>
  items.value.filter(i => i.type === activeTab.value)
)

// ── 删除 ──
async function onRemove(id: string) {
  try {
    await deleteSubcultureItem(id)
    items.value = items.value.filter(i => i.id !== id)
    message.success('已删除')
  } catch { /* */ }
}

// ── 编辑弹窗 ──
const editorOpen = ref(false)
const editingId = ref<string | null>(null)
const saving = ref(false)

interface EditorForm {
  type: SubcultureType | null
  name: string
  entries: Array<{ key: string; value: string }>
  tags: string[]
}

const editorForm = reactive<EditorForm>({
  type: null,
  name: '',
  entries: [],
  tags: [],
})

const editorTitle = computed(() => (editingId.value ? '编辑条目' : '新建条目'))

function openCreate() {
  editingId.value = null
  Object.assign(editorForm, { type: activeTab.value as SubcultureType, name: '', entries: [], tags: [] })
  editorOpen.value = true
}

function openEdit(item: SubcultureLibraryItem) {
  editingId.value = item.id
  Object.assign(editorForm, {
    type: item.type,
    name: item.name,
    entries: item.content?.entries?.map(e => ({ key: e.key, value: e.value })) || [],
    tags: [...item.tags],
  })
  editorOpen.value = true
}

async function saveItem() {
  if (!editorForm.type || !editorForm.name.trim()) return
  saving.value = true
  try {
    const payload = {
      type: editorForm.type,
      name: editorForm.name.trim(),
      content: { entries: editorForm.entries.filter(e => e.key.trim() || e.value.trim()) },
      tags: editorForm.tags,
    }
    if (editingId.value) {
      const { data } = await updateSubcultureItem(editingId.value, payload)
      const idx = items.value.findIndex(i => i.id === data.id)
      if (idx !== -1) items.value[idx] = data
      message.success('已更新')
    } else {
      const { data } = await createSubcultureItem(payload)
      items.value.unshift(data)
      message.success('已创建')
    }
    editorOpen.value = false
  } catch { /* */ }
  finally { saving.value = false }
}

// ── 从包提取 ──
const importModalOpen = ref(false)
const importStep = ref(0)
const selectedPackageId = ref<string | null>(null)
const extracting = ref(false)
const importing = ref(false)
const packagesLoading = ref(false)
const availablePackages = ref<Package[]>([])
const extractedItems = ref<SubcultureLibraryItem[]>([])

const selectedPkgName = computed(() => {
  const pkg: { name: string } | undefined = availablePackages.value.find((p: typeof availablePackages.value[number]) => p.id === selectedPackageId.value)
  return pkg?.name || ''
})

async function loadPackagesForImport() {
  packagesLoading.value = true
  try {
    const { data } = await listPackages()
    availablePackages.value = (data.packages || [])
  } catch { /* */ }
  finally { packagesLoading.value = false }
}

function openImportPack() {
  importStep.value = 0
  selectedPackageId.value = null
  extractedItems.value = []
  importModalOpen.value = true
  loadPackagesForImport()
}

async function doExtract() {
  if (!selectedPackageId.value) return
  extracting.value = true
  try {
    const { data } = await extractFromPackage({ package_id: selectedPackageId.value })
    extractedItems.value = data.items || []
    importStep.value = 1
    message.success(`提取到 ${extractedItems.value.length} 个条目`)
  } catch { /* */ }
  finally { extracting.value = false }
}

async function confirmImport() {
  if (extractedItems.value.length === 0) return
  importing.value = true
  try {
    // 提取结果已由后端入库，重新加载列表
    await loadItems()
    message.success(`成功导入 ${extractedItems.value.length} 个条目`)
  } catch { /* */ }
  finally {
    importing.value = false
    importModalOpen.value = false
  }
}
</script>

<style scoped>
.page { padding: var(--shuxia-space-xl); max-width: 960px; margin: 0 auto; }
.page-head {
  display: flex; align-items: flex-end; justify-content: space-between;
  margin-bottom: 4px;
}
.head-left h2 { margin: 0 0 4px; font-family: var(--shuxia-font-heading); font-size: 24px; }
.tab-head { display: flex; align-items: center; justify-content: space-between; margin: var(--shuxia-space-sm) 0 var(--shuxia-space-md); }
.empty-hint { display: flex; justify-content: center; padding: 32px 0; }

/* ── 条目列表 ── */
.entry-list { display: flex; flex-direction: column; gap: 6px; }
.entry-row {
  display: flex; align-items: center; gap: 12px;
  padding: 8px 12px;
  background: var(--shuxia-bg-elevated);
  border-radius: var(--shuxia-radius-sm);
  border: 1px solid var(--shuxia-border);
  cursor: pointer;
  transition: background var(--shuxia-transition-fast);
}
.entry-row:hover { background: var(--shuxia-bg-hover); }
.entry-main { flex: 1; min-width: 0; }
.entry-name { font-weight: 500; font-size: 13px; display: block; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.entry-entries { margin-top: 2px; }
.entry-line { font-size: 12px; display: block; max-height: 1.5em; overflow: hidden; }

/* ── 编辑器 ── */
.entry-edit-row { margin-bottom: 6px; }

/* ── 选包高亮 ── */
:deep(.selected-pkg) { background: var(--shuxia-accent-soft); }

/* F06 — 禁用按钮下方提示 */
.import-footer { display: flex; flex-direction: column; gap: var(--shuxia-space-xs); }
.pkg-hint { font-size: 12px; display: block; }
</style>
