<template>
  <n-collapse
    v-if="dialogueLines.length"
    :default-expanded-names="[]"
    class="cw-dialogue-group"
  >
    <n-collapse-item name="dialogue">
      <template #header>
        <span style="font-size:12px;font-weight:600">对话分析</span>
        <n-tag size="tiny" :bordered="false" type="info" round style="margin-left:6px">
          {{ dialogueLines.length }} 条
        </n-tag>
      </template>
      <div class="cw-dialogue-list">
        <div
          v-for="(dl, i) in dialogueLines.slice(0, 8)"
          :key="i"
          class="cw-dialogue-item"
        >
          <span class="cw-dl-line">L{{ dl.line }}</span>
          <span class="cw-dl-text">{{ dl.text }}</span>
          <n-tag size="tiny" :bordered="false" :type="dl.power==='高'?'error':dl.power==='低'?'info':'default'" round>P:{{ dl.power }}</n-tag>
          <n-tag size="tiny" :bordered="false" :type="dl.emotion==='+'?'success':dl.emotion==='-'?'warning':'default'" round>E:{{ dl.emotion }}</n-tag>
          <n-tag size="tiny" :bordered="false" :type="dl.info==='高'?'success':'default'" round>I:{{ dl.info }}</n-tag>
        </div>
      </div>
      <div v-if="stats" class="cw-dialogue-stats">
        <n-text depth="3" style="font-size:10px">{{ stats }}</n-text>
      </div>
    </n-collapse-item>
  </n-collapse>
</template>

<script setup lang="ts">
import { NCollapse, NCollapseItem, NTag, NText } from 'naive-ui'

interface DialogueLine {
  text: string
  power: string
  emotion: string
  info: string
  line: number
}

interface Props {
  dialogueLines: DialogueLine[]
  stats: string
}

defineProps<Props>()
</script>

<style scoped>
.cw-dialogue-group {
  background: var(--shuxia-bg-surface);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
  overflow: hidden;
  font-size: 11px;
}

.cw-dialogue-group :deep(.n-collapse-item__header) {
  padding: 8px 12px;
  font-size: 12px;
}

.cw-dialogue-group :deep(.n-collapse-item__content-inner) {
  padding: 0 12px 10px;
}

.cw-dialogue-list {
  max-height: 240px;
  overflow-y: auto;
}

.cw-dialogue-item {
  display: flex;
  align-items: center;
  gap: 3px;
  padding: 2px 0;
  font-size: 10px;
  border-bottom: 1px solid var(--shuxia-divider);
}

.cw-dl-line {
  font-family: var(--shuxia-font-mono);
  color: var(--shuxia-text-muted);
  width: 20px;
  flex-shrink: 0;
}

.cw-dl-text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--shuxia-text-secondary);
}

.cw-dialogue-stats {
  margin-top: 4px;
  padding: 4px;
  background: var(--shuxia-bg-base);
  border-radius: 4px;
}
</style>
