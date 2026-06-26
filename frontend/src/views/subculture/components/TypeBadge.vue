<template>
  <span
    class="type-badge"
    :class="`type-badge--${props.size}`"
    :style="{ background: cfg.color + '20', color: cfg.color }"
  >
    <n-icon :size="props.size === 'sm' ? 12 : 14" :component="cfg.icon" />
    <span class="type-badge__label">{{ cfg.label }}</span>
  </span>
</template>

<script setup lang="ts">
/**
 * TypeBadge — 亚文化条目类型徽章 (D5)
 *
 * 色盲可达性三重冗余：颜色 + 图标 + 文字（spec L4-212 scenario "色盲可达性"）。
 * 配色来自 typeBadgeConfig.ts 单一来源，保证 KPI 卡 / chip 行 / 详情头一致。
 *
 * Props:
 *   - type: 5 类型之一；null/未知 → 灰色 "未知"
 *   - size: 'sm' (chip 内联) | 'md' (卡片默认)
 */
import { computed } from 'vue'
import { NIcon } from 'naive-ui'
import { getBadgeConfig } from '../constants/typeBadgeConfig'

const props = defineProps({
  type: {
    type: String,
    default: null,
  },
  size: {
    type: String,
    default: 'md',
    validator: (v: string) => v === 'sm' || v === 'md',
  },
})

const cfg = computed(() => getBadgeConfig(props.type))
</script>

<style scoped>
.type-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 9999px;
  font-weight: 500;
  line-height: 1.4;
  white-space: nowrap;
}

.type-badge--sm {
  font-size: 11px;
  padding: 1px 6px;
}

.type-badge--md {
  font-size: 12px;
  padding: 2px 8px;
}

.type-badge__label {
  font-family: var(--shuxia-font-mono, inherit);
}
</style>
