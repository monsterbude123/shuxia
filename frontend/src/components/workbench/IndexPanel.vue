<template>
  <div class="ip-root">
    <!-- 封面率环形图 + 统计 -->
    <div class="ip-header">
      <div class="ip-ring-wrap">
        <n-progress
          type="circle"
          :percentage="coveragePercent"
          :color="coverageColor"
          :rail-color="'var(--shuxia-border)'"
          :stroke-width="10"
          :height="100"
        />
        <div class="ip-ring-label">覆盖率</div>
      </div>
      <div class="ip-stats">
        <div class="ip-stat">
          <span class="ip-stat-val">{{ status?.indexed_documents ?? '—' }}</span>
          <span class="ip-stat-label">已索引</span>
        </div>
        <div class="ip-stat">
          <span class="ip-stat-val">{{ status?.total_documents ?? '—' }}</span>
          <span class="ip-stat-label">总数</span>
        </div>
        <div class="ip-stat">
          <span class="ip-stat-val">{{ status?.last_indexed ?? '—' }}</span>
          <span class="ip-stat-label">最近索引</span>
        </div>
      </div>
    </div>

    <n-divider style="margin:6px 0" />

    <!-- 包覆盖率明细 -->
    <div class="ip-section" v-if="packageEntries.length > 0">
      <div class="ip-section-head">
        <n-text depth="2" class="ip-section-title">包覆盖率</n-text>
      </div>
      <div class="ip-pkg-list">
        <div v-for="[name, pkg] in packageEntries" :key="name" class="ip-pkg-row">
          <n-text depth="2" class="ip-pkg-name">{{ name }}</n-text>
          <div class="ip-pkg-bar">
            <n-progress
              type="line"
              :percentage="pkg.total > 0 ? Math.round((pkg.indexed / pkg.total) * 100) : 0"
              :color="pkg.total > 0 && pkg.indexed >= pkg.total ? 'var(--shuxia-success)' : 'var(--shuxia-accent)'"
              :rail-color="'var(--shuxia-border)'"
              :height="6"
              :show-indicator="false"
            />
          </div>
          <n-text depth="3" class="ip-pkg-count">{{ pkg.indexed }}/{{ pkg.total }}</n-text>
        </div>
      </div>
    </div>

    <!-- 加载/空状态 -->
    <div v-if="loading" style="text-align:center; padding:16px 0">
      <n-spin size="small" />
    </div>
    <div v-else-if="error" style="text-align:center; padding:16px 0">
      <n-text depth="3" type="error">{{ error }}</n-text>
      <n-button size="tiny" quaternary @click="loadStatus" style="margin-left:8px">重试</n-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { getIndexStatus, type IndexStatus } from '../../api/settings'

const status = ref<IndexStatus | null>(null)
const loading = ref(false)
const error = ref('')

async function loadStatus() {
  loading.value = true
  error.value = ''
  try {
    const { data } = await getIndexStatus()
    status.value = data
  } catch (e: unknown) {
    error.value = '加载索引状态失败'
  }
  finally { loading.value = false }
}

onMounted(loadStatus)

const coveragePercent = computed(() => {
  if (!status.value || status.value.total_documents === 0) return 0
  return Math.round(status.value.coverage * 100)
})

const coverageColor = computed(() => {
  if (coveragePercent.value >= 80) return 'var(--shuxia-success)'
  if (coveragePercent.value >= 50) return 'var(--shuxia-warning)'
  return 'var(--shuxia-error)'
})

const packageEntries = computed<[string, { total: number; indexed: number }][]>(() => {
  if (!status.value?.packages) return []
  return Object.entries(status.value.packages)
})
</script>

<style scoped>
.ip-root {
  width: 340px;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  border-left: 1px solid var(--shuxia-border);
  padding: 12px;
  overflow-y: auto;
  flex-shrink: 0;
}

/* ── Header ── */
.ip-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 4px;
}

.ip-ring-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
}

.ip-ring-label {
  font-size: 11px;
  color: var(--shuxia-text-muted);
  margin-top: 2px;
}

.ip-stats {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
}

.ip-stat {
  display: flex;
  align-items: center;
  gap: 6px;
}

.ip-stat-val {
  font-size: 16px;
  font-weight: 600;
  font-family: var(--shuxia-font-mono);
  color: var(--shuxia-text-primary);
  min-width: 28px;
}

.ip-stat-label {
  font-size: 11px;
  color: var(--shuxia-text-muted);
}

/* ── Section ── */
.ip-section {
  margin: 4px 0;
}

.ip-section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}

.ip-section-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
}

/* ── 包覆盖率 ── */
.ip-pkg-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.ip-pkg-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.ip-pkg-name {
  font-size: 11px;
  width: 100px;
  flex-shrink: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ip-pkg-bar {
  flex: 1;
  min-width: 0;
}

.ip-pkg-count {
  font-size: 10px;
  font-family: var(--shuxia-font-mono);
  flex-shrink: 0;
}
</style>
