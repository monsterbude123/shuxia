<template>
  <div class="pt-root">
    <div class="pt-label">快捷操作</div>
    <div class="pt-cards">
      <button
        v-for="preset in presets"
        :key="preset.id"
        class="pt-card"
        @click="$emit('select', preset.prompt)"
      >
        {{ preset.label }}
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { WRITING_PRESETS } from '@/config/writingPresets'

defineEmits<{
  (e: 'select', prompt: string): void
}>()

const presets = WRITING_PRESETS
</script>

<style scoped>
.pt-root {
  padding: 8px 10px 4px;
  border-bottom: 1px solid var(--shuxia-divider);
}
.pt-label {
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--shuxia-text-muted);
  margin-bottom: 6px;
}
.pt-cards {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.pt-card {
  padding: 4px 10px;
  font-size: 11px;
  background: var(--shuxia-bg-elevated);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-xs);
  color: var(--shuxia-text-secondary);
  cursor: pointer;
  transition: all var(--shuxia-transition-fast);
  white-space: nowrap;
}
.pt-card:hover {
  color: var(--shuxia-accent);
  border-color: var(--shuxia-accent-border);
  background: var(--shuxia-accent-soft);
}
</style>
