<!-- @deprecated v0.2.0 — 功能合并到 TaskPanel 对话历史，保留至 v0.3 移除 -->
<template>
  <div class="cl-root" ref="scrollRef">
    <div v-for="msg in messages" :key="msg.id" class="cl-msg" :class="'cl-msg--' + (msg.role || 'output')">
      <!-- Role header -->
      <div class="cl-msg-head">
        <span class="cl-msg-agent">{{ msg.role === '__interrupt__' ? '系统' : (msg.node_name || msg.role) }}</span>
        <span class="cl-msg-time">{{ formatTime(msg.created_at) }}</span>
      </div>

      <!-- Status message -->
      <div v-if="msg.role === 'status' || msg.role === 'thinking'" class="cl-msg-body">
        <span v-if="msg.role === 'thinking'" class="cl-thinking">
          <span class="cl-dot-pulse"></span>
          {{ msg.content }}
        </span>
        <span v-else>{{ msg.content }}</span>
      </div>

      <!-- Output message -->
      <div v-else class="cl-msg-body cl-msg-body--output">
        <div class="cl-output-summary">{{ msg.content }}</div>
      </div>
    </div>

    <!-- Empty state -->
    <div v-if="!messages.length" class="cl-empty">
      <n-text depth="3">等待管线启动…</n-text>
    </div>

    <!-- Pagination -->
    <div v-if="(totalPages ?? 0) > 1" class="cl-pagination">
      <n-pagination
        :page="currentPage"
        :page-count="totalPages"
        :page-size="pageSize"
        @update:page="emit('page-change', $event)"
        size="small"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick, onMounted } from "vue"

export interface ChatMessage {
  id: string
  session_id: string
  role: string
  content: string
  node_name: string
  created_at: string
}

const props = defineProps<{
  messages: ChatMessage[]
  currentPage?: number
  totalPages?: number
  pageSize?: number
}>()

const emit = defineEmits<{
  "page-change": [page: number]
}>()

const scrollRef = ref<HTMLElement>()

function formatTime(ts: string): string {
  if (!ts) return ""
  try {
    const d = new Date(ts)
    if (isNaN(d.getTime())) return ts.slice(0, 10)
    return d.getHours().toString().padStart(2, "0") + ":" + d.getMinutes().toString().padStart(2, "0")
  } catch {
    return ts.slice(0, 10)
  }
}

// Auto-scroll on new messages
watch(() => props.messages.length, () => {
  nextTick(() => {
    if (scrollRef.value) scrollRef.value.scrollTop = scrollRef.value.scrollHeight
  })
})

onMounted(() => {
  nextTick(() => {
    if (scrollRef.value) scrollRef.value.scrollTop = scrollRef.value.scrollHeight
  })
})
</script>

<style scoped>
.cl-root { flex: 1; overflow-y: auto; padding: 8px 0; display: flex; flex-direction: column; }
.cl-empty { display: flex; justify-content: center; padding: 40px 0; }

.cl-msg { margin-bottom: 12px; }
.cl-msg-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px; }
.cl-msg-agent { font-size: 11px; font-weight: 600; color: var(--shuxia-accent); }
.cl-msg-time { font-size: 10px; color: var(--shuxia-text-muted); }

.cl-msg-body { font-size: 12px; color: var(--shuxia-text-secondary); line-height: 1.5; padding: 6px 10px; border-radius: 6px; background: var(--shuxia-bg-surface); }
.cl-msg-body--output { background: var(--shuxia-info-soft, #e3f2fd); }

.cl-thinking { display: flex; align-items: center; gap: 6px; color: var(--shuxia-warning, #f0a020); }
.cl-dot-pulse { width: 6px; height: 6px; border-radius: 50%; background: var(--shuxia-warning, #f0a020); animation: dot-pulse 1s ease-in-out infinite; flex-shrink: 0; }
@keyframes dot-pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }

.cl-output-summary { font-size: 12px; }

.cl-pagination { display: flex; justify-content: center; padding: 8px 0; margin-top: auto; }
</style>
