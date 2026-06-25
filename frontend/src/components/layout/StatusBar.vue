<template>
  <div class="statusbar">
    <div class="statusbar-left">
      <span class="status-item" title="当前章节">
        <span class="status-icon">📖</span>
        <span>{{ chapterLabel }}</span>
      </span>
      <span class="status-divider" />
      <span class="status-item" title="AI 建议">
        <span class="status-icon suggestion">💡</span>
        <span>{{ suggestionCount }}条建议</span>
      </span>
      <span class="status-divider" />
      <span class="status-item" title="审查状态">
        <span class="status-icon" :class="reviewPassed ? '' : 'warning'">🔍</span>
        <span>{{ reviewLabel }}</span>
      </span>
    </div>

    <div class="statusbar-right">
      <span class="status-item" title="字数">
        <span>{{ wordCount }}</span>
        <span class="status-suffix">字</span>
      </span>
      <span class="status-divider" />
      <span class="status-item" title="当前视图">
        <span>{{ viewLabel }}</span>
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useWritingStore } from '../../stores/writing'

const writingStore = useWritingStore()
const route = useRoute()

const wordCount = computed(() => {
  const n = writingStore.currentChapterWordCount
  if (n >= 10000) return (n / 10000).toFixed(1) + 'w'
  return n.toLocaleString('zh-CN')
})

const chapterLabel = computed(() => {
  const n = route.params.chapterNum
  if (n) return `第${n}章`
  const n2 = route.params.n
  if (n2) return `第${n2}卷`
  // ponytail: novelId 存在但无章节上下文时展示作品名 | 触发条件: novel store 接入后使用 novel title | 添加日期: 2026-06-25
  return '工作台'
})

// ponytail: suggestions 计数从 AI 建议队列读取 | 触发条件: taskPanel store 接入 suggestions | 添加日期: 2026-06-25
const suggestionCount = computed(() => 0)

// ponytail: 审查状态从 chapter_reviews 表读取 | 触发条件: review store 接入 | 添加日期: 2026-06-25
const reviewPassed = computed(() => true)
const reviewLabel = computed(() => reviewPassed.value ? '审查通过' : '1个问题')

const viewLabel = computed(() => {
  const path = route.path
  if (path.includes('/editor') || path.includes('/writing/') && !path.includes('/graph')) return '编辑器'
  if (path.includes('/graph') || path.includes('/trails')) return '关系图'
  if (path.includes('/pipeline')) return '管线'
  if (path.includes('/audit')) return '审查'
  return '编辑器'
})
</script>

<style scoped>
.statusbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 24px;
  padding: 0 12px;
  background: var(--shuxia-bg-elevated);
  font-size: 11px;
  color: var(--shuxia-text-muted);
  gap: 8px;
}

.statusbar-left,
.statusbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0 4px;
  line-height: 1;
  white-space: nowrap;
  user-select: none;
  cursor: default;
}

.status-item:hover {
  color: var(--shuxia-text-primary);
}

.status-icon {
  font-size: 12px;
}

.status-icon.error {
  color: var(--shuxia-error);
}

.status-icon.warning {
  color: var(--shuxia-warning);
}

.status-suffix {
  font-size: 10px;
  color: var(--shuxia-text-muted);
}

.status-divider {
  width: 1px;
  height: 12px;
  background: var(--shuxia-border);
  flex-shrink: 0;
}
</style>
