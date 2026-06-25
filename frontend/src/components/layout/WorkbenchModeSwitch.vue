<template>
  <div class="mode-switch">
    <span class="mode-switch-label" :class="{ active: currentMode === 'convenience' }" @click="setMode('convenience')">
      便利模式
    </span>
    <n-switch
      :value="currentMode === 'expert'"
      :rail-style="railStyle"
      @update:value="onToggle"
    />
    <span class="mode-switch-label" :class="{ active: currentMode === 'expert' }" @click="setMode('expert')">
      专家模式
    </span>
  </div>
</template>

<script setup lang="ts">
import { NSwitch } from 'naive-ui'
import type { CSSProperties } from 'vue'
import { useWorkbenchMode } from '@/composables/useWorkbenchMode'

const { currentMode, toggleMode, setMode } = useWorkbenchMode()

function onToggle() {
  toggleMode()
}

function railStyle({ focused, checked }: { focused: boolean; checked: boolean }): CSSProperties {
  return {
    background: checked ? 'var(--shuxia-accent)' : 'var(--shuxia-text-muted)',
    boxShadow: focused ? '0 0 0 2px var(--shuxia-accent-soft)' : 'none',
  }
}
</script>

<style scoped>
.mode-switch {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.mode-switch-label {
  font-size: 12px;
  color: var(--shuxia-text-muted);
  cursor: pointer;
  user-select: none;
  transition: color var(--shuxia-transition-fast);
}
.mode-switch-label:hover {
  color: var(--shuxia-text-secondary);
}
.mode-switch-label.active {
  color: var(--shuxia-accent);
  font-weight: 600;
}
</style>
