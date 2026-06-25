<template>
  <div class="page">
    <n-space vertical :size="24">
      <div class="page-header">
        <n-button text @click="router.push('/')">
          <template #icon><n-icon :size="16"><ArrowLeft /></n-icon></template>
          返回首页
        </n-button>
        <div class="page-head-content">
          <h2 style="margin:0">书目管理</h2>
          <n-text depth="3">管理所有小说项目，一键启动写作管线</n-text>
        </div>
      </div>

      <!-- 新建入口 -->
      <n-card size="medium" segmented :bordered="false" class="create-section">
        <template #header>
          <n-space align="center" :size="8">
            <span style="font-weight:600">创建新作品</span>
          </n-space>
        </template>
        <n-space align="center" justify="center" style="padding:8px 0">
          <n-button type="primary" size="medium" round @click="openCreateModal">
            <template #icon><n-icon :size="16"><Plus /></n-icon></template>
            新建小说
          </n-button>
        </n-space>
      </n-card>

      <!-- 创建 modal -->
      <n-modal v-model:show="showCreateModal" title="新建小说" preset="card" style="max-width:520px" :mask-closable="false">
        <n-space vertical :size="16">
          <n-input v-model:value="createForm.title" placeholder="小说标题（必填）" size="medium" />
          <n-select
            v-model:value="createForm.packageId"
            :options="pkgSelectOptions"
            placeholder="选择亚文化包..."
            :loading="pkgSelectLoading"
            filterable
            clearable
            @update:value="onPkgSelect"
          />
          <div v-if="previewLoading" style="text-align:center;padding:12px"><n-spin size="small" /></div>
          <div v-else-if="previewData" class="preview-block">
            <n-text depth="3" style="font-size:12px;font-weight:600">映射预览</n-text>
            <n-space :size="6" wrap style="margin-top:6px">
              <n-tag size="tiny" :bordered="false" type="warning">禁忌 {{ previewData.preview.taboo_count }}</n-tag>
              <n-tag size="tiny" :bordered="false" type="info">伏笔 {{ previewData.preview.foreshadow_count }}</n-tag>
              <n-tag size="tiny" :bordered="false" type="success">角色 {{ previewData.preview.character_count }}</n-tag>
              <n-tag v-for="(v, k) in previewData.preview.dimensions" :key="k" size="tiny" :bordered="false" type="default">{{ k }} {{ v }}</n-tag>
            </n-space>
            <div v-if="previewData.preview.style_keys.length" style="margin-top:6px">
              <n-text depth="3" style="font-size:11px">风格键: </n-text>
              <n-tag v-for="sk in previewData.preview.style_keys" :key="sk" size="tiny" :bordered="false" type="default" style="margin-right:4px">{{ sk }}</n-tag>
            </div>
            <div v-if="previewData.preview.characters.length" style="margin-top:6px">
              <n-text depth="3" style="font-size:11px">角色: </n-text>
              <n-tag v-for="c in previewData.preview.characters.slice(0, 8)" :key="c.name" size="tiny" :bordered="false" type="info" style="margin-right:4px">{{ c.name }}</n-tag>
              <n-text v-if="previewData.preview.characters.length > 8" depth="3" style="font-size:11px">+{{ previewData.preview.characters.length - 8 }}</n-text>
            </div>
          </div>
        </n-space>
        <template #footer>
          <n-space justify="end">
            <n-button @click="showCreateModal = false">取消</n-button>
            <n-button type="primary" :loading="creating" :disabled="!canCreate" @click="handleCreateNovel">确认创建</n-button>
          </n-space>
        </template>
      </n-modal>

      <!-- 列表 -->
      <n-card segmented :bordered="false">
        <template #header>
          <n-space align="center" justify="space-between" style="width:100%">
            <n-space align="center" :size="10">
              <span style="font-weight:600;font-size:15px">Novel 列表</span>
              <n-tag size="small" :bordered="false" type="info">{{ filteredData.length }}</n-tag>
            </n-space>
            <n-space :size="8">
              <n-select
                v-model:value="statusFilter"
                :options="statusFilterOpts"
                size="small"
                placeholder="全部状态"
                clearable
                style="width:110px"
              />
              <n-select
                v-model:value="sortBy"
                :options="sortOpts"
                size="small"
                style="width:100px"
              />
              <n-input v-model:value="searchQuery" placeholder="搜索..." clearable size="small" style="width:140px" />
              <n-button @click="store.fetchNovels()" :loading="store.novelsLoading" size="small" secondary>刷新</n-button>
            </n-space>
          </n-space>
        </template>

        <!-- 骨架 -->
        <div v-if="store.novelsLoading && store.novels.length === 0" class="novels-skeleton">
          <n-skeleton v-for="i in 4" :key="i" text :repeat="4" class="skeleton-card" />
        </div>

        <!-- 空态 -->
        <div v-else-if="!store.novelsLoading && filteredData.length === 0" class="empty-block">
          <span class="empty-icon">—</span>
          <h4 class="empty-title">{{ searchQuery || statusFilter ? '未找到匹配作品' : '还没有作品' }}</h4>
          <p class="empty-desc">{{ searchQuery || statusFilter ? '试试调整筛选条件' : '在上方创建你的第一部小说' }}</p>
          <n-button v-if="!searchQuery && !statusFilter" type="primary" @click="openCreateModal">创建第一部 Novel</n-button>
        </div>

        <!-- 列表 -->
        <div v-else class="novels-grid">
          <div
            v-for="(novel, idx) in filteredData"
            :key="novel.id"
            class="novel-card"
            :style="{ animationDelay: idx * 0.04 + 's' }"
          >
            <div class="nc-main" @click="router.push('/writing/chapter/' + novel.id)">
              <div class="nc-head">
                <div class="nc-title-row">
                  <span class="nc-dot" :class="'dot-' + novel.status" />
                  <span class="nc-title">{{ novel.title }}</span>
                </div>
                <n-tag :type="statusType(novel.status)" size="tiny" :bordered="false" round>
                  {{ statusLabel(novel.status) }}
                </n-tag>
              </div>

              <div class="nc-progress">
                <n-progress
                  type="line" :percentage="chapterPercent(novel)" :height="5"
                  :border-radius="3" :show-indicator="false"
                  :color="novel.status === 'completed' ? '#10B981' : undefined"
                  processing
                />
              </div>

              <div class="nc-meta">
                <div class="nc-meta-item"><span class="nc-meta-val">{{ novel.chapter_count || 0 }}</span><span class="nc-meta-label">章节</span></div>
                <div class="nc-meta-item"><span class="nc-meta-val">{{ fmtWords(novel.total_words || 0) }}</span><span class="nc-meta-label">字数</span></div>
                <div class="nc-meta-item"><span class="nc-meta-val">{{ fmtDate(novel.updated_at) }}</span><span class="nc-meta-label">更新</span></div>
              </div>
            </div>

            <div class="nc-actions" @click.stop>
              <n-button size="tiny" @click="router.push('/writing/design/' + novel.id)">剧情</n-button>
              <n-button size="tiny" type="primary" @click="router.push('/writing/chapter/' + novel.id)">写作</n-button>
              <n-button size="tiny" secondary @click="router.push('/writing/pipeline?novel=' + novel.id)">管线</n-button>
              <div style="flex:1" />
              <n-popconfirm @positive-click="handleDelete(novel.id)" :negative-text="'取消'" :positive-text="'确认删除'">
                <template #trigger>
                  <n-button size="tiny" type="error" quaternary>删除</n-button>
                </template>
                确定删除「{{ novel.title }}」吗？将同时删除所有章节和剧情设计。
              </n-popconfirm>
            </div>
          </div>
        </div>
      </n-card>
    </n-space>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from "vue"
import { useRouter } from "vue-router"
import {
  NButton, NTag, NSpace, NInput, NText,
  NIcon, NCard, NProgress, NSkeleton,
  NSelect, NPopconfirm, NModal, NSpin,
} from "naive-ui"
import { Plus, ArrowLeft } from "lucide-vue-next"
import { useWritingStore } from "../../stores/writing"
import * as writingApi from "../../api/writing"
import api from "../../api/client"

const store = useWritingStore()
const router = useRouter()

const searchQuery = ref("")
const statusFilter = ref<string | null>(null)
const sortBy = ref("updated")

const statusFilterOpts = [
  { label: "草稿", value: "draft" },
  { label: "规划中", value: "planning" },
  { label: "设计中", value: "designing" },
  { label: "写作中", value: "writing" },
  { label: "已完成", value: "completed" },
  { label: "已暂停", value: "paused" },
]

const sortOpts = [
  { label: "最近更新", value: "updated" },
  { label: "标题 A-Z", value: "title" },
  { label: "进度 ↑", value: "progress" },
]

const filteredData = computed(() => {
  let list = store.novels
  const q = searchQuery.value.toLowerCase()
  if (q) list = list.filter((n: any) => n.title?.toLowerCase().includes(q))
  if (statusFilter.value) list = list.filter((n: any) => n.status === statusFilter.value)

  const sorted = [...list]
  if (sortBy.value === "title") sorted.sort((a: any, b: any) => (a.title || "").localeCompare(b.title || ""))
  else if (sortBy.value === "progress") sorted.sort((a: any, b: any) => chapterPercent(b) - chapterPercent(a))
  else sorted.sort((a: any, b: any) => new Date(b.updated_at || 0).getTime() - new Date(a.updated_at || 0).getTime())
  return sorted
})

// ── 创建 modal ──
const showCreateModal = ref(false)
const creating = ref(false)
const createForm = reactive({ title: "", packageId: "" })
const pkgSelectLoading = ref(false)
const pkgSelectOptions = ref<{ label: string; value: string }[]>([])
const previewLoading = ref(false)
const previewData = ref<any>(null)

const canCreate = computed(() => createForm.title.trim() && createForm.packageId)

async function openCreateModal() {
  showCreateModal.value = true
  createForm.title = ""
  createForm.packageId = ""
  previewData.value = null
  pkgSelectLoading.value = true
  try {
    const res = await api.get("/packages", { params: { sort: "import_time" } })
    const pkgs = res.data.packages || []
    pkgSelectOptions.value = pkgs.map((p: any) => ({
      label: `${p.name} @ v${p.version}`,
      value: p.id,
    }))
  } catch { /* silent */ }
  finally { pkgSelectLoading.value = false }
}

async function onPkgSelect(pkgId: string | null) {
  previewData.value = null
  if (!pkgId) return
  previewLoading.value = true
  try {
    const res = await api.get(`/packages/${pkgId}/preview`)
    previewData.value = res.data
  } catch { /* silent */ }
  finally { previewLoading.value = false }
}

async function handleCreateNovel() {
  if (!canCreate.value) return
  creating.value = true
  try {
    const res = await store.createNovel({
      title: createForm.title.trim(),
      package_id: createForm.packageId,
    })
    const novelId = res?.novel_id || res?.id
    showCreateModal.value = false
    if (novelId) router.push("/writing/design/" + novelId)
    await store.fetchNovels()
  } catch (e: any) {
    console.warn("[NovelManage] create failed:", e)
  } finally {
    creating.value = false
  }
}

async function handleDelete(novelId: string) {
  try {
    await writingApi.deleteNovel(novelId)
    await store.fetchNovels()
  } catch (e: any) {
    console.warn("[NovelManage] delete failed:", e)
  }
}

function fmtWords(n: number): string {
  if (!n) return "0"
  if (n >= 10000) return (n / 10000).toFixed(1) + "w"
  if (n >= 1000) return (n / 1000).toFixed(1) + "k"
  return String(n)
}

function fmtDate(d: string): string {
  if (!d) return ""
  return new Date(d).toLocaleDateString("zh-CN", { month: "short", day: "numeric" })
}

function statusType(s: string): "info" | "success" | "warning" | "error" | "default" {
  const m: Record<string, "info" | "success" | "warning" | "error" | "default"> = {
    draft: "info", planning: "info", designing: "warning", writing: "success",
    completed: "success", paused: "warning", error: "error",
  }
  return m[s] || "default"
}

function statusLabel(s: string): string {
  const m: Record<string, string> = {
    draft: "草稿", planning: "规划中", designing: "设计中",
    writing: "写作中", completed: "已完成", paused: "已暂停", error: "异常",
  }
  return m[s] || s
}

function chapterPercent(n: any): number {
  if (n.status === "completed") return 100
  if (!n.chapter_count) return 0
  return Math.min(99, Math.round((n.completed_chapters / Math.max(n.chapter_count, 1)) * 100))
}

onMounted(() => { store.fetchNovels(); })
</script>

<style scoped>
.page { padding: var(--shuxia-space-xl); max-width: 1100px; margin: 0 auto; }
.page-header { display: flex; align-items: flex-start; gap: 12px; }
.page-head-content { flex: 1; }
.page-head-content h2 { margin: 0 0 2px 0; }

.create-section { background: var(--shuxia-bg-surface) !important; border-radius: var(--shuxia-radius-lg) !important; margin-bottom: 4px; }

.novels-skeleton { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }
.skeleton-card { min-height: 120px; padding: 16px; background: var(--shuxia-bg-surface); border-radius: var(--shuxia-radius-md); }

.empty-block { display: flex; flex-direction: column; align-items: center; padding: 60px 0; text-align: center; }
.empty-icon { font-size: 48px; margin-bottom: 12px; }
.empty-title { margin: 0 0 8px; font-size: 18px; font-weight: 600; color: var(--shuxia-text-primary); }
.empty-desc { margin: 0 0 16px; font-size: 13px; color: var(--shuxia-text-muted); }

.novels-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }

.novel-card {
  background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md); display: flex; flex-direction: column;
  animation: fade-up 0.4s ease both;
  transition: box-shadow var(--shuxia-transition-base), transform 0.15s, border-color 0.15s;
}
.novel-card:hover { box-shadow: var(--shuxia-shadow-md); transform: translateY(-2px); border-color: var(--shuxia-accent-border); }

.nc-main { padding: 16px 18px 8px; cursor: pointer; display: flex; flex-direction: column; gap: 10px; }
.nc-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.nc-title-row { display: flex; align-items: center; gap: 8px; min-width: 0; }
.nc-title { font-size: 15px; font-weight: 600; color: var(--shuxia-text-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.nc-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.dot-draft, .dot-planning { background: var(--shuxia-info); }
.dot-designing { background: var(--shuxia-warning); }
.dot-writing { background: var(--shuxia-success); animation: pulse-glow 2s infinite; }
.dot-completed { background: var(--shuxia-success); }
.dot-paused { background: var(--shuxia-text-muted); }
.dot-error { background: var(--shuxia-error); }

.nc-meta { display: flex; gap: 20px; }
.nc-meta-item { display: flex; flex-direction: column; gap: 2px; }
.nc-meta-val { font-size: 14px; font-weight: 600; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-secondary); }
.nc-meta-label { font-size: 10px; color: var(--shuxia-text-muted); }
.nc-actions {
  display: flex; gap: 6px; padding: 8px 18px 12px;
  border-top: 1px solid var(--shuxia-divider); align-items: center;
}

.preview-block {
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
  padding: 12px;
  background: var(--shuxia-bg-surface);
}

@keyframes fade-up { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
@keyframes pulse-glow { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
</style>
