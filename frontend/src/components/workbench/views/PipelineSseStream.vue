<template>
  <div>
    <div class="pv-sse-title">
      流式输出
      <span v-if="streamEvents && streamEvents.length" class="pv-sse-badge">{{ streamEvents.length }}</span>
    </div>
    <div class="pv-sse-box" ref="sseBoxRef">
      <div v-if="displayStreamLines.length === 0 && !isStreaming" class="pv-sse-empty">
        等待流式事件...
      </div>
      <div class="pv-sse-lines">
        <div
          v-for="(line, idx) in displayStreamLines"
          :key="idx"
          class="pv-sse-line"
          :class="{
            'pv-sse-line--new': idx === displayStreamLines.length - 1 && isStreaming,
            ['pv-sse-line--' + getStreamLineType(line)]: true,
          }"
        >
          {{ line }}
        </div>
      </div>
      <div v-if="isStreaming" class="pv-sse-cursor">▊</div>
    </div>
    <div class="pv-sse-controls">
      <button class="pv-btn pv-btn--sm" @click="toggleStream">
        {{ isStreaming ? '暂停' : '开始' }}
      </button>
      <button class="pv-btn pv-btn--sm pv-btn--ghost" @click="resetStream">清空</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { streamChapterWrite, streamPlotDesign } from '../../../api/writing'

interface StreamEvent {
  id: string
  type: string
  content: string
  ts: string
}

interface Props {
  streamEvents?: StreamEvent[]
  novelId?: string
  chapterNumber?: number
  graphType?: 'chapter_writing' | 'plot_design'
}

const props = withDefaults(defineProps<Props>(), {
  streamEvents: undefined,
  novelId: '',
  chapterNumber: undefined,
  graphType: 'chapter_writing',
})

const emit = defineEmits<{
  (e: 'node-event', eventType: string, data: string): void
}>()

// ═══════════════════════════════════════════
// SSE 状态
// ═══════════════════════════════════════════

const streamLines = ref<string[]>([])
const isStreaming = ref(false)
const sseBoxRef = ref<HTMLElement | null>(null)

const propStreamLines = computed(() =>
  (props.streamEvents || []).map(
    (ev) => `[${ev.type.toUpperCase()}] ${ev.content}`
  )
)

const displayStreamLines = computed(() =>
  props.streamEvents && props.streamEvents.length > 0
    ? propStreamLines.value
    : streamLines.value
)

function getStreamLineType(line: string): string {
  const lower = line.toLowerCase()
  if (lower.includes('[warn')) return 'warn'
  if (lower.includes('[error')) return 'error'
  if (lower.includes('[agent')) return 'agent'
  if (lower.includes('[review')) return 'review'
  if (lower.includes('[outline') || lower.includes('[storyline') || lower.includes('[beat_allocate')) return 'agent'
  if (lower.includes('[interrupted')) return 'warn'
  if (lower.includes('[completed')) return 'review'
  return 'info'
}

async function startStream() {
  if (isStreaming.value) return
  if (!props.novelId) return
  if (props.graphType === 'chapter_writing' && props.chapterNumber === undefined) return

  isStreaming.value = true
  streamLines.value = []

  try {
    const gen = props.graphType === 'plot_design'
      ? streamPlotDesign(props.novelId)
      : streamChapterWrite({
          novel_id: props.novelId,
          chapter_number: props.chapterNumber!,
        })

    for await (const evt of gen) {
      if (!isStreaming.value) break
      const type = evt.event || 'message'
      let line = `[${type.toUpperCase()}] ${evt.data || ''}`

      emit('node-event', type, evt.data || '')

      streamLines.value.push(line)
      autoScrollSse()
    }
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err)
    streamLines.value.push(`[ERROR] 流连接失败: ${msg}`)
  } finally {
    isStreaming.value = false
  }
}

function stopStream() {
  isStreaming.value = false
}

function resetStream() {
  stopStream()
  streamLines.value = []
}

function toggleStream() {
  if (props.streamEvents && props.streamEvents.length > 0) return
  if (isStreaming.value) {
    stopStream()
  } else {
    startStream()
  }
}

function autoScrollSse() {
  nextTick(() => {
    if (sseBoxRef.value) {
      sseBoxRef.value.scrollTop = sseBoxRef.value.scrollHeight
    }
  })
}

watch(displayStreamLines, () => {
  autoScrollSse()
})

onBeforeUnmount(() => {
  stopStream()
})

defineExpose({
  resetStream,
  stopStream,
  startStream,
  isStreaming,
})
</script>

<style scoped>
.pv-sse-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--shuxia-divider);
  display: flex;
  align-items: center;
  gap: 6px;
}

.pv-sse-badge {
  font-size: 10px;
  font-weight: 600;
  padding: 1px 6px;
  background: var(--shuxia-accent-soft);
  color: var(--shuxia-accent);
  border-radius: 10px;
}

.pv-sse-box {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  background: var(--shuxia-bg-code);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm, 6px);
  padding: 10px 14px;
  font-family: var(--shuxia-font-mono);
  font-size: 12px;
  line-height: 1.7;
}

.pv-sse-empty {
  color: var(--shuxia-text-muted);
  font-style: italic;
}

.pv-sse-lines {
  display: flex;
  flex-direction: column;
}

.pv-sse-line {
  white-space: pre-wrap;
  word-break: break-all;
}

.pv-sse-line--info {
  color: var(--shuxia-text-secondary);
}
.pv-sse-line--warn {
  color: var(--shuxia-warning);
}
.pv-sse-line--error {
  color: var(--shuxia-error);
}
.pv-sse-line--agent {
  color: var(--shuxia-info);
}
.pv-sse-line--review {
  color: var(--shuxia-success);
}
.pv-sse-line--new {
  color: var(--shuxia-accent);
}

.pv-sse-cursor {
  color: var(--shuxia-accent);
  font-size: 13px;
  margin-top: 1px;
  animation: pv-blink 0.8s step-end infinite;
}

@keyframes pv-blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0;
  }
}

.pv-sse-controls {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

/* ── 按钮 ── */
.pv-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 6px 14px;
  font-size: 12px;
  font-weight: 600;
  border: none;
  border-radius: var(--shuxia-radius-xs, 4px);
  cursor: pointer;
  transition: background var(--shuxia-transition-fast),
    color var(--shuxia-transition-fast);
}
.pv-btn--sm {
  padding: 4px 12px;
  font-size: 11px;
}
.pv-btn--ghost {
  background: transparent;
  color: var(--shuxia-text-secondary);
  border: 1px solid var(--shuxia-border);
}
.pv-btn--ghost:hover {
  background: var(--shuxia-bg-hover);
}
.pv-btn:not(.pv-btn--ghost) {
  background: var(--shuxia-accent);
  color: var(--shuxia-text-inverse);
}
.pv-btn:not(.pv-btn--ghost):hover {
  background: var(--shuxia-accent-hover);
}
</style>
