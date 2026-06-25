<template>
  <div class="mode-tabs">
    <button
      v-for="mode in modes"
      :key="mode.id"
      class="mode-tab"
      :class="{ active: activeMode === mode.id }"
      @click="selectMode(mode.id)"
    >
      <span class="mode-icon">{{ mode.icon }}</span>
      <span class="mode-label">{{ mode.label }}</span>
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

interface Mode {
  id: string
  label: string
  icon: string
}

const modes: Mode[] = [
  { id: 'follow', label: '实时跟随', icon: '' },
  { id: 'agent', label: '智能体', icon: '🤖' },
  { id: 'editor', label: '编辑器', icon: '📝' },
  { id: 'code', label: '代码', icon: '💻' },
  { id: 'doc', label: '文档', icon: '' },
  { id: 'settings', label: '设置', icon: '⚙' },
  { id: 'browser', label: '浏览器', icon: '🌐' },
  { id: 'mcp', label: 'MCP', icon: '🔌' },
  { id: 'terminal', label: '终端', icon: '⌨' },
]

const props = defineProps<{ modelValue?: string }>()
const emit = defineEmits<{
  'update:modelValue': [mode: string]
  'mode-change': [mode: string]
}>()

const activeMode = ref(props.modelValue ?? 'editor')

function selectMode(modeId: string) {
  activeMode.value = modeId
  emit('update:modelValue', modeId)
  emit('mode-change', modeId)
}
</script>

<style scoped>
.mode-tabs {
  display: flex;
  align-items: center;
  gap: 2px;
  height: 100%;
  padding: 0 8px;
}

.mode-tab {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 12px;
  height: 28px;
  background: transparent;
  border: none;
  border-radius: var(--shuxia-radius-xs);
  color: var(--shuxia-text-muted);
  font-size: 12px;
  cursor: pointer;
  transition: all var(--shuxia-transition-fast);
  white-space: nowrap;
}

.mode-tab:hover {
  background: var(--shuxia-bg-hover);
  color: var(--shuxia-text-primary);
}

.mode-tab.active {
  background: var(--shuxia-accent-soft);
  color: var(--shuxia-accent);
}

.mode-icon {
  font-size: 14px;
}

.mode-label {
  font-weight: 500;
}
</style>
