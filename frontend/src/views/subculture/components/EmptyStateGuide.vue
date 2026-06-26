<template>
  <div class="empty-state-guide" :class="`empty-state-guide--${props.variant}`">
    <!-- ════════════════════════════════════════════════════════════════
         variant='unselected' — 右栏未选中态引导卡 (spec L4-214)
         三段：快速操作 / 最近导入 / 示例包
         ════════════════════════════════════════════════════════════════ -->
    <template v-if="props.variant === 'unselected'">
      <!-- 段 1：快速操作（spec scenario "快速操作段"） -->
      <section class="esg-section esg-section--actions">
        <h3 class="esg-section__title">
          <n-icon :size="16"><Zap /></n-icon>
          快速操作
        </h3>
        <div class="esg-actions">
          <n-button type="primary" class="esg-cta" @click="emit('navigate-import')">
            <template #icon><n-icon :size="14"><PackageIcon /></n-icon></template>
            导入新包
          </n-button>
          <n-button quaternary size="small" @click="emit('new-entry')">
            <template #icon><n-icon :size="14"><Plus /></n-icon></template>
            新建条目
          </n-button>
          <n-button quaternary size="small" @click="openCmdPalette" title="快捷键 Cmd+K / Ctrl+K">
            <template #icon><n-icon :size="14"><Command /></n-icon></template>
            打开命令面板 ⌘K
          </n-button>
        </div>
      </section>

      <!-- 段 2：最近导入（spec scenario "最近导入段"） -->
      <section class="esg-section esg-section--recent">
        <h3 class="esg-section__title">
          <n-icon :size="16"><Clock /></n-icon>
          最近导入
        </h3>
        <div v-if="recentLoading" class="esg-hint">加载中...</div>
        <div v-else-if="recentPackages.length > 0" class="esg-recent-list">
          <button
            v-for="pkg in recentPackages"
            :key="pkg.id"
            type="button"
            class="esg-recent-item"
            @click="emit('navigate-package', pkg.id)"
          >
            <span class="esg-recent-item__name">{{ pkg.name }}</span>
            <span class="esg-recent-item__meta">
              {{ formatTime(pkg.created_at) }} · {{ pkg.entries_count ?? 0 }} 条目
            </span>
          </button>
        </div>
        <div v-else class="esg-hint">暂无最近导入，点击「导入新包」开始</div>
      </section>

      <!-- 段 3：示例包（spec scenario "示例包段"：无则隐藏，v-if 守卫） -->
      <section v-if="hasExamplePackages" class="esg-section esg-section--examples">
        <h3 class="esg-section__title">
          <n-icon :size="16"><Sparkles /></n-icon>
          示例包
        </h3>
        <div class="esg-examples">
          <button
            v-for="ex in examplePackages"
            :key="ex.id"
            type="button"
            class="esg-example-item"
            @click="emit('navigate-package', ex.id)"
          >
            <span class="esg-example-item__name">{{ ex.name }}</span>
            <span class="esg-example-item__desc">{{ ex.description }}</span>
          </button>
        </div>
      </section>
    </template>

    <!-- ════════════════════════════════════════════════════════════════
         variant='no-result' — 筛选/搜索无结果引导 (spec L4-214)
         主文案 + 筛选摘要 + 清除筛选 / 导入新包
         ════════════════════════════════════════════════════════════════ -->
    <template v-else-if="props.variant === 'no-result'">
      <div class="esg-no-result">
        <n-icon :size="28" class="esg-no-result__icon"><SearchX /></n-icon>
        <h2 class="esg-headline">
          {{ hasQuery ? `未找到包含 '${props.filterSummary?.q}' 的条目` : '当前筛选无匹配条目' }}
        </h2>
        <p v-if="filterSummaryText" class="esg-filter-summary">{{ filterSummaryText }}</p>
        <div class="esg-actions">
          <n-button type="primary" class="esg-cta" @click="emit('clear-filter')">
            <template #icon><n-icon :size="14"><X /></n-icon></template>
            {{ hasQuery ? '清除搜索' : '清除筛选' }}
          </n-button>
          <n-button quaternary size="small" @click="emit('navigate-import')">
            <template #icon><n-icon :size="14"><PackageIcon /></n-icon></template>
            导入新包
          </n-button>
        </div>
      </div>
    </template>

    <!-- ════════════════════════════════════════════════════════════════
         variant='empty-library' — 库全空引导 (spec L4-214)
         欢迎文案 + 分步引导 1.导入 2.提取 3.对比 + 主 CTA
         ════════════════════════════════════════════════════════════════ -->
    <template v-else-if="props.variant === 'empty-library'">
      <div class="esg-empty-library">
        <n-icon :size="32" class="esg-empty-library__icon"><PackageIcon /></n-icon>
        <h2 class="esg-headline">欢迎使用亚文化库，开始导入第一个包</h2>
        <ol class="esg-steps">
          <li class="esg-step">
            <span class="esg-step__num">1</span>
            <span class="esg-step__text">导入包（ZIP 格式，含 manifest + 文档）</span>
          </li>
          <li class="esg-step">
            <span class="esg-step__num">2</span>
            <span class="esg-step__text">自动提取条目到库（术语 / 梗 / 风格 / 参考 / 偏好）</span>
          </li>
          <li class="esg-step">
            <span class="esg-step__num">3</span>
            <span class="esg-step__text">解析对比审计（原文 vs 解析字段，双向校验）</span>
          </li>
        </ol>
        <n-button type="primary" size="large" class="esg-cta" @click="emit('navigate-import')">
          <template #icon><n-icon :size="16"><PackageIcon /></n-icon></template>
          导入新包
        </n-button>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
/**
 * EmptyStateGuide — 亚文化库空态引导卡 (P7, spec L4-214)
 *
 * 三种 variant 替代纯文字占位，提供可操作引导：
 *   - unselected：右栏未选中 → 三段（快速操作 / 最近导入 / 示例包）
 *   - no-result：中栏筛选/搜索无结果 → 主文案 + 筛选摘要 + 清除/导入
 *   - empty-library：库全空 → 欢迎文案 + 分步引导 + 主 CTA
 *
 * 视觉遵循 Data-Dense Dashboard 风格：浅紫背景 + 小尺寸 SVG 图标（无大型插画）。
 * 命令面板联动通过 inject('openCommandPalette') (D8)。
 *
 * 关联决策: design.md D5（图标）/ D8（命令面板 inject）
 */
import { ref, computed, onMounted, inject } from 'vue'
import { NButton, NIcon } from 'naive-ui'
import { Zap, Plus, Command, Clock, Sparkles, Package as PackageIcon, SearchX, X } from 'lucide-vue-next'
import { listPackages } from '../../../api/packages'
import type { Package } from '../../../api/packages'

type EmptyVariant = 'unselected' | 'no-result' | 'empty-library'

interface FilterSummary {
  package?: string
  type?: string
  q?: string
}

interface ExamplePackage {
  id: string
  name: string
  description: string
}

const props = defineProps({
  variant: {
    type: String as () => EmptyVariant,
    required: true,
    validator: (v: string) => v === 'unselected' || v === 'no-result' || v === 'empty-library',
  },
  filterSummary: {
    type: Object as () => FilterSummary | undefined,
    default: undefined,
  },
})

const emit = defineEmits<{
  (e: 'navigate-import'): void
  (e: 'clear-filter'): void
  (e: 'new-entry'): void
  (e: 'navigate-package', packageId: string): void
}>()

// ── D8: 命令面板 inject（spec scenario "从引导卡唤起命令面板"） ──
const openCommandPalette = inject<() => void>('openCommandPalette', () => {})
function openCmdPalette() {
  openCommandPalette()
}

// ── 最近导入段数据（spec scenario "最近导入段"：复用 listPackages，按 created_at 倒序取前 3） ──
const recentPackages = ref<Package[]>([])
const recentLoading = ref(false)

onMounted(async () => {
  if (props.variant !== 'unselected') return
  recentLoading.value = true
  try {
    const { data } = await listPackages()
    const all = data.packages || []
    // 按 created_at 倒序取前 3（spec scenario "最近导入段"）
    recentPackages.value = all
      .slice()
      .sort((a, b) => (b.created_at || '').localeCompare(a.created_at || ''))
      .slice(0, 3)
  } catch {
    recentPackages.value = []
  } finally {
    recentLoading.value = false
  }
})

// ── 示例包段（spec scenario "示例包段"：Q4 Non-Goal，初版无示例则隐藏） ──
const examplePackages = ref<ExamplePackage[]>([])
const hasExamplePackages = computed(() => examplePackages.value.length > 0)

// ── no-result 筛选摘要（spec scenario "筛选无结果"） ──
const hasQuery = computed(() => !!props.filterSummary?.q)
const filterSummaryText = computed(() => {
  if (!props.filterSummary) return ''
  const parts: string[] = []
  if (props.filterSummary.package) parts.push(`包: ${props.filterSummary.package}`)
  if (props.filterSummary.type) parts.push(`类型: ${props.filterSummary.type}`)
  if (props.filterSummary.q) parts.push(`搜索: ${props.filterSummary.q}`)
  return parts.join(' / ')
})

// ── 工具：格式化时间 ──
function formatTime(ts?: string): string {
  if (!ts) return '-'
  try {
    const d = new Date(ts)
    return `${d.getMonth() + 1}/${d.getDate()}`
  } catch {
    return '-'
  }
}
</script>

<style scoped>
.empty-state-guide {
  background: #FAF5FF;
  border: 1px solid #7C3AED;
  border-radius: 8px;
  padding: 20px;
  height: 100%;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

/* ── 段落通用 ── */
.esg-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.esg-section__title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: #7C3AED;
  margin: 0;
}

/* ── 快速操作段 ── */
.esg-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.esg-cta {
  background: #F97316 !important;
  border-color: #F97316 !important;
}

/* ── 最近导入段 ── */
.esg-recent-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.esg-recent-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 10px;
  background: #fff;
  border: 1px solid #E9D5FF;
  border-radius: 6px;
  cursor: pointer;
  text-align: left;
  transition: border-color 0.15s;
}

.esg-recent-item:hover {
  border-color: #7C3AED;
}

.esg-recent-item__name {
  font-size: 13px;
  font-weight: 600;
  color: #1f2937;
}

.esg-recent-item__meta {
  font-size: 11px;
  color: #6b7280;
}

.esg-hint {
  font-size: 12px;
  color: #6b7280;
  padding: 8px 0;
}

/* ── 示例包段 ── */
.esg-examples {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.esg-example-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 10px;
  background: #fff;
  border: 1px dashed #C4B5FD;
  border-radius: 6px;
  cursor: pointer;
  text-align: left;
}

.esg-example-item__name {
  font-size: 13px;
  font-weight: 600;
  color: #7C3AED;
}

.esg-example-item__desc {
  font-size: 11px;
  color: #6b7280;
}

/* ── no-result variant ── */
.esg-no-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  text-align: center;
  flex: 1;
}

.esg-no-result__icon {
  color: #9CA3AF;
}

/* ── empty-library variant ── */
.esg-empty-library {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  text-align: center;
  flex: 1;
}

.esg-empty-library__icon {
  color: #7C3AED;
}

/* ── 主文案（≥ 18px 加粗，spec scenario "视觉风格"） ── */
.esg-headline {
  font-size: 18px;
  font-weight: 700;
  color: #1f2937;
  margin: 0;
  line-height: 1.4;
}

.esg-filter-summary {
  font-size: 13px;
  color: #6b7280;
  margin: 0;
}

/* ── 分步引导 ── */
.esg-steps {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.esg-step {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #374151;
}

.esg-step__num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 9999px;
  background: #7C3AED;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  flex-shrink: 0;
}

.esg-step__text {
  text-align: left;
}

/* ── 响应式（spec scenario "引导卡响应式"：< 1024px 垂直堆叠 + 按钮全宽） ── */
@media (max-width: 1023px) {
  .empty-state-guide {
    padding: 14px;
  }

  .esg-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .esg-actions .n-button {
    width: 100%;
  }

  .esg-headline {
    font-size: 18px;
  }
}
</style>
