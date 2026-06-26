<template>
  <div class="dwr-root">
    <header class="dwr-topbar">
      <span class="dwr-title">写作工作台</span>
      <span class="dwr-novel-id">{{ novelTitle || '请选择作品' }}</span>
      <n-button
        v-if="novelId"
        text
        size="small"
        @click="router.push('/writing/' + novelId + '/home')"
      >写作概览</n-button>
      <div class="dwr-spacer" />
      <WorkbenchModeSwitch />
    </header>
    <div class="dwr-view">
      <ConvenienceWritingView v-if="currentMode === 'convenience'" />
      <WorkbenchLayoutUnified v-else />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NButton } from 'naive-ui'
import { useWorkbenchMode } from '@/composables/useWorkbenchMode'
import WorkbenchModeSwitch from '@/components/layout/WorkbenchModeSwitch.vue'
import ConvenienceWritingView from '@/views/writing/ConvenienceWritingView.vue'
import WorkbenchLayoutUnified from '@/layouts/WorkbenchLayoutUnified.vue'
import * as writingApi from '@/api/writing'

const route = useRoute()
const router = useRouter()
const { currentMode } = useWorkbenchMode()
const novelId = computed(() => route.params.novelId as string)
const novelTitle = ref('')

onMounted(async () => {
  if (!novelId.value) return
  try {
    const { data } = await writingApi.getNovelContext(novelId.value)
    novelTitle.value = data?.title || ''
  } catch { /* silent — fallback to '请选择作品' */ }
})
</script>

<style scoped>
.dwr-root {
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--shuxia-bg-base);
  color: var(--shuxia-text-primary);
}
.dwr-topbar {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 36px;
  flex-shrink: 0;
  padding: 0 12px;
  background: var(--shuxia-bg-code);
  border-bottom: 1px solid var(--shuxia-border);
}
.dwr-title {
  font-family: var(--shuxia-font-mono);
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
}
.dwr-novel-id {
  font-size: 11px;
  color: var(--shuxia-text-muted);
  font-family: var(--shuxia-font-mono);
  max-width: 160px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.dwr-spacer {
  flex: 1;
}
.dwr-view {
  flex: 1;
  overflow: hidden;
}
/* Override WorkbenchLayoutUnified's 100vh to fill parent */
.dwr-view :deep(.unified-layout) {
  height: 100%;
}
</style>
