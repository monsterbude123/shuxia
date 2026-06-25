<script setup lang="ts">
import { NButton, NIcon } from "naive-ui"
import { Home } from "lucide-vue-next"

defineProps<{
  items: { label: string; path?: string }[]
}>()

const emit = defineEmits<{
  (e: "click", path: string): void
}>()
</script>

<template>
  <div class="breadcrumb">
    <n-button text size="small" class="bc-home" @click="emit('click', '/')">
      <template #icon><n-icon :size="16"><Home /></n-icon></template>
    </n-button>
    <span v-for="(item, i) in items" :key="i" class="bc-item">
      <span class="bc-sep">/</span>
      <n-button
        v-if="item.path && i < items.length - 1"
        text
        size="small"
        @click="emit('click', item.path!)"
      >{{ item.label }}</n-button>
      <span v-else class="bc-current">{{ item.label }}</span>
    </span>
  </div>
</template>

<style scoped>
.breadcrumb {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 0 0 8px 0;
  font-size: 13px;
  flex-wrap: wrap;
}
.bc-home {
  padding: 2px 4px;
}
.bc-sep {
  color: var(--shuxia-text-muted);
  margin: 0 2px;
}
.bc-current {
  color: var(--shuxia-text-secondary);
  font-weight: 500;
}
</style>
