<template>
  <div class="bottombar">
    <!-- 左侧：WordCount -->
    <div class="bottombar-left">
      <span class="bottombar-item word-count" title="当前章节字数">
        <n-icon :size="12" class="bb-icon"><Hash /></n-icon>
        <span class="bb-value">{{ formattedWordCount }}</span>
        <span class="bb-suffix">字</span>
      </span>
    </div>

    <!-- 右侧：AI 建议 + Notification + SaveStatus + 折叠按钮 -->
    <div class="bottombar-right">
      <!-- AI 建议通知 -->
      <template v-for="s in visibleSuggestions" :key="s.id">
        <span class="bottombar-divider" />
        <n-tag
          size="tiny"
          :type="s.type === 'warning' ? 'warning' : 'error'"
          :bordered="false"
          closable
          class="bb-suggestion-tag"
          @click="emit('suggestionClick', s)"
          @close="dismissSuggestion(s.id)"
        >
          <span class="bb-suggestion-text">{{ s.message }}</span>
        </n-tag>
      </template>
      <span class="bottombar-divider" />
      <span class="bottombar-item notification" :title="notificationTitle">
        <n-badge :value="writingStore.unreadNotifications" :max="99" :show="writingStore.unreadNotifications > 0" :offset="[-2, 2]">
          <n-icon :size="12" class="bb-icon"><Bell /></n-icon>
        </n-badge>
        <span class="bb-label">通知</span>
      </span>
      <span class="bottombar-divider" />
      <span class="bottombar-item save-status" :title="saveTitle" :class="`save-${writingStore.saveStatus}`">
        <span class="status-dot" :class="saveDotClass" />
        <n-icon :size="12" class="bb-icon"><Save /></n-icon>
        <span class="bb-value">{{ saveLabel }}</span>
      </span>
      <span class="bottombar-divider" />
      <n-button quaternary size="tiny" @click="emit('toggle')" title="隐藏底栏" class="bb-toggle">
        <template #icon><n-icon :size="12"><ChevronDown /></n-icon></template>
      </n-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue"
import { NIcon, NButton, NBadge, NTag } from "naive-ui"
import { ChevronDown, Hash, Bell, Save } from "lucide-vue-next"
import { useWritingStore } from "../../stores/writing"

// ============================================================
// AI 建议通知
// ============================================================

interface Suggestion {
  id: string
  type: 'warning' | 'error'
  message: string
  link: string
}

const suggestions = ref<Suggestion[]>([
  { id: 's1', type: 'warning', message: '⚠ 伏笔#7已10章未回收', link: '/writing/novel-1/foreshadows' },
  { id: 's2', type: 'error', message: "⚠ '冷笑'×87", link: '/writing/novel-1/audit' },
  { id: 's3', type: 'warning', message: '⚠ 角色萧炎连续3章无出场', link: '/writing/novel-1/cast' },
])

const visibleSuggestions = computed(() => suggestions.value.slice(0, 2))

function dismissSuggestion(id: string) {
  suggestions.value = suggestions.value.filter(s => s.id !== id)
}

const emit = defineEmits<{
  toggle: []
  suggestionClick: [suggestion: Suggestion]
}>()

const writingStore = useWritingStore()

// ── WordCount ──
const formattedWordCount = computed(() => {
  const n = writingStore.currentChapterWordCount
  if (n >= 10000) return (n / 10000).toFixed(1) + "w"
  return n.toLocaleString("zh-CN")
})

// ── Notification ──
const notificationTitle = computed(() => {
  const n = writingStore.unreadNotifications
  if (n === 0) return "暂无未读通知"
  return `${n} 条未读通知`
})

// ── SaveStatus ──
const saveLabel = computed(() => {
  if (writingStore.saveStatus === "saving") return "保存中..."
  if (writingStore.saveStatus === "unsaved") return "未保存"
  return "已保存"
})

const saveDotClass = computed(() => {
  if (writingStore.saveStatus === "saving") return "busy"
  if (writingStore.saveStatus === "unsaved") return "warn"
  return "ok"
})

const saveTitle = computed(() => {
  if (writingStore.saveStatus === "saving") return "正在保存..."
  if (writingStore.saveStatus === "unsaved") return "有未保存的更改"
  if (writingStore.lastSavedAt) {
    const t = new Date(writingStore.lastSavedAt)
    return `已保存 · ${t.toLocaleTimeString("zh-CN")}`
  }
  return "已保存"
})
</script>

<style scoped>
.bottombar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 28px;
  padding: 0 12px;
  background: var(--shuxia-bg-elevated);
  font-size: 12px;
  color: var(--shuxia-text-muted);
  gap: 8px;
}
.bottombar-left,
.bottombar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}
.bottombar-item {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 0 4px;
  line-height: 1;
  white-space: nowrap;
  user-select: none;
}
.bb-icon {
  flex-shrink: 0;
  color: var(--shuxia-text-muted);
}
.bb-label {
  color: var(--shuxia-text-muted);
}
.bb-value {
  color: var(--shuxia-text-secondary);
  font-family: var(--shuxia-font-mono);
  font-size: 11px;
}
.bb-suffix {
  color: var(--shuxia-text-muted);
  font-size: 10px;
}
.bottombar-divider {
  width: 1px;
  height: 14px;
  background: var(--shuxia-border);
  flex-shrink: 0;
}
.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--shuxia-text-muted);
  flex-shrink: 0;
}
.status-dot.ok {
  background: var(--shuxia-success);
}
.status-dot.busy {
  background: var(--shuxia-info);
  animation: pulse-glow 1.5s ease-in-out infinite;
}
.status-dot.warn {
  background: var(--shuxia-warning);
}
.status-dot.error {
  background: var(--shuxia-error);
}
.status-dot.offline {
  background: var(--shuxia-text-muted);
}
@keyframes pulse-glow {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}
.save-status.save-unsaved .bb-value,
.save-status.save-unsaved .bb-icon {
  color: var(--shuxia-warning);
}
.save-status.save-saving .bb-value,
.save-status.save-saving .bb-icon {
  color: var(--shuxia-info);
}
.save-status.save-saved .bb-value,
.save-status.save-saved .bb-icon {
  color: var(--shuxia-text-secondary);
}
.bb-toggle {
  margin-left: 4px;
}

/* ── AI 建议通知 ── */
.bb-suggestion-tag {
  cursor: pointer;
  max-width: 200px;
  flex-shrink: 0;
  transition: opacity var(--shuxia-transition-fast);
}

.bb-suggestion-tag:hover {
  opacity: 0.85;
}

.bb-suggestion-text {
  font-size: 11px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: inline-block;
  max-width: 160px;
}
</style>
