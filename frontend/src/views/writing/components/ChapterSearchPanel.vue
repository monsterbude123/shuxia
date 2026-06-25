<template>
  <div v-if="modelValue" class="cw-search-panel">
    <n-input
      v-model:value="searchQuery"
      placeholder="搜索章节内容..."
      size="small"
      clearable
      @keyup.enter="doSearch"
      @update:value="onSearchInput"
      autofocus
    >
      <template #prefix>
        <n-icon :size="14"><SearchIcon /></n-icon>
      </template>
      <template #suffix>
        <n-button text size="tiny" @click="$emit('update:modelValue', false)">
          <template #icon><n-icon :size="14"><XIcon /></n-icon></template>
        </n-button>
      </template>
    </n-input>
    <div v-if="searching" class="cw-search-loading">
      <n-spin :size="14" />
    </div>
    <div v-else-if="searchResults.length" class="cw-search-results">
      <div
        v-for="r in searchResults"
        :key="r.chapter_number"
        class="cw-search-item"
        @click="handleSelect(r)"
      >
        <span class="cw-search-ch">Ch.{{ r.chapter_number }}</span>
        <span class="cw-search-title">{{ r.chapter_title || '未命名' }}</span>
        <span class="cw-search-snippet" v-html="highlightSnippet(r.snippet, searchQuery)"></span>
      </div>
    </div>
    <div v-else-if="searchQuery && !searching" class="cw-search-empty">
      <n-text depth="3">无匹配结果</n-text>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { NInput, NButton, NIcon, NSpin, NText } from 'naive-ui'
import { Search, X } from 'lucide-vue-next'
import * as writingApi from '../../../api/writing'

const SearchIcon = Search
const XIcon = X

interface Props {
  modelValue: boolean
  novelId: string
}

const props = defineProps<Props>()

const emit = defineEmits<{
  (e: 'update:modelValue', val: boolean): void
  (e: 'select', chapterNumber: number): void
}>()

const searchQuery = ref('')
const searching = ref(false)
const searchResults = ref<any[]>([])
let searchDebounce: ReturnType<typeof setTimeout> | null = null

function onSearchInput() {
  if (searchDebounce) clearTimeout(searchDebounce)
  searchDebounce = setTimeout(() => doSearch(), 300)
}

async function doSearch() {
  if (!searchQuery.value.trim()) { searchResults.value = []; return }
  searching.value = true
  try {
    const { data } = await writingApi.searchNovel(props.novelId, searchQuery.value)
    searchResults.value = data.results || []
  } catch { searchResults.value = [] }
  finally { searching.value = false }
}

function highlightSnippet(snippet: string, query: string): string {
  const escaped = query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const re = new RegExp(`(${escaped})`, 'gi')
  return snippet.replace(re, '<mark>$1</mark>')
}

function handleSelect(r: any) {
  emit('update:modelValue', false)
  emit('select', r.chapter_number)
}
</script>

<style scoped>
.cw-search-panel {
  padding: 10px 14px;
  flex-shrink: 0;
  border-bottom: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-elevated);
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 300px;
  overflow: hidden;
}

.cw-search-loading {
  display: flex;
  justify-content: center;
  padding: 8px;
}

.cw-search-results {
  overflow-y: auto;
  max-height: 220px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.cw-search-item {
  padding: 6px 10px;
  cursor: pointer;
  border-radius: var(--shuxia-radius-sm);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.cw-search-item:hover {
  background: var(--shuxia-accent-soft);
}

.cw-search-ch {
  font-size: 11px;
  font-family: var(--shuxia-font-mono);
  color: var(--shuxia-accent);
  font-weight: 600;
}

.cw-search-title {
  font-size: 12px;
  color: var(--shuxia-text-secondary);
}

.cw-search-snippet {
  font-size: 11px;
  color: var(--shuxia-text-muted);
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-all;
}

.cw-search-snippet :deep(mark) {
  background: var(--shuxia-warning-soft);
  color: var(--shuxia-text-primary);
  border-radius: 2px;
  padding: 0 2px;
}

.cw-search-empty {
  display: flex;
  justify-content: center;
  padding: 12px;
}
</style>
