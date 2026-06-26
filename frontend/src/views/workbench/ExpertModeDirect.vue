<template>
  <div class="emd-root">
    <header class="emd-topbar">
      <span class="emd-title">专家工作台</span>
      <n-button
        v-if="effectiveNovelId"
        text
        size="small"
        @click="router.push('/writing/' + effectiveNovelId + '/home')"
      >写作概览</n-button>
      <n-button
        v-else
        text
        size="small"
        @click="router.push('/writing/novels')"
      >选择作品</n-button>
      <div class="emd-spacer" />
      <WorkbenchModeSwitch />
    </header>
    <div class="emd-view">
      <WorkbenchLayoutUnified />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NButton } from 'naive-ui'
import WorkbenchModeSwitch from '@/components/layout/WorkbenchModeSwitch.vue'
import WorkbenchLayoutUnified from '@/layouts/WorkbenchLayoutUnified.vue'
import { useWorkbenchMode } from '@/composables/useWorkbenchMode'

const route = useRoute()
const router = useRouter()
const { setMode } = useWorkbenchMode()

// 优先从路由参数取；缺失时回退到 localStorage 最后访问的 novelId
const fallbackNovelId = ref<string>('')
const routeNovelId = computed(() => route.params.novelId as string | undefined)
const effectiveNovelId = computed(() => routeNovelId.value || fallbackNovelId.value)

onMounted(() => {
  setMode('expert')
  if (!routeNovelId.value) {
    try {
      fallbackNovelId.value = localStorage.getItem('shuxia-last-novel-id') || ''
    } catch { /* localStorage may be unavailable */ }
  }
})
</script>

<style scoped>
.emd-root {
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--shuxia-bg-base);
  color: var(--shuxia-text-primary);
}
.emd-topbar {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 36px;
  flex-shrink: 0;
  padding: 0 12px;
  background: var(--shuxia-bg-code);
  border-bottom: 1px solid var(--shuxia-border);
}
.emd-title {
  font-family: var(--shuxia-font-mono);
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
}
.emd-spacer {
  flex: 1;
}
.emd-view {
  flex: 1;
  overflow: hidden;
}
.emd-view :deep(.unified-layout) {
  height: 100%;
}
</style>
