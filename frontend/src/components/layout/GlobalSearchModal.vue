<template>
  <n-modal v-model:show="visible" preset="card" title="全局搜索" style="width:600px;max-height:80vh" :mask-closable="true">
    <template #header>
      <div class="gsm-header">
        <n-icon :size="16"><Search /></n-icon>
        <span style="margin-left:6px">全局搜索</span>
      </div>
    </template>

    <n-input
      ref="inputRef"
      v-model:value="query"
      placeholder="搜索章节、文档、故事线、角色弧光…"
      clearable
      :loading="loading"
      @update:value="onInput"
      @keydown.enter="doSearch"
    >
      <template #prefix><n-icon :size="14"><Search /></n-icon></template>
    </n-input>

    <n-spin :show="loading" style="margin-top:16px">
      <div v-if="!result && !loading" class="gsm-empty">
        <n-text depth="3">输入关键词搜索</n-text>
      </div>

      <div v-if="result" class="gsm-results">
        <div v-if="result.chapters.length" class="gsm-group">
          <div class="gsm-group-title">
            <n-icon :size="14"><FileText /></n-icon>
            <span>章节 ({{ result.chapters.length }})</span>
          </div>
          <div v-for="item in result.chapters" :key="'ch-'+item.chapter_id" class="gsm-item" @click="navigate('chapter', item)">
            <div class="gsm-item-title">第{{ item.chapter_number }}章 {{ item.chapter_title }}</div>
            <div class="gsm-item-snippet" v-html="highlight(item.snippet)"></div>
          </div>
        </div>

        <div v-if="result.documents.length" class="gsm-group">
          <div class="gsm-group-title">
            <n-icon :size="14"><BookOpen /></n-icon>
            <span>文档 ({{ result.documents.length }})</span>
          </div>
          <div v-for="item in result.documents" :key="'doc-'+item.id" class="gsm-item" @click="navigate('doc', item)">
            <div class="gsm-item-title">{{ item.title || item.file }}</div>
            <div class="gsm-item-snippet" v-html="highlight(item.snippet)"></div>
          </div>
        </div>

        <div v-if="result.storylines.length" class="gsm-group">
          <div class="gsm-group-title">
            <n-icon :size="14"><GitBranch /></n-icon>
            <span>故事线 ({{ result.storylines.length }})</span>
          </div>
          <div v-for="item in result.storylines" :key="'sl-'+item.id" class="gsm-item" @click="navigate('storyline', item)">
            <div class="gsm-item-title">{{ item.name }}</div>
            <div class="gsm-item-meta">{{ item.arc_type }}</div>
          </div>
        </div>

        <div v-if="result.character_arcs.length" class="gsm-group">
          <div class="gsm-group-title">
            <n-icon :size="14"><Users /></n-icon>
            <span>角色弧光 ({{ result.character_arcs.length }})</span>
          </div>
          <div v-for="item in result.character_arcs" :key="'ca-'+item.id" class="gsm-item" @click="navigate('arc', item)">
            <div class="gsm-item-title">{{ item.character_name }}</div>
            <div class="gsm-item-meta">卷{{ item.volume }} · {{ item.arc_type }}</div>
          </div>
        </div>

        <div v-if="noResults" class="gsm-empty">
          <n-text depth="3">未找到匹配结果</n-text>
        </div>
      </div>
    </n-spin>
  </n-modal>
</template>

<script setup lang="ts">
import { ref, computed } from "vue"
import { useRoute, useRouter } from "vue-router"
import { Search, FileText, BookOpen, GitBranch, Users } from "lucide-vue-next"
import { globalSearch, type SearchResult } from "../../api/writing"

const props = defineProps<{ show: boolean }>()
const emit = defineEmits<{ "update:show": [boolean] }>()

const visible = computed({
  get: () => props.show,
  set: (v: boolean) => emit("update:show", v),
})

const route = useRoute()
const router = useRouter()
const novelId = computed(() => route.params.novelId as string || "")

const query = ref("")
const loading = ref(false)
const result = ref<SearchResult | null>(null)

let debounceTimer: ReturnType<typeof setTimeout> | null = null

const noResults = computed(() => {
  if (!result.value) return false
  return !result.value.chapters.length && !result.value.documents.length &&
    !result.value.storylines.length && !result.value.character_arcs.length
})

function onInput() {
  if (debounceTimer) clearTimeout(debounceTimer)
  if (!query.value.trim()) {
    result.value = null
    return
  }
  debounceTimer = setTimeout(() => doSearch(), 300)
}

async function doSearch() {
  const q = query.value.trim()
  if (!q || !novelId.value) return
  loading.value = true
  try {
    const { data } = await globalSearch(novelId.value, q)
    result.value = data
  } catch {
    result.value = null
  } finally {
    loading.value = false
  }
}

function highlight(text: string): string {
  const q = query.value.trim()
  if (!q) return text
  const escaped = q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
  return text.replace(new RegExp(escaped, "gi"), (m: string) => `<mark>${m}</mark>`)
}

function navigate(type: string, item: any) {
  visible.value = false
  if (!novelId.value) return
  switch (type) {
    case "chapter":
      router.push(`/writing/${novelId.value}/chapter/${item.chapter_number}`)
      break
    case "doc":
      router.push(`/packages/${novelId.value}/docs/${item.id}`)
      break
    case "storyline":
      router.push(`/writing/${novelId.value}/overview`)
      break
    case "arc":
      router.push(`/writing/${novelId.value}/cast`)
      break
  }
}
</script>

<style scoped>
.gsm-header { display: flex; align-items: center; }
.gsm-empty { display: flex; justify-content: center; padding: 32px 0; }
.gsm-results { max-height: 400px; overflow-y: auto; }
.gsm-group { margin-bottom: 16px; }
.gsm-group-title { display: flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 600; color: var(--shuxia-text-secondary); margin-bottom: 6px; padding-bottom: 4px; border-bottom: 1px solid var(--shuxia-border); }
.gsm-item { padding: 6px 8px; border-radius: 4px; cursor: pointer; margin-bottom: 4px; }
.gsm-item:hover { background: var(--shuxia-bg-hover); }
.gsm-item-title { font-size: 13px; font-weight: 500; color: var(--shuxia-text-primary); }
.gsm-item-snippet { font-size: 11px; color: var(--shuxia-text-muted); margin-top: 2px; line-height: 1.4; }
.gsm-item-snippet :deep(mark) { background: var(--shuxia-warning-soft, #fff3cd); color: inherit; padding: 0 1px; border-radius: 2px; }
.gsm-item-meta { font-size: 11px; color: var(--shuxia-text-muted); margin-top: 2px; }
</style>
