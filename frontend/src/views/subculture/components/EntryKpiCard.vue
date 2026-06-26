<template>
  <div
    class="kpi-card"
    :class="{ 'kpi-card--selected': props.selected }"
    @click="onClickCard"
  >
    <!-- 左上角：复选框（selectable=true 时） + 类型徽章 -->
    <div class="kpi-card__header">
      <n-checkbox
        v-if="props.selectable"
        :checked="props.selected"
        @update:checked="onToggleSelect"
        @click.stop
      />
      <TypeBadge :type="props.entry.type" size="sm" />
    </div>

    <!-- 主标题：entry.name（大字号加粗） -->
    <div class="kpi-card__title">{{ props.entry.name }}</div>

    <!-- 次行：来源包徽章 -->
    <div class="kpi-card__source">
      <span
        v-if="props.entry.source_package_id"
        class="kpi-card__package-badge"
        @click.stop="onSelectPackage"
      >
        <n-icon :size="10"><Package /></n-icon>
        <span class="kpi-card__package-name">{{ packageName }}</span>
      </span>
      <span v-else class="kpi-card__manual-badge">
        <n-icon :size="10"><Edit /></n-icon>
        <span>手工</span>
      </span>
    </div>

    <!-- 右下角：引用次数 sparkline + 数字 -->
    <div class="kpi-card__metric">
      <n-tooltip>
        <template #trigger>
          <div class="kpi-card__sparkline">
            <!-- 引用次数 > 0 时显示 SVG 折线 sparkline（单点静态） -->
            <svg
              v-if="referencedCount > 0"
              width="40"
              height="16"
              viewBox="0 0 40 16"
              class="kpi-card__sparkline-svg"
            >
              <polyline
                points="2,12 10,8 18,10 26,4 38,6"
                fill="none"
                :stroke="accentColor"
                stroke-width="1.5"
              />
            </svg>
            <!-- 引用次数 = 0 时显示灰色横线（占位 sparkline） -->
            <svg
              v-else
              width="40"
              height="16"
              viewBox="0 0 40 16"
              class="kpi-card__sparkline-empty"
            >
              <line
                x1="2"
                y1="8"
                x2="38"
                y2="8"
                stroke="#9CA3AF"
                stroke-width="1.5"
                stroke-dasharray="3,2"
              />
            </svg>
          </div>
        </template>
        <span v-if="referencedCount === 0">该条目尚未被任何文档引用</span>
        <span v-else>已被 {{ referencedCount }} 个文档引用</span>
      </n-tooltip>
      <span class="kpi-card__count">{{ referencedCount }}</span>
    </div>

    <!-- 底栏：相对时间 -->
    <div class="kpi-card__footer">
      <n-icon :size="10"><Clock /></n-icon>
      <span class="kpi-card__time">{{ relativeTime }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * EntryKpiCard — 中栏 KPI 卡片（P4.2, spec L4-212）
 *
 * 信息层级（Data-Dense Dashboard 风格）：
 *  - 左上角：复选框（selectable） + TypeBadge（D5 复用）
 *  - 主标题：entry.name（大字号加粗）
 *  - 次行：来源包徽章（包名 / "手工"）
 *  - 右下角：引用次数 sparkline + 数字（≥ 20px）
 *  - 底栏：entry.updated_at 相对时间
 *
 * 引用次数 sparkline（Q2 不动后端）：
 *  - > 0：SVG 折线静态绘制（单点）
 *  - = 0：灰色横线 + tooltip"该条目尚未被任何文档引用"
 *  - 缺失：?? 0 回退
 *
 * 选中态：紫色左边框 + 浅紫背景
 * hover 态：浅灰背景
 * 复选框：selectable=true 时显示，@click.stop 阻止冒泡
 *
 * 关联 spec: L4-212 全部 scenario
 * 关联决策: design.md D5
 */
import { computed } from 'vue'
import { NIcon, NCheckbox, NTooltip } from 'naive-ui'
import { Package, Edit, Clock } from 'lucide-vue-next'
import TypeBadge from './TypeBadge.vue'
import { getBadgeConfig } from '../constants/typeBadgeConfig'
import type { SubcultureLibraryItem } from '../../../api/subcultureLibrary'

const props = defineProps<{
  /** 条目对象 */
  entry: SubcultureLibraryItem
  /** 是否选中（紫色左边框 + 浅紫背景） */
  selected?: boolean
  /** 是否可多选（渲染复选框） */
  selectable?: boolean
  /** 引用次数（缺失时回退 0，spec "引用次数缺失"） */
  referencedCount?: number | null
  /** 包名映射（source_package_id → 包名），用于来源包徽章显示 */
  packageNameMap?: Record<string, string>
}>()

const emit = defineEmits<{
  /** 点击卡片主体 → 父组件切换右栏详情 */
  click: [entry: SubcultureLibraryItem]
  /** 复选框 toggle → 父组件多选状态管理 */
  'toggle-select': [entry: SubcultureLibraryItem]
  /** 点击来源包徽章 → 父组件触发包筛选（FilterChips setPackage） */
  'filter-package': [packageId: string]
}>()

/** 引用次数（缺失回退 0，spec "引用次数缺失"） */
const referencedCount = computed<number>(() => props.referencedCount ?? 0)

/** 类型主色（用于 sparkline 折线颜色，D5 单一来源） */
const accentColor = computed(() => getBadgeConfig(props.entry.type).color)

/** 来源包名（packageNameMap 查询，无则回退 source_package_id） */
const packageName = computed(() => {
  const id = props.entry.source_package_id
  if (!id) return ''
  return props.packageNameMap?.[id] || id
})

/** 相对时间（"刚刚 / N 分钟前 / N 小时前 / N 天前 / YYYY-MM-DD"） */
const relativeTime = computed(() => {
  const ts = props.entry.updated_at || props.entry.created_at
  if (!ts) return ''
  const date = new Date(ts)
  const now = new Date()
  const diffMs = now.getTime() - date.getTime()
  const diffMin = Math.floor(diffMs / 60000)
  if (diffMin < 1) return '刚刚'
  if (diffMin < 60) return `${diffMin} 分钟前`
  const diffHour = Math.floor(diffMin / 60)
  if (diffHour < 24) return `${diffHour} 小时前`
  const diffDay = Math.floor(diffHour / 24)
  if (diffDay < 30) return `${diffDay} 天前`
  return date.toISOString().slice(0, 10)
})

// ── 交互处理 ──

function onClickCard() {
  emit('click', props.entry)
}

function onToggleSelect(checked: boolean) {
  void checked
  emit('toggle-select', props.entry)
}

function onSelectPackage() {
  const id = props.entry.source_package_id
  if (id) emit('filter-package', id)
}
</script>

<style scoped>
.kpi-card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px 12px;
  background: var(--shuxia-bg-elevated, #fafafa);
  border: 1px solid var(--shuxia-border, #e5e7eb);
  border-left: 3px solid transparent;
  border-radius: var(--shuxia-radius-sm, 6px);
  cursor: pointer;
  transition: background 150ms, border-color 150ms;
}

.kpi-card:hover {
  background: var(--shuxia-bg-hover, #f3f4f6);
}

.kpi-card--selected {
  border-left-color: var(--shuxia-accent, #7c3aed);
  background: var(--shuxia-accent-soft, #faf5ff);
}

.kpi-card__header {
  display: flex;
  align-items: center;
  gap: 6px;
}

.kpi-card__title {
  font-size: 14px;
  font-weight: 600;
  color: var(--shuxia-text-primary, #111827);
  line-height: 1.3;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.kpi-card__source {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--shuxia-text-secondary, #666);
}

.kpi-card__package-badge {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 6px;
  background: var(--shuxia-bg-surface, #ffffff);
  border: 1px solid var(--shuxia-border, #e5e7eb);
  border-radius: 4px;
  cursor: pointer;
}
.kpi-card__package-badge:hover {
  background: var(--shuxia-bg-hover, #f3f4f6);
}
.kpi-card__package-name {
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--shuxia-font-mono, monospace);
}

.kpi-card__manual-badge {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 6px;
  background: var(--shuxia-bg-surface, #f3f4f6);
  border: 1px solid var(--shuxia-divider, #d1d5db);
  border-radius: 4px;
  color: var(--shuxia-text-muted, #9ca3af);
}

.kpi-card__metric {
  display: flex;
  align-items: center;
  gap: 6px;
  align-self: flex-end;
  margin-top: 4px;
}

.kpi-card__sparkline {
  display: inline-flex;
  align-items: center;
}

.kpi-card__sparkline-svg {
  display: block;
}

.kpi-card__sparkline-empty {
  display: block;
  opacity: 0.6;
}

/* P4.2 高亮主指标：引用次数数字 ≥ 20px（spec "高亮主指标"） */
.kpi-card__count {
  font-size: 22px;
  font-weight: 700;
  color: var(--shuxia-text-primary, #111827);
  font-family: var(--shuxia-font-mono, monospace);
  line-height: 1;
}

.kpi-card__footer {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--shuxia-text-muted, #9ca3af);
  font-family: var(--shuxia-font-mono, monospace);
}

.kpi-card__time {
  white-space: nowrap;
}
</style>
