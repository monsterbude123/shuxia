<template>
  <div class="cwv-root">
    <!-- 主体区域：编辑器 + Chat -->
    <div class="cwv-body">
      <!-- 编辑器区域 -->
      <div class="cwv-editor">
        <div class="cwv-editor-tabs">
          <span class="cwv-editor-tab active">📝 写作</span>
        </div>
        <div class="cwv-editor-content">
          <EditorView :novel-id="novelId" />
        </div>
      </div>

      <!-- 分隔条 -->
      <div
        class="cwv-resize-handle"
        @mousedown="startResize"
      />

      <!-- AgentChat 面板 -->
      <aside class="cwv-chat" :style="{ width: chatWidth + 'px' }">
        <div class="cwv-chat-header">
          <span class="cwv-chat-title">💬 智能助手</span>
        </div>
        <PresetTemplates @select="onPresetSelect" />
        <div class="cwv-chat-content">
          <TaskPanelChat
            ref="chatRef"
            @diff-accept="onDiffAccept"
            @diff-reject="onDiffReject"
            @diff-ask="onDiffAsk"
          />
        </div>
      </aside>
    </div>

    <!-- 底栏：写作辅助信息 -->
    <footer class="cwv-statusbar">
      <div class="cwv-sb-left">
        <span class="cwv-sb-item">📊 字数 {{ wordCount }}</span>
        <span
          v-for="w in foreshadowWarnings"
          :key="w.id"
          class="cwv-sb-item cwv-sb-warn"
          :title="w.message"
        >
          ⚠ {{ w.label }}
        </span>
      </div>
      <div class="cwv-sb-right">
        <span class="cwv-sb-item cwv-sb-save">{{ saveStatus }}</span>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import EditorView from '@/components/workbench/views/EditorView.vue'
import TaskPanelChat from '@/components/workbench/TaskPanelChat.vue'
import PresetTemplates from '@/components/chat/PresetTemplates.vue'
import { getSuggestions, type WritingSuggestion } from '@/api/writing'

const route = useRoute()
const novelId = computed(() => route.params.novelId as string)

// ── Chat ──
const chatRef = ref<InstanceType<typeof TaskPanelChat>>()

function onPresetSelect(prompt: string) {
  // Access TaskPanelChat's inputText via exposed ref or store
  // ponytail: 通过 chatRef 暴露的方法设置输入 | 触发条件: TaskPanelChat 暴露 setInput 后替换
  chatRef.value?.$el?.querySelector?.('textarea')?.focus()
  // The TaskPanelChat uses internal inputText ref, we need to set it.
  // For now, emit a custom event approach — the chat component handles its own input.
  // We use a workaround: dispatch a custom event on the chat root
  const chatEl = chatRef.value?.$el as HTMLElement
  if (chatEl) {
    const textarea = chatEl.querySelector('textarea') as HTMLTextAreaElement
    if (textarea) {
      // Use native setter + trigger input event for v-model sync
      const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
        window.HTMLTextAreaElement.prototype, 'value'
      )?.set
      nativeInputValueSetter?.call(textarea, prompt)
      textarea.dispatchEvent(new Event('input', { bubbles: true }))
    }
  }
}

function onDiffAccept(diffId: string) { void diffId }
function onDiffReject(diffId: string) { void diffId }
function onDiffAsk(diffId: string) { void diffId }

// ── 底栏 ──
const wordCount = ref(0)
const saveStatus = ref('就绪')
const foreshadowWarnings = ref<{ id: string; label: string; message: string }[]>([])

async function fetchSuggestions() {
  if (!novelId.value) return
  try {
    const { data } = await getSuggestions(novelId.value)
    const suggestions: WritingSuggestion[] = data.suggestions || []
    foreshadowWarnings.value = suggestions
      .filter((s: WritingSuggestion) => s.type === 'foreshadow_stale')
      .map((s: WritingSuggestion) => ({
        id: s.type + '_' + (s as any).foreshadow_id,
        label: (s as any).label || s.message?.slice(0, 20) || '伏笔警告',
        message: s.message || '',
      }))
  } catch { /* silent */ }
}

watch(novelId, (id) => {
  if (id) fetchSuggestions()
})

onMounted(() => {
  if (novelId.value) fetchSuggestions()
})

// ── 面板拖拽 ──
const chatWidth = ref(340)
let isResizing = false

function startResize(e: MouseEvent) {
  e.preventDefault()
  isResizing = true
  const startX = e.clientX
  const startW = chatWidth.value
  let rafId = 0

  const onMove = (ev: MouseEvent) => {
    if (!isResizing) return
    const delta = startX - ev.clientX
    const pendingW = Math.max(220, Math.min(600, startW + delta))
    if (!rafId) {
      rafId = requestAnimationFrame(() => {
        chatWidth.value = pendingW
        rafId = 0
      })
    }
  }
  const onUp = () => {
    isResizing = false
    if (rafId) cancelAnimationFrame(rafId)
    document.removeEventListener('mousemove', onMove)
    document.removeEventListener('mouseup', onUp)
    document.body.classList.remove('cwv-resizing')
  }
  document.body.classList.add('cwv-resizing')
  document.addEventListener('mousemove', onMove)
  document.addEventListener('mouseup', onUp)
}
</script>

<style scoped>
.cwv-root {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--shuxia-bg-base);
  color: var(--shuxia-text-primary);
}
.cwv-body {
  flex: 1;
  display: flex;
  min-height: 0;
}
.cwv-editor {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.cwv-editor-tabs {
  display: flex;
  align-items: center;
  height: 32px;
  padding: 0 12px;
  background: var(--shuxia-bg-code);
  border-bottom: 1px solid var(--shuxia-border);
  flex-shrink: 0;
}
.cwv-editor-tab {
  font-size: 12px;
  color: var(--shuxia-accent);
  font-weight: 600;
  padding: 0 10px;
  height: 26px;
  display: flex;
  align-items: center;
  border-bottom: 2px solid var(--shuxia-accent);
}
.cwv-editor-content {
  flex: 1;
  overflow: hidden;
  min-height: 0;
}
.cwv-resize-handle {
  width: 4px;
  flex-shrink: 0;
  background: transparent;
  cursor: col-resize;
  transition: background var(--shuxia-transition-fast);
  z-index: 10;
}
.cwv-resize-handle:hover {
  background: var(--shuxia-accent);
}
.cwv-chat {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  border-left: 1px solid var(--shuxia-border);
}
.cwv-chat-header {
  height: 32px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  padding: 0 10px;
  border-bottom: 1px solid var(--shuxia-divider);
  user-select: none;
}
.cwv-chat-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
}
.cwv-chat-content {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
/* StatusBar */
.cwv-statusbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 24px;
  flex-shrink: 0;
  padding: 0 12px;
  background: var(--shuxia-bg-code);
  border-top: 1px solid var(--shuxia-border);
  font-size: 11px;
  color: var(--shuxia-text-muted);
  user-select: none;
}
.cwv-sb-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.cwv-sb-item {
  display: flex;
  align-items: center;
  gap: 4px;
}
.cwv-sb-warn {
  color: var(--shuxia-warning);
  cursor: default;
}
.cwv-sb-right {
  display: flex;
  align-items: center;
  gap: 8px;
}
.cwv-sb-save {
  color: var(--shuxia-success);
}
</style>
