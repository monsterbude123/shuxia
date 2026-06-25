<template>
  <aside class="sidebar">
    <div class="sidebar-head">
      <n-button quaternary size="small" @click="emit('back')">
        <template #icon><n-icon :size="14"><ArrowLeft /></n-icon></template>
        书目列表
      </n-button>
      <div class="sidebar-actions">
        <n-select
          v-model:value="viewMode"
          :options="viewOptions"
          size="small"
          style="width: 100px"
        />
        <n-button size="tiny" quaternary @click="emit('refresh')" :loading="loading">
          <template #icon><n-icon :size="14"><RefreshCw /></n-icon></template>
        </n-button>
      </div>
    </div>

    <n-scrollbar class="sidebar-scroll">
      <!-- Loading -->
      <div v-if="loading && !chapters.length" class="sidebar-loading">
        <n-skeleton text :repeat="4" />
      </div>

      <!-- Empty -->
      <div v-else-if="!chapters.length" class="sidebar-empty">
        <n-empty description="暂无章节" size="small">
          <template #extra>
            <n-button size="small" type="primary" ghost @click="goToEditor">去写作</n-button>
          </template>
        </n-empty>
      </div>

      <!-- Flat View -->
      <n-list v-else-if="viewMode === 'flat'" hoverable clickable>
        <n-list-item
          v-for="ch in visibleChapters"
          :key="ch.number"
          :class="{ 'is-active': activeChapter === ch.number }"
          @click="emit('select', ch.number)"
        >
          <div class="ch-row">
            <div class="ch-info">
              <span class="ch-num">第{{ ch.number }}章</span>
              <n-ellipsis class="ch-title">{{ ch.title || '(无标题)' }}</n-ellipsis>
            </div>
            <div class="ch-tags">
              <n-tag v-if="chapterWordCounts[ch.number]" size="tiny" :bordered="false" type="info">
                {{ fmtWords(chapterWordCounts[ch.number]) }}
              </n-tag>
              <n-tag
                size="tiny" :bordered="false" round
                :type="ch.status === 'completed' ? 'success' : 'default'"
              >
                {{ ch.status === 'completed' ? '收稿' : '草稿' }}
              </n-tag>
              <n-tag
                v-if="writing && writingNumber === ch.number"
                size="tiny" :bordered="false" type="warning" round
                class="ch-writing-tag"
              >写作中</n-tag>
            </div>
          </div>
        </n-list-item>
      </n-list>

      <!-- Tree View -->
      <div v-else class="tree-view">
        <div class="tree-hint">
          <n-text depth="3" style="font-size: 12px">树形结构需后端支持，暂用平铺视图替代</n-text>
        </div>
        <n-list hoverable clickable>
          <n-list-item
            v-for="ch in visibleChapters"
            :key="ch.number"
            :class="{ 'is-active': activeChapter === ch.number }"
            @click="emit('select', ch.number)"
          >
            <div class="ch-row">
              <div class="ch-info">
                <span class="ch-num">第{{ ch.number }}章</span>
                <n-ellipsis class="ch-title">{{ ch.title || '(无标题)' }}</n-ellipsis>
              </div>
              <div class="ch-tags">
                <n-tag :type="ch.status === 'completed' ? 'success' : 'default'" size="tiny" :bordered="false" round>
                  {{ ch.status === 'completed' ? '收稿' : '草稿' }}
                </n-tag>
              </div>
            </div>
          </n-list-item>
        </n-list>
      </div>

      <!-- Load More -->
      <div v-if="hasMore" class="load-more">
        <n-button text size="small" @click="showMore">
          查看更多（剩余 {{ chapters.length - visibleCount }} 章）
        </n-button>
      </div>
    </n-scrollbar>
  </aside>
</template>

<script setup lang="ts">
import { ref, computed } from "vue"
import { ArrowLeft, RefreshCw } from "lucide-vue-next"

interface Chapter {
  number: number; title?: string; status?: string; word_count?: number;
}

const props = withDefaults(defineProps<{
  chapters: Chapter[]
  activeChapter?: number | null
  chapterWordCounts?: Record<number, number>
  writing?: boolean
  writingNumber?: number | null
  loading?: boolean
}>(), {
  activeChapter: null,
  chapterWordCounts: () => ({}),
  writing: false,
  writingNumber: null,
  loading: false,
})

const emit = defineEmits<{
  (e: 'select', num: number): void
  (e: 'back'): void
  (e: 'refresh'): void
}>()

const viewMode = ref<"flat" | "tree">("flat")
const viewOptions = [
  { label: "列表", value: "flat" },
  { label: "树形", value: "tree" },
]

const INITIAL = 50
const STEP = 50
const visibleCount = ref(INITIAL)

const visibleChapters = computed(() => props.chapters.slice(0, visibleCount.value))
const hasMore = computed(() => visibleCount.value < props.chapters.length)

function showMore() { visibleCount.value = Math.min(visibleCount.value + STEP, props.chapters.length) }
function goToEditor() { emit('select', 1) }

function fmtWords(n: number): string {
  if (n >= 10000) return (n / 10000).toFixed(1) + "w"
  if (n >= 1000) return (n / 1000).toFixed(1) + "k"
  return String(n)
}
</script>

<style scoped>
.sidebar { height: 100%; display: flex; flex-direction: column; background: var(--shuxia-bg-surface); }
.sidebar-head {
  display: flex; align-items: center; justify-content: space-between;
  padding: 8px 12px; gap: 8px; flex-shrink: 0;
  border-bottom: 1px solid var(--shuxia-border);
}
.sidebar-actions { display: flex; align-items: center; gap: 4px; }
.sidebar-scroll { flex: 1; min-height: 0; }
.sidebar-loading { padding: 16px 12px; }
.sidebar-empty { padding: 24px 12px; display: flex; justify-content: center; }

/* Chapter items */
.ch-row { display: flex; flex-direction: column; gap: 4px; width: 100%; }
.ch-info { display: flex; flex-direction: column; gap: 2px; }
.ch-num { font-size: 13px; font-weight: 500; color: var(--shuxia-text-primary); }
.ch-title { font-size: 12px; color: var(--shuxia-text-muted); }
.ch-tags { display: flex; gap: 4px; flex-wrap: wrap; margin-top: 2px; }

.ch-writing-tag { animation: ch-writing-pulse 1.4s ease-in-out infinite; }
@keyframes ch-writing-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.55; }
}

/* Active state */
:deep(.n-list-item.is-active) {
  background: var(--shuxia-accent-soft) !important;
  box-shadow: inset 0 0 0 1px var(--shuxia-accent-border);
}
:deep(.n-list-item) {
  padding: 8px 12px !important; border-radius: 6px; margin-bottom: 2px;
  transition: background var(--shuxia-transition-base), transform 0.15s ease;
}
:deep(.n-list-item:hover) { background: var(--shuxia-accent-soft); }

/* Tree */
.tree-view { padding: 8px 0; }
.tree-hint { padding: 8px 12px; }

.load-more { display: flex; justify-content: center; padding: 8px 0 12px; }
</style>
