<template>
  <div class="ds-inline" :class="`ds-inline--${diff.type}`" :data-streaming="streaming">
    <!-- 原文（删除/修改的旧文本） -->
    <span v-if="diff.original" class="ds-inline-seg ds-inline-del">
      <span class="ds-inline-tag">原文</span>
      <span class="ds-inline-text">{{ diff.original }}</span>
    </span>

    <!-- 建议文本（新增/修改后的新文本） -->
    <span class="ds-inline-seg ds-inline-add">
      <span class="ds-inline-tag">{{ typeLabel }}</span>
      <span class="ds-inline-text">{{ diff.suggestion }}</span>
      <span v-if="streaming" class="ds-inline-cursor" aria-hidden="true">▋</span>
    </span>

    <!-- 操作按钮：仅流式结束 + 未处理 + 未禁用时显示 -->
    <span
      v-if="!streaming && diff.accepted === null && !disabled"
      class="ds-inline-actions"
    >
      <n-button size="tiny" type="success" ghost @click="$emit('accept', diff.id)" title="接受">
        ✔
      </n-button>
      <n-button size="tiny" type="error" ghost @click="$emit('reject', diff.id)" title="拒绝">
        ✖
      </n-button>
    </span>

    <!-- 已处理状态标记 -->
    <span
      v-else-if="diff.accepted !== null"
      class="ds-inline-resolved"
      :class="diff.accepted ? 'is-accepted' : 'is-rejected'"
    >
      {{ diff.accepted ? '已接受' : '已拒绝' }}
    </span>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue"
import { NButton } from "naive-ui"
import type { DiffSuggestion } from "@/stores/taskPanel"

const props = withDefaults(
  defineProps<{
    diff: DiffSuggestion
    /** 是否处于流式输出中（true 时不显示接受/拒绝按钮，显示光标） */
    streaming?: boolean
    disabled?: boolean
  }>(),
  { streaming: false, disabled: false },
)

defineEmits<{
  (e: "accept", id: string): void
  (e: "reject", id: string): void
}>()

const typeLabel = computed(() => {
  const map: Record<string, string> = {
    add: "+ 新增",
    remove: "- 删除",
    modify: "~ 修改",
  }
  return map[props.diff.type] || props.diff.type
})
</script>

<style scoped>
/* ── 内联 diff 容器 ── */
.ds-inline {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 4px 8px;
  padding: 6px 8px;
  margin: 4px 0;
  border-left: 3px solid transparent;
  border-radius: var(--shuxia-radius-sm, 4px);
  font-size: 13px;
  line-height: 1.6;
  background: var(--shuxia-bg-muted);
}

/* 类型色：绿/红/黄 */
.ds-inline--add    { border-left-color: var(--shuxia-success); }
.ds-inline--remove { border-left-color: var(--shuxia-error);   }
.ds-inline--modify { border-left-color: var(--shuxia-warning); }

/* 流式态：轻微高亮容器 */
.ds-inline[data-streaming="true"] {
  background: color-mix(in srgb, var(--shuxia-accent) 6%, var(--shuxia-bg-muted));
}

/* ── 段落片段（原文/建议） ── */
.ds-inline-seg {
  display: inline-flex;
  align-items: baseline;
  gap: 4px;
  padding: 2px 6px;
  border-radius: 3px;
  max-width: 100%;
}

.ds-inline-del {
  background: color-mix(in srgb, var(--shuxia-error) 14%, transparent);
  text-decoration: line-through;
  text-decoration-color: color-mix(in srgb, var(--shuxia-error) 70%, transparent);
}

.ds-inline-add {
  background: color-mix(in srgb, var(--shuxia-success) 14%, transparent);
}

/* 片段标签 */
.ds-inline-tag {
  font-size: 10px;
  font-weight: 600;
  padding: 0 4px;
  border-radius: 2px;
  background: var(--shuxia-bg-elevated);
  color: var(--shuxia-text-muted);
  flex-shrink: 0;
  user-select: none;
}

.ds-inline-text {
  color: var(--shuxia-text-primary);
  white-space: pre-wrap;
  word-break: break-word;
}

/* ── 流式光标 ── */
.ds-inline-cursor {
  display: inline-block;
  margin-left: 1px;
  color: var(--shuxia-accent);
  font-weight: 700;
  animation: ds-blink 1s steps(2, start) infinite;
}

@keyframes ds-blink {
  to { visibility: hidden; }
}

/* ── 操作按钮 ── */
.ds-inline-actions {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  flex-shrink: 0;
}

/* ── 已处理标记 ── */
.ds-inline-resolved {
  font-size: 10px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 3px;
  flex-shrink: 0;
  align-self: center;
}

.ds-inline-resolved.is-accepted {
  background: color-mix(in srgb, var(--shuxia-success) 20%, transparent);
  color: var(--shuxia-success);
}

.ds-inline-resolved.is-rejected {
  background: color-mix(in srgb, var(--shuxia-error) 20%, transparent);
  color: var(--shuxia-error);
}
</style>
