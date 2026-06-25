<template>
  <div class="statusbar">
    <div class="statusbar-left">
      <span class="status-item" title="Git 分支">
        <span class="status-icon">⎇</span>
        <span>main</span>
      </span>
      <span class="status-divider" />
      <span class="status-item" title="错误">
        <span class="status-icon error">✕</span>
        <span>0</span>
      </span>
      <span class="status-divider" />
      <span class="status-item" title="警告">
        <span class="status-icon warning">⚠</span>
        <span>0</span>
      </span>
    </div>

    <div class="statusbar-right">
      <span class="status-item" title="字数">
        <span>{{ wordCount }}</span>
        <span class="status-suffix">字</span>
      </span>
      <span class="status-divider" />
      <span class="status-item" title="编码">
        <span>UTF-8</span>
      </span>
      <span class="status-divider" />
      <span class="status-item" title="语言">
        <span>Markdown</span>
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useWritingStore } from '../../stores/writing'

const writingStore = useWritingStore()

const wordCount = computed(() => {
  const n = writingStore.currentChapterWordCount
  if (n >= 10000) return (n / 10000).toFixed(1) + 'w'
  return n.toLocaleString('zh-CN')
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
