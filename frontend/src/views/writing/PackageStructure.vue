<template>
  <div class="pkg-root">
    <div class="pkg-head">
      <h2>亚文化包浏览器</h2>
      <n-text depth="3">浏览已导入的亚文化包文档、宪法与文风约定</n-text>
    </div>

    <!-- Package Selector -->
    <n-card size="medium" class="pkg-select-card">
      <template #header>
        <n-space align="center" :size="8">
          <n-icon :size="18" color="var(--shuxia-accent)"><PackageIcon /></n-icon>
          <span class="pkg-card-title">选择亚文化包</span>
        </n-space>
      </template>
      <n-space align="center">
        <n-select v-model:value="selectedId" :options="pkgOptions" placeholder="选择一个亚文化包" style="width: 340px" filterable @update:value="loadStructure" />
        <n-button size="small" :type="editMode ? 'primary' : 'default'" @click="editMode = !editMode" :disabled="!selectedId" style="margin-right:6px">✎ 编辑</n-button>
        <n-button tertiary @click="loadStructure" :loading="loading" :disabled="!selectedId">
          <template #icon><n-icon :size="16"><EyeIcon /></n-icon></template>
          查看结构
        </n-button>
      </n-space>
      <n-empty v-if="!packages.length && !loading" description="暂无已导入的亚文化包" size="small" style="margin-top:16px">
        <template #extra>
          <n-button type="primary" @click="router.push('/import')" size="small">导入亚文化包</n-button>
        </template>
      </n-empty>
    </n-card>

    <div v-if="loading" class="pkg-loading"><n-skeleton text :repeat="5" /></div>

    <!-- Package Info -->
    <n-card v-if="pkgInfo && !loading" size="medium" class="pkg-info-card">
      <template #header>
        <n-space align="center" :size="10">
          <n-icon :size="18" color="var(--shuxia-accent)"><BookIcon /></n-icon>
          <span class="pkg-card-title">{{ pkgInfo.name }}</span>
          <n-tag size="small" type="info" :bordered="false" round>v{{ pkgInfo.version }}</n-tag>
          <n-text depth="3" style="font-size:12px;margin-left:8px">{{ docCount }} 篇文档 · {{ categories.length }} 个分类</n-text>
        </n-space>
      </template>
      <n-space :size="6" v-if="pkgInfo.compatible_genres?.length">
        <n-tag v-for="g in pkgInfo.compatible_genres" :key="g" type="success" size="small" :bordered="false" round>{{ g }}</n-tag>
      </n-space>
    </n-card>

    <!-- Category sections -->
    <div v-for="cat in categories" :key="cat.key" class="pkg-cat-section">
      <n-card size="small" class="pkg-cat-card">
        <template #header>
          <n-space align="center" :size="6">
            <span class="pkg-cat-emoji">{{ catEmoji(cat.key) }}</span>
            <n-tag type="primary" size="small" :bordered="false" round>{{ cat.label }}</n-tag>
            <n-text depth="3" style="font-size:11px">{{ cat.documents?.length || 0 }} 篇</n-text>
          </n-space>
        </template>
        <n-collapse>
          <n-collapse-item v-for="doc in cat.documents" :key="doc.file" :title="doc.title || doc.file">
            <template #header-extra>
              <n-space :size="6">
                <n-button v-if="editMode" text size="tiny" type="warning" @click.stop="startEditDoc(doc)">编辑</n-button>
                <n-tag v-if="hasTaboo(doc)" size="tiny" type="error" :bordered="false" round>含禁忌</n-tag>
              </n-space>
            </template>
            <n-space vertical :size="10">
              <n-text v-if="doc.description" depth="2" style="font-size:13px">{{ doc.description }}</n-text>
              <n-divider v-if="doc.description" style="margin:4px 0" />
              <div v-if="!editMode || editingDoc !== doc.file">
              <pre class="pkg-doc-preview">{{ doc.content_preview || '(无内容预览)' }}</pre>
            </div>
            <div v-else>
              <n-input v-model:value="editContent" type="textarea" :autosize="{minRows:4,maxRows:20}" size="small" style="margin-bottom:8px" />
              <n-select v-model:value="editCategory" :options="catEditOptions" size="small" placeholder="分类" style="width:140px;margin-bottom:8px" />
              <n-space :size="6">
                <n-button size="tiny" type="primary" @click="saveDoc(doc)">保存</n-button>
                <n-button size="tiny" @click="editingDoc = null">取消</n-button>
              </n-space>
            </div>
            </n-space>
          </n-collapse-item>
        </n-collapse>
      </n-card>
    </div>

    <!-- Query chains -->
    <n-card v-if="queryChains.length > 0" size="medium" class="pkg-chains-card">
      <template #header>
        <n-space align="center" :size="8">
          <n-icon :size="18" color="var(--shuxia-warning)"><Link2Icon /></n-icon>
          <span class="pkg-card-title">查询链</span>
        </n-space>
      </template>
      <n-space vertical :size="10">
        <n-card v-for="(qc, i) in queryChains" :key="i" size="small" class="pkg-chain-item">
          <template #header>
            <n-space align="center" :size="6">
              <n-text strong style="font-size:13px">Q:</n-text>
              <n-text style="font-size:13px">{{ qc.question }}</n-text>
            </n-space>
          </template>
          <n-space :size="6">
            <n-tag v-for="(f, fi) in qc.chain" :key="fi" type="info" size="tiny" :bordered="false" round>{{ f }}</n-tag>
          </n-space>
        </n-card>
      </n-space>
    </n-card>

    <n-alert v-if="errorMsg" type="error" :title="errorMsg" closable @close="errorMsg=''" style="margin-top:16px" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Package, Eye, BookOpen, Link2 } from 'lucide-vue-next'
import api from '../../api/client'

const router = useRouter()
const PackageIcon = Package
const EyeIcon = Eye
const BookIcon = BookOpen
const Link2Icon = Link2

const selectedId = ref<string | null>(null)
const loading = ref(false)
const errorMsg = ref('')
const pkgInfo = ref<any>(null)
const categories = ref<any[]>([])
const docCount = ref(0)
const queryChains = ref<any[]>([])
const packages = ref<any[]>([])

const TABOO_KEYWORDS = ['不允许', '禁止', '严禁', '绝不允许', '禁忌', '禁用', '不可', '不得']

const pkgOptions = computed(() =>
  packages.value.map((p: any) => ({
    label: `${p.name} @ v${p.version}`,
    value: p.id,
  }))
)

function catEmoji(key: string): string {
  const map: Record<string, string> = {
    meta: '📋', constitution: '⚖️', style: '🎨', culture: '🏛',
    character: '👤', cast: '👥', plot: '📖', world: '🌍',
    tech: '🔧', physics: '⚛️', faction: '🏴', history: '📜',
  }
  return map[key] || '📄'
}

function hasTaboo(doc: any): boolean {
  const text = doc.content_preview || ''
  return TABOO_KEYWORDS.some(k => text.includes(k))
}

async function loadPackages() {
  try {
    const res = await api.get('/packages')
    packages.value = res.data.packages || []
  } catch { /* silent */ }
}

async function loadStructure() {
  if (!selectedId.value) return
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await api.get(`/packages/${selectedId.value}/structure`)
    const data = res.data
    pkgInfo.value = data.package
    categories.value = data.categories
    docCount.value = data.doc_count || 0
    queryChains.value = data.query_chains || []
  } catch (e: any) {
    errorMsg.value = String(e?.response?.data?.detail || e)
  } finally {
    loading.value = false
  }
}

const editMode = ref(false)
const editingDoc = ref<string | null>(null)
const editContent = ref('')
const editCategory = ref('')
const catEditOptions = [
  { label: "核心物理法则", value: "physics" }, { label: "势力与宗门", value: "faction" },
  { label: "经济体系", value: "economy" }, { label: "文风规范", value: "style" },
  { label: "角色设定", value: "character" }, { label: "世界观", value: "world" },
]

function startEditDoc(doc: any) {
  editingDoc.value = doc.file
  editContent.value = doc.content_preview || ''
  editCategory.value = doc.category || ''
}

async function saveDoc(doc: any) {
  if (!selectedId.value) return
  try {
    await api.patch("/packages/" + selectedId.value + "/docs/" + encodeURIComponent(doc.file), {
      content: editContent.value,
      category: editCategory.value || undefined,
    })
    doc.content_preview = editContent.value
    doc.category = editCategory.value || doc.category
    editingDoc.value = null
  } catch (e: any) {
    errorMsg.value = String(e?.response?.data?.detail || "保存失败")
  }
}

onMounted(loadPackages)
</script>

<style scoped>
.pkg-root { padding: var(--shuxia-space-xl); max-width: 960px; margin: 0 auto; }
.pkg-head { margin-bottom: 20px; }
.pkg-head h2 { margin: 0 0 4px; font-size: 24px; font-weight: 700; }
.pkg-card-title { font-weight: 600; font-size: 14px; }

.pkg-card-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 10px; }
.pkg-item { transition: all 0.15s; }
.pkg-item:hover { border-color: var(--shuxia-accent-border); }
.pkg-active { border-color: var(--shuxia-accent) !important; background: var(--shuxia-accent-soft) !important; }
.pkg-item-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px; }
.pkg-item-name { font-size: 14px; font-weight: 600; }
.pkg-item-actions { display: flex; gap: 4px; padding-top: 8px; margin-top: 6px; border-top: 1px solid var(--shuxia-divider); }

.pkg-select-card { border: 1px solid var(--shuxia-border); margin-bottom: 20px; }
.pkg-info-card { border: 1px solid var(--shuxia-accent-border); margin-bottom: 20px; }
.pkg-loading { padding: 20px 0; }

.pkg-cat-section { margin-bottom: 14px; animation: fade-up 0.35s ease both; }
.pkg-cat-card { border: 1px solid var(--shuxia-border); transition: box-shadow var(--shuxia-transition-fast); }
.pkg-cat-card:hover { box-shadow: var(--shuxia-shadow-sm); }
.pkg-cat-emoji { font-size: 16px; }

.pkg-doc-preview {
  white-space: pre-wrap; font-size: 12px; line-height: 1.6;
  color: var(--shuxia-text-secondary); max-height: 240px; overflow-y: auto;
  background: var(--shuxia-bg-elevated); padding: 12px; border-radius: var(--shuxia-radius-sm);
  font-family: var(--shuxia-font-mono);
}

.pkg-chains-card { border: 1px solid var(--shuxia-warning-border); margin-top: 8px; }
.pkg-chain-item { border: 1px solid var(--shuxia-border); }

@keyframes fade-up {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>