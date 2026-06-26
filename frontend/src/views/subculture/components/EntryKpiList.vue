<template>
  <div class="kpi-list">
    <!-- 空态 -->
    <div v-if="props.entries.length === 0" class="kpi-list__empty">
      <n-text depth="3">无匹配条目</n-text>
    </div>

    <!-- 虚拟滚动（>100 条目启用，spec "大数据量虚拟滚动"） -->
    <n-virtual-list
      v-else-if="virtualEnabled"
      ref="virtualListRef"
      :items="props.entries"
      :item-size="96"
      item-resizable
      class="kpi-list__virtual"
      @scroll="onScroll"
    >
      <template #default="{ item }">
        <div :key="item.id" class="kpi-list__item">
          <EntryKpiCard
            :entry="item"
            :selected="props.selectedId === item.id"
            :selectable="props.selectable"
            :referenced-count="props.referencedCountMap?.[item.id] ?? null"
            :package-name-map="props.packageNameMap"
            @click="onClickCard"
            @toggle-select="onToggleSelect"
            @filter-package="onFilterPackage"
          />
        </div>
      </template>
    </n-virtual-list>

    <!-- 普通列表（≤ 100 条目，无需虚拟滚动） -->
    <div v-else class="kpi-list__static">
      <div
        v-for="item in props.entries"
        :key="item.id"
        class="kpi-list__item"
      >
        <EntryKpiCard
          :entry="item"
          :selected="props.selectedId === item.id"
          :selectable="props.selectable"
          :referenced-count="props.referencedCountMap?.[item.id] ?? null"
          :package-name-map="props.packageNameMap"
          @click="onClickCard"
          @toggle-select="onToggleSelect"
          @filter-package="onFilterPackage"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * EntryKpiList — 中栏 KPI 卡列表 + 虚拟滚动（P4.3, spec L4-212）
 *
 * 当 entries.length > 100 时启用 n-virtual-list（Naive UI 内置，无新依赖），
 * 仅渲染可视区域内的 KPI 卡（约 10-20 张），保证 FPS ≥ 50。
 *
 * 搜索后重置：
 *  - watch entries 变化 → virtualListRef.scrollTo({ top: 0 })（spec "搜索后虚拟滚动重置"）
 *  - 同时 emit 'selection-cleared' 让父组件清除 selectedId（原选中项可能已不在结果中）
 *
 * 关联 spec: L4-212 scenario "大数据量虚拟滚动" / "搜索后虚拟滚动重置"
 * 关联决策: design.md D7
 */
import { computed, ref, watch } from 'vue'
import { NVirtualList, NText } from 'naive-ui'
import EntryKpiCard from './EntryKpiCard.vue'
import type { SubcultureLibraryItem } from '../../../api/subcultureLibrary'

const props = defineProps<{
  /** 条目数组（已过滤） */
  entries: SubcultureLibraryItem[]
  /** 当前选中条目 ID（高亮显示） */
  selectedId?: string | null
  /** 是否可多选（渲染复选框） */
  selectable?: boolean
  /** 引用次数映射（entryId → count），缺失则 KPI 卡显示 0 */
  referencedCountMap?: Record<string, number>
  /** 包名映射（packageId → name），用于来源包徽章 */
  packageNameMap?: Record<string, string>
  /** 启用虚拟滚动阈值，默认 100 */
  virtualThreshold?: number
}>()

const emit = defineEmits<{
  /** 点击卡片 → 父组件切换右栏详情 */
  click: [entry: SubcultureLibraryItem]
  /** 复选框 toggle → 父组件多选状态管理 */
  'toggle-select': [entry: SubcultureLibraryItem]
  /** 点击来源包徽章 → 父组件触发包筛选 */
  'filter-package': [packageId: string]
  /** entries 变化时清除选中态（spec "搜索后虚拟滚动重置"） */
  'selection-cleared': []
}>()

/** n-virtual-list 模板引用（用于 scrollTo） */
const virtualListRef = ref<InstanceType<typeof NVirtualList> | null>(null)

/** 是否启用虚拟滚动（entries.length > 阈值） */
const virtualEnabled = computed(() => {
  const threshold = props.virtualThreshold ?? 100
  return props.entries.length > threshold
})

/**
 * watch entries 变化 → 重置滚动位置 + 清除选中态
 * spec L4-212 scenario "搜索后虚拟滚动重置"
 */
watch(
  () => props.entries,
  () => {
    // 重置虚拟滚动位置到顶部
    if (virtualListRef.value) {
      virtualListRef.value.scrollTo({ top: 0, behavior: 'auto' })
    }
    // 通知父组件清除选中态（原选中项可能已不在结果中）
    emit('selection-cleared')
  },
)

// ── 事件转发 ──

function onClickCard(entry: SubcultureLibraryItem) {
  emit('click', entry)
}

function onToggleSelect(entry: SubcultureLibraryItem) {
  emit('toggle-select', entry)
}

function onFilterPackage(packageId: string) {
  emit('filter-package', packageId)
}

/** 滚动事件（占位，便于后续扩展 lazy load） */
function onScroll(_event: Event) {
  // 预留：后续可在此触发 lazy load 或 FPS 监控
}
</script>

<style scoped>
.kpi-list {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.kpi-list__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px 16px;
  font-size: 12px;
}

.kpi-list__virtual {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.kpi-list__static {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 8px;
  overflow-y: auto;
  flex: 1;
  min-height: 0;
}

.kpi-list__item {
  padding: 4px 0;
}
</style>
