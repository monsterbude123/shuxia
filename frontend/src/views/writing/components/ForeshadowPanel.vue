<template>
  <div class="fp-root">
    <div class="fp-timeline">
      <div v-for="fs in foreshadows" :key="fs.id || fs.description" class="fp-item" @click="openDetail(fs)">
        <div class="fp-dot" :class="'dot-' + (fs.status || 'planted')"></div>
        <div class="fp-card">
          <div class="fp-card-head">
            <span class="fp-desc">{{ fs.description }}</span>
            <n-tag :type="fsTagType(fs.status || 'planted')" size="tiny" :bordered="false" round>{{ fsStatusLabel(fs.status || 'planted') }}</n-tag>
          </div>
          <div class="fp-meta">
            <span class="fp-chapter">埋设: 第{{ fs.planted_chapter }}章</span>
            <span v-if="fs.trigger_chapter" class="fp-chapter">触发: 第{{ fs.trigger_chapter }}章</span>
            <span v-if="fs.resolved_chapter" class="fp-chapter">回收: 第{{ fs.resolved_chapter }}章</span>
          </div>
        </div>
      </div>
    </div>

    <n-drawer v-model:show="showDrawer" :width="420" placement="right">
      <n-drawer-content v-if="selectedFs" :title="'伏笔详情'">
        <n-space vertical :size="12">
          <n-text>{{ selectedFs.description }}</n-text>
          <n-descriptions label-placement="left" :column="1" size="small" bordered>
            <n-descriptions-item label="埋设章">第{{ selectedFs.planted_chapter }}章</n-descriptions-item>
            <n-descriptions-item v-if="selectedFs.trigger_chapter" label="触发章">第{{ selectedFs.trigger_chapter }}章</n-descriptions-item>
            <n-descriptions-item v-if="selectedFs.resolved_chapter" label="回收章">第{{ selectedFs.resolved_chapter }}章</n-descriptions-item>
            <n-descriptions-item label="状态">{{ fsStatusLabel(selectedFs.status || 'planted') }}</n-descriptions-item>
          </n-descriptions>
        </n-space>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue"

defineProps<{ foreshadows: any[]; novelId: string }>()

const showDrawer = ref(false)
const selectedFs = ref<any>(null)

function fsTagType(s: string): "info" | "success" | "warning" | "default" {
  const m: Record<string, "info" | "success" | "warning" | "default"> = { planted: "info", triggered: "warning", resolved: "success" }
  return m[s] || "default"
}
function fsStatusLabel(s: string): string {
  const m: Record<string, string> = { planted: "已埋设", triggered: "已触发", resolved: "已回收" }
  return m[s] || s
}
function openDetail(fs: any) {
  selectedFs.value = fs; showDrawer.value = true
}
</script>

<style scoped>
.fp-root { height: 100%; overflow-y: auto; }
.fp-timeline { display: flex; flex-direction: column; position: relative; padding-left: 24px; }
.fp-timeline::before { content: ''; position: absolute; left: 5px; top: 0; bottom: 0; width: 2px; background: var(--shuxia-border); }
.fp-item { display: flex; cursor: pointer; align-items: flex-start; gap: 16px; margin-bottom: 16px; }
.fp-dot { width: 12px; height: 12px; border-radius: 50%; flex-shrink: 0; margin-top: 6px; margin-left: -29px; border: 2px solid var(--shuxia-bg-surface); z-index: 1; }
.dot-planted { background: var(--shuxia-info); }
.dot-triggered { background: var(--shuxia-warning); }
.dot-resolved { background: var(--shuxia-success); }
.fp-card { flex: 1; min-width: 0; padding: 12px 14px; background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md); }
.fp-card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; margin-bottom: 6px; }
.fp-desc { font-size: 14px; font-weight: 500; color: var(--shuxia-text-primary); line-height: 1.5; flex: 1; }
.fp-meta { display: flex; gap: 12px; flex-wrap: wrap; }
.fp-chapter { font-size: 11px; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-muted); }
</style>
