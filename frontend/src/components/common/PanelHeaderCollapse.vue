<script setup lang="ts">
import { NButton, NIcon } from 'naive-ui'
import { ChevronLeft, ChevronRight, ChevronUp, ChevronDown } from 'lucide-vue-next'

const props = withDefaults(defineProps<{
  collapsed: boolean
  side?: 'left' | 'right' | 'bottom'
  title?: string
}>(), {
  side: 'left',
  title: '',
})

const emit = defineEmits<{
  (e: 'toggle'): void
}>()
</script>

<template>
  <div class="panel-header-collapse">
    <span v-if="title" class="header-title">{{ title }}</span>
    <NButton text size="small" :aria-label="collapsed ? '展开面板' : '折叠面板'" @click="emit('toggle')">
      <template #icon>
        <NIcon>
          <ChevronLeft v-if="!collapsed && side === 'left'" :size="14" />
          <ChevronRight v-else-if="collapsed && side === 'left'" :size="14" />
          <ChevronRight v-else-if="!collapsed && side === 'right'" :size="14" />
          <ChevronLeft v-else-if="collapsed && side === 'right'" :size="14" />
          <ChevronDown v-else-if="!collapsed && side === 'bottom'" :size="14" />
          <ChevronUp v-else-if="collapsed && side === 'bottom'" :size="14" />
          <ChevronRight v-else :size="14" />
        </NIcon>
      </template>
    </NButton>
  </div>
</template>

<style scoped>
.panel-header-collapse {
  display: flex;
  align-items: center;
  gap: 6px;
}

.header-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
  white-space: nowrap;
}
</style>
