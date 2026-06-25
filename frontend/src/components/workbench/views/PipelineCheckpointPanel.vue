<template>
  <div>
    <div class="pv-cp-title">Checkpoint 历史</div>
    <div class="pv-cp-list">
      <div
        v-for="cp in checkpoints"
        :key="cp.id"
        class="pv-cp-item"
      >
        <div class="pv-cp-info">
          <span class="pv-cp-label">{{ cp.label }}</span>
          <span class="pv-cp-time">{{ cp.time }}</span>
        </div>
        <button
          class="pv-btn pv-btn--sm pv-btn--warn"
          @click="rollbackCp(cp.id)"
        >
          回滚
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { getPipelineState } from '../../../api/writing'

interface Checkpoint {
  id: string
  label: string
  time: string
}

interface Props {
  novelId?: string
}

const props = withDefaults(defineProps<Props>(), {
  novelId: '',
})

const checkpoints = ref<Checkpoint[]>([])

async function fetchCheckpoints() {
  if (!props.novelId) return
  try {
    const { data } = await getPipelineState(props.novelId)
    if (data?.checkpoints && Array.isArray(data.checkpoints)) {
      checkpoints.value = data.checkpoints.map((cp: Record<string, unknown>) => ({
        id: String(cp.id || ''),
        label: String(cp.label || cp.step || ''),
        time: String(cp.time || cp.created_at || ''),
      }))
    }
  } catch {
    // 管线状态不可用时静默
  }
}

function rollbackCp(cpId: string) {
  const cp = checkpoints.value.find((c) => c.id === cpId)
  if (!cp) return
  // ponytail: checkpoint rollback 待后端实现后接入 | 触发条件: 后端 /checkpoint/{id}/rollback 就绪
  void cp
}

watch(() => props.novelId, (id) => {
  if (id) fetchCheckpoints()
}, { immediate: true })
</script>

<style scoped>
.pv-cp-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--shuxia-divider);
  display: flex;
  align-items: center;
  gap: 6px;
}

.pv-cp-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.pv-cp-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  background: var(--shuxia-bg-elevated);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-xs, 4px);
}

.pv-cp-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.pv-cp-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
}

.pv-cp-time {
  font-size: 11px;
  color: var(--shuxia-text-muted);
  font-family: var(--shuxia-font-mono);
}

/* ── 按钮 ── */
.pv-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 6px 14px;
  font-size: 12px;
  font-weight: 600;
  border: none;
  border-radius: var(--shuxia-radius-xs, 4px);
  cursor: pointer;
  transition: background var(--shuxia-transition-fast),
    color var(--shuxia-transition-fast);
}
.pv-btn--sm {
  padding: 4px 12px;
  font-size: 11px;
}
.pv-btn--warn {
  background: var(--shuxia-warning-soft);
  color: var(--shuxia-warning);
}
.pv-btn--warn:hover {
  background: var(--shuxia-warning);
  color: var(--shuxia-text-inverse);
}
</style>
