<template>
  <div class="tc-root" :class="'tc--' + toolCall.status">
    <!-- 头部 -->
    <div class="tc-header" @click="toggleExpand">
      <!-- 状态图标 -->
      <span class="tc-status-icon">
        <span v-if="toolCall.status === 'pending'" class="tc-icon-pending">🔧</span>
        <span v-else-if="toolCall.status === 'running'" class="tc-icon-running">⏳</span>
        <span v-else-if="toolCall.status === 'done'" class="tc-icon-done">✅</span>
        <span v-else-if="toolCall.status === 'error'" class="tc-icon-error">❌</span>
      </span>

      <!-- 工具名 -->
      <span class="tc-name">{{ toolCall.toolName }}</span>

      <!-- 状态标签 -->
      <n-tag
        :type="statusTagType"
        :bordered="false"
        size="tiny"
        class="tc-status-tag"
      >
        {{ statusLabel }}
      </n-tag>

      <!-- 耗时（仅 done / error） -->
      <span v-if="toolCall.duration != null && (toolCall.status === 'done' || toolCall.status === 'error')" class="tc-duration">
        ({{ formatDuration(toolCall.duration) }})
      </span>

      <!-- 折叠箭头 -->
      <span class="tc-expand-arrow" :class="{ 'tc-expand-arrow--open': expanded }">▼</span>
    </div>

    <!-- 详情区（可折叠） -->
    <div v-if="expanded" class="tc-detail">
      <!-- 运行中进度 -->
      <div v-if="toolCall.status === 'running'" class="tc-progress-row">
        <n-progress
          type="line"
          :percentage="0"
          :indicator-placement="'inside'"
          :height="4"
          :border-radius="2"
          :color="'var(--shuxia-warning)'"
          :processing="true"
        />
      </div>

      <!-- 输入摘要 -->
      <div v-if="toolCall.input" class="tc-field">
        <n-text depth="3" class="tc-field-label">输入:</n-text>
        <n-text class="tc-field-value">{{ toolCall.input }}</n-text>
      </div>

      <!-- 输出摘要（done） -->
      <div v-if="toolCall.status === 'done' && toolCall.output" class="tc-field">
        <n-text depth="3" class="tc-field-label">输出:</n-text>
        <n-text class="tc-field-value">{{ toolCall.output }}</n-text>
      </div>

      <!-- 错误信息（error） -->
      <div v-if="toolCall.status === 'error' && toolCall.error" class="tc-field tc-field--error">
        <n-text depth="3" class="tc-field-label">错误:</n-text>
        <n-text class="tc-field-value">{{ toolCall.error }}</n-text>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue"
import { NTag, NText, NProgress } from "naive-ui"

// --- Types ---
export interface ToolCall {
  id: string
  toolName: string
  status: "pending" | "running" | "done" | "error"
  input?: string
  output?: string
  duration?: number
  error?: string
}

// --- Props ---
const props = withDefaults(defineProps<{
  toolCall: ToolCall
  collapsed?: boolean
}>(), {
  collapsed: true,
})

// --- State ---
const expanded = ref(!props.collapsed)

function toggleExpand() {
  expanded.value = !expanded.value
}

// --- Computed ---
const statusTagType = computed<"default" | "info" | "success" | "warning" | "error">(() => {
  switch (props.toolCall.status) {
    case "pending": return "default"
    case "running": return "warning"
    case "done": return "success"
    case "error": return "error"
    default: return "default"
  }
})

const statusLabel = computed(() => {
  switch (props.toolCall.status) {
    case "pending": return "等待中"
    case "running": return "执行中..."
    case "done": return "完成"
    case "error": return "失败"
    default: return ""
  }
})

// --- Helpers ---
function formatDuration(ms: number): string {
  if (ms < 1000) return ms + "ms"
  return (ms / 1000).toFixed(1) + "s"
}
</script>

<style scoped>
.tc-root {
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm);
  background: var(--shuxia-bg-elevated);
  overflow: hidden;
  transition: border-color var(--shuxia-transition-fast);
  margin: 4px 0;
}

.tc--running {
  border-color: var(--shuxia-warning);
}

.tc--error {
  border-color: var(--shuxia-error);
}

.tc--done {
  border-color: var(--shuxia-success);
}

/* ── 头部 ── */
.tc-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 5px 8px;
  cursor: pointer;
  user-select: none;
  min-height: 28px;
}

.tc-header:hover {
  background: var(--shuxia-accent-soft);
}

.tc-status-icon {
  font-size: 12px;
  line-height: 1;
  flex-shrink: 0;
}

.tc-icon-running {
  animation: tc-pulse 1.2s ease-in-out infinite;
}

@keyframes tc-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.tc-name {
  font-size: 11px;
  font-weight: 600;
  font-family: var(--shuxia-font-mono);
  color: var(--shuxia-text-primary);
  flex: 0 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tc-status-tag {
  flex-shrink: 0;
  font-size: 10px !important;
}

.tc-duration {
  font-size: 10px;
  color: var(--shuxia-text-muted);
  font-family: var(--shuxia-font-mono);
  flex-shrink: 0;
}

.tc-expand-arrow {
  font-size: 8px;
  color: var(--shuxia-text-muted);
  margin-left: auto;
  flex-shrink: 0;
  transition: transform var(--shuxia-transition-fast);
}

.tc-expand-arrow--open {
  transform: rotate(180deg);
}

/* ── 详情区 ── */
.tc-detail {
  border-top: 1px solid var(--shuxia-divider);
  padding: 4px 8px 6px;
}

.tc-progress-row {
  padding: 2px 0 4px;
}

.tc-field {
  display: flex;
  gap: 6px;
  padding: 1px 0;
  align-items: flex-start;
}

.tc-field--error .tc-field-value {
  color: var(--shuxia-error);
}

.tc-field-label {
  font-size: 10px;
  flex-shrink: 0;
  line-height: 1.4;
}

.tc-field-value {
  font-size: 11px;
  color: var(--shuxia-text-secondary);
  line-height: 1.4;
  word-break: break-word;
  min-width: 0;
}
</style>
