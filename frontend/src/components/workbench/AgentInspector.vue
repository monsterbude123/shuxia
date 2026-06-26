<script setup lang="ts">
import ContextInspector from '@/components/workbench/ContextInspector.vue'

defineProps<{ readOnly?: boolean }>()
</script>

<template>
  <ContextInspector />
</template>

<style scoped>
/* AgentInspector — read-only wrapper over ContextInspector */
</style>
