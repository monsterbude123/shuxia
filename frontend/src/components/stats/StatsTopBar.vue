<template>
  <div v-if="loading" class="stats-bar">
    <n-spin size="small" />
  </div>
  <div v-else class="stats-bar">
    <!-- 左侧：返回 + 标题 -->
    <div class="stats-bar-left">
      <n-button text size="small" @click="$emit('back')">
        <template #icon><n-icon :size="16"><arrow-left-icon /></n-icon></template>
        Novels
      </n-button>
      <n-divider vertical />
      <span class="bar-title">{{ title }}</span>
    </div>

    <!-- 中间：统计 -->
    <div class="stats-bar-center">
      <div v-for="stat in stats" :key="stat.key" class="stat-item">
        <n-tooltip trigger="hover" :show-arrow="false">
          <template #trigger>
            <div class="stat-content">
              <span class="stat-value">{{ stat.value }}</span>
              <span class="stat-label">{{ stat.label }}</span>
            </div>
          </template>
          {{ stat.tooltip }}
        </n-tooltip>
      </div>
    </div>

    <!-- 右侧：操作 -->
    <div class="stats-bar-right">
      <n-tag v-if="writing" size="small" type="warning">生成中...</n-tag>
      <n-dropdown trigger="click" placement="bottom-end" :options="exportOpts" @select="handleExport">
        <n-button quaternary size="small">导出 ▾</n-button>
      </n-dropdown>
      <n-button quaternary size="small" @click="$emit('open-settings')">⚙</n-button>
    </div>
  </div>
</template>

<script setup lang="ts">

import { NIcon } from "naive-ui"
import { ArrowLeft } from "lucide-vue-next"

const props = defineProps<{
  title: string
  loading?: boolean
  writing?: boolean
  stats: { key: string; label: string; value: string | number; tooltip?: string }[]
}>()

defineEmits<{
  back: []
  "open-settings": []
}>()

const arrowLeftIcon = ArrowLeft

const exportOpts = [
  { label: "导出 TXT", key: "txt" },
  { label: "导出 Markdown", key: "md" },
]

function handleExport(key: string) {
  if (!props.stats || props.stats.length === 0) return

  const now = new Date().toISOString().slice(0, 19).replace(/:/g, '-')
  const filename = `${props.title}_${now}`

  let content: string
  let mime: string

  if (key === 'txt') {
    content = `${props.title}\n${'='.repeat(40)}\n\n${props.stats.map(s => `${s.label}: ${s.value}`).join('\n')}`
    mime = 'text/plain'
  } else {
    // Markdown
    content = `# ${props.title}\n\n| 指标 | 数值 |\n|------|------|\n${props.stats.map(s => `| ${s.label} | ${s.value} |`).join('\n')}`
    mime = 'text/markdown'
  }

  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${filename}.${key}`
  a.click()
  URL.revokeObjectURL(url)
}
</script>
