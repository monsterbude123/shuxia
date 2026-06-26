<template>
  <div class="filter-chips" :class="{ 'filter-chips--scrollable': packageScrollEnabled }">
    <!-- P3.2 来源文档清除 chip（独立于两组之外，spec L4-213 "反向跳转预筛选"） -->
    <div
      v-if="sourceDocFileFilter"
      class="filter-chips__source"
    >
      <span class="source-chip" @click="onClearSourceDoc">
        <n-icon :size="12"><FileText /></n-icon>
        <span class="source-chip__label">来源文档: {{ sourceDocFileFilter }}</span>
        <n-icon :size="12" class="source-chip__close"><X /></n-icon>
      </span>
    </div>

    <!-- 主体：左包组 + 右类型组 + 左右箭头 -->
    <div class="filter-chips__main">
      <!-- P3.3 左滚动箭头（仅 ≥ 1024px 且包数 > 10 时显示） -->
      <button
        v-if="packageScrollEnabled"
        type="button"
        class="filter-chips__arrow filter-chips__arrow--left"
        aria-label="向左滚动"
        @click="scrollChips(-1)"
      >
        <n-icon :size="14"><ChevronLeft /></n-icon>
      </button>

      <!-- 包组（横向滚动容器） -->
      <div
        ref="packageScrollRef"
        class="filter-chips__group filter-chips__group--package"
        role="group"
        aria-label="按包筛选"
      >
        <span class="filter-chips__group-title">包</span>

        <!-- 全部 chip -->
        <button
          type="button"
          class="filter-chip filter-chip--neutral"
          :class="{ 'filter-chip--active': !selectedPackageId }"
          @click="onSelectPackage(null)"
        >
          全部
        </button>

        <!-- 包列表 chip（v-for 遍历） -->
        <n-tooltip
          v-for="pkg in packages"
          :key="pkg.id"
          placement="bottom"
        >
          <template #trigger>
            <button
              type="button"
              class="filter-chip filter-chip--neutral"
              :class="{ 'filter-chip--active': selectedPackageId === pkg.id }"
              @click="onSelectPackage(pkg.id)"
            >
              <span class="filter-chip__label">{{ pkg.name }}</span>
            </button>
          </template>
          {{ pkg.name }}（{{ pkg.id }}）
        </n-tooltip>

        <!-- 手工条目 chip（source_package_id=null） -->
        <button
          type="button"
          class="filter-chip filter-chip--neutral"
          :class="{ 'filter-chip--active': selectedPackageId === MANUAL_PACKAGE_ID }"
          @click="onSelectPackage(MANUAL_PACKAGE_ID)"
        >
          手工
        </button>
      </div>

      <!-- 分隔线 -->
      <div class="filter-chips__divider" aria-hidden="true"></div>

      <!-- 类型组（固定右侧不随包组滚动，D7） -->
      <div
        class="filter-chips__group filter-chips__group--type"
        role="group"
        aria-label="按类型筛选"
      >
        <span class="filter-chips__group-title">类型</span>

        <!-- 全部类型 chip -->
        <button
          type="button"
          class="filter-chip filter-chip--neutral"
          :class="{ 'filter-chip--active': !selectedType }"
          @click="onSelectType(null)"
        >
          全部
        </button>

        <!-- 5 类型 chip（配色联动 D5 + 计数 spec L4-213）
             TYPE_KEYS 来自 typeBadgeConfig.ts，含 5 类型：术语 / 梗 / 风格 / 参考 / 圈层
             标签由 getTypeConfig(t).label 渲染（与 TypeBadge 共用 D5 单一来源） -->
        <button
          v-for="t in TYPE_KEYS"
          :key="t"
          type="button"
          class="filter-chip filter-chip--type"
          :class="{
            'filter-chip--active': selectedType === t,
            'filter-chip--disabled': typeCount(t) === 0,
          }"
          :disabled="typeCount(t) === 0"
          :style="selectedType === t ? typeActiveStyle(t) : {}"
          @click="onSelectType(t)"
        >
          <n-icon :size="12" :component="getTypeConfig(t).icon" />
          <span class="filter-chip__label">{{ getTypeConfig(t).label }}</span>
          <span class="filter-chip__count">· {{ typeCount(t) }}</span>
        </button>
      </div>

      <!-- P3.3 右滚动箭头 -->
      <button
        v-if="packageScrollEnabled"
        type="button"
        class="filter-chips__arrow filter-chips__arrow--right"
        aria-label="向右滚动"
        @click="scrollChips(1)"
      >
        <n-icon :size="14"><ChevronRight /></n-icon>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * FilterChips — 顶部 chip 行（P3，spec L4-213）
 *
 * 两组 chip 横向排列：
 *  - 「包」组（左）：全部 + 包列表 + 手工条目（source_package_id=null）
 *  - 「类型」组（右）：全部 + 5 类型（terminology/meme/style/reference/preference）
 *
 * 单选语义：每组仅一个 chip 选中，调 setPackage / setType 写回 URL（D3/D4）。
 * 类型 chip 配色联动 TypeBadge / typeBadgeConfig（D5 单一来源）。
 * 计数显示：类型 chip 显示当前包筛选下的计数（0 灰色不可点击）。
 *
 * P3.2: ?source_doc_file=xx.md 时显示独立清除 chip（spec "反向跳转预筛选"）
 * P3.3: < 1024px 自动换行 / ≥ 1024px 且包数 > 10 横向滚动 + 左右箭头
 *
 * 关联 spec: L4-213 全部 scenario
 * 关联决策: design.md D3, D4, D5, D7
 */
import { computed, onMounted, ref } from 'vue'
import { NIcon, NTooltip } from 'naive-ui'
import { FileText, X, ChevronLeft, ChevronRight } from 'lucide-vue-next'
import { listPackages } from '../../../api/packages'
import type { Package } from '../../../api/packages'
import { useSubcultureLibrary } from '../../../stores/subcultureLibrary'
import {
  TYPE_BADGE_CONFIG,
  getBadgeConfig,
  type EntryType,
} from '../constants/typeBadgeConfig'

/** 手工条目包 ID 哨兵值（source_package_id=null 时用此 ID 在 chip 中表达） */
const MANUAL_PACKAGE_ID = '__manual__'

const TYPE_KEYS = Object.keys(TYPE_BADGE_CONFIG) as EntryType[]

// ── store 状态（D4） ──
const {
  selectedPackageId,
  selectedType,
  sourceDocFileFilter,
  setPackage,
  setType,
  setSourceDocFile,
} = useSubcultureLibrary()

// ── 包列表（spec "包列表加载"） ──
const packages = ref<Package[]>([])

async function loadPackages() {
  try {
    const { data } = await listPackages()
    packages.value = data.packages || []
  } catch {
    packages.value = []
  }
}

onMounted(() => {
  loadPackages()
})

// ── 类型计数（基于父组件传入的 items 派生） ──
// 父组件通过 provide/inject 或 prop 传入条目列表，此处用简单的 ref 接口
// P3.1 阶段先内部留空，父组件 P4 接入 useEntryList 后通过 prop 注入
const props = defineProps<{
  /** 当前条目列表（用于类型计数派生，spec "chip 计数显示"） */
  items?: Array<{ type?: string | null; source_package_id?: string | null }>
}>()

/** 类型计数：当前包筛选下，每个类型的条目数（spec "chip 计数显示"） */
function typeCount(type: EntryType): number {
  const list = props.items || []
  const filtered = list.filter((i) => {
    if (i.type !== type) return false
    if (selectedPackageId.value === null) return true
    if (selectedPackageId.value === MANUAL_PACKAGE_ID) return i.source_package_id === null
    return i.source_package_id === selectedPackageId.value
  })
  return filtered.length
}

/** 获取类型配置（D5 单一来源） */
function getTypeConfig(type: EntryType) {
  return TYPE_BADGE_CONFIG[type]
}

/** 选中态类型 chip 的内联样式（背景 + 文字色，配色一致 D5） */
function typeActiveStyle(type: EntryType) {
  const cfg = getTypeConfig(type)
  return {
    background: cfg.color + '20',
    color: cfg.color,
    borderColor: cfg.color,
  }
}

// ── 单选语义：点击 chip 调 setPackage / setType ──

function onSelectPackage(pkgId: string | null) {
  // MANUAL_PACKAGE_ID 哨兵转换为 null（手工条目筛选 source_package_id=null）
  // 但 URL 中需要表达此状态，故用一个特殊值；这里仅传递给 store
  // store 层会将 '__manual__' 视为 null 筛选
  setPackage(pkgId)
}

function onSelectType(type: string | null) {
  setType(type)
}

// ── P3.2 来源文档清除 chip ──
function onClearSourceDoc() {
  setSourceDocFile(null)
}

// ── P3.3 响应式：横向滚动 + 左右箭头 ──
const packageScrollRef = ref<HTMLElement | null>(null)

/** 包数量 > 10 时启用横向滚动（spec "包数量过多横向滚动"） */
const packageScrollEnabled = computed(() => packages.value.length > 10)

/** 滚动 chip 行（左右箭头点击） */
function scrollChips(direction: 1 | -1) {
  const el = packageScrollRef.value
  if (!el) return
  el.scrollBy({ left: direction * 200, behavior: 'smooth' })
}

// 防止"未使用变量"警告
void getBadgeConfig
void sourceDocFileFilter
</script>

<style scoped>
.filter-chips {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 6px 12px;
  background: var(--shuxia-bg-surface, #ffffff);
  border-bottom: 1px solid var(--shuxia-border, #e5e7eb);
}

/* ── P3.2 来源文档清除 chip ── */
.filter-chips__source {
  display: flex;
  align-items: center;
  gap: 6px;
}
.source-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  background: var(--shuxia-accent-soft, #faf5ff);
  border: 1px solid var(--shuxia-accent-border, #7c3aed);
  border-radius: 9999px;
  font-size: 11px;
  color: var(--shuxia-accent, #7c3aed);
  cursor: pointer;
  font-family: var(--shuxia-font-mono, monospace);
}
.source-chip:hover {
  background: var(--shuxia-bg-hover, #f3f4f6);
}
.source-chip__label {
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.source-chip__close {
  margin-left: 2px;
  opacity: 0.7;
}

/* ── P3.3 主体：横向 flex + 滚动容器 ── */
.filter-chips__main {
  display: flex;
  align-items: center;
  gap: 8px;
  position: relative;
}

/* 滚动箭头（仅 desktop 显示） */
.filter-chips__arrow {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 1px solid var(--shuxia-border, #e5e7eb);
  background: var(--shuxia-bg-surface, #ffffff);
  cursor: pointer;
  color: var(--shuxia-text-secondary, #666);
  transition: background 150ms;
}
.filter-chips__arrow:hover {
  background: var(--shuxia-bg-hover, #f3f4f6);
}

/* ── chip 组 ── */
.filter-chips__group {
  display: flex;
  align-items: center;
  gap: 4px;
}
.filter-chips__group--package {
  flex: 1;
  min-width: 0;
  overflow-x: auto;
  scrollbar-width: none;
  padding-bottom: 2px;
}
.filter-chips__group--package::-webkit-scrollbar {
  display: none;
}
/* 类型组固定右侧不随包组滚动（D7） */
.filter-chips__group--type {
  flex-shrink: 0;
  margin-left: auto;
}

.filter-chips__group-title {
  font-size: 10px;
  font-weight: 600;
  color: var(--shuxia-text-muted, #999);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  font-family: var(--shuxia-font-mono, monospace);
  margin-right: 4px;
  flex-shrink: 0;
}

.filter-chips__divider {
  flex-shrink: 0;
  width: 1px;
  height: 18px;
  background: var(--shuxia-divider, #e5e7eb);
}

/* ── chip 基础样式 ── */
.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 9999px;
  border: 1px solid var(--shuxia-border, #e5e7eb);
  background: var(--shuxia-bg-surface, #ffffff);
  color: var(--shuxia-text-secondary, #666);
  font-size: 12px;
  cursor: pointer;
  white-space: nowrap;
  transition: background 150ms, border-color 150ms, color 150ms;
  flex-shrink: 0;
}
.filter-chip:hover {
  background: var(--shuxia-bg-hover, #f3f4f6);
}

/* 中性灰色（包组默认 + 类型组未选中） */
.filter-chip--neutral {
  background: var(--shuxia-bg-elevated, #fafafa);
  color: var(--shuxia-text-secondary, #666);
}

/* 选中态：紫色描边 + 浅紫背景（包组）/ 类型对应配色（类型组） */
.filter-chip--active.filter-chip--neutral {
  background: var(--shuxia-accent-soft, #faf5ff);
  border-color: var(--shuxia-accent-border, #7c3aed);
  color: var(--shuxia-accent, #7c3aed);
  font-weight: 500;
}

/* 类型 chip 选中态：使用内联 style（typeActiveStyle）覆盖配色（D5） */
.filter-chip--type.filter-chip--active {
  font-weight: 500;
}

/* 计数为 0 的 chip 灰色不可点击（spec "chip 计数显示"） */
.filter-chip--disabled {
  opacity: 0.4;
  cursor: not-allowed;
  pointer-events: none;
}

.filter-chip__label {
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.filter-chip__count {
  font-size: 10px;
  color: var(--shuxia-text-muted, #999);
  font-family: var(--shuxia-font-mono, monospace);
  margin-left: 2px;
}

/* ── P3.3 响应式：窄屏换行 / 桌面端横向滚动 ── */
@media (max-width: 1023px) {
  .filter-chips__main {
    flex-wrap: wrap;
  }
  .filter-chips__group--package {
    overflow-x: visible;
    flex-wrap: wrap;
  }
  /* 窄屏隐藏滚动箭头（用换行替代） */
  .filter-chips__arrow {
    display: none;
  }
  /* 类型组窄屏不强制右对齐 */
  .filter-chips__group--type {
    margin-left: 0;
    flex-wrap: wrap;
  }
}
</style>
