<template>
  <div class="left-group">
    <aside class="task-panel" :style="{ width: panelWidth + 'px' }">
      <div class="panel-header">
        <span class="panel-title">任务</span>
        <span class="panel-count">{{ tasks.length }}</span>
        <PanelHeaderCollapse
          :collapsed="!visible"
          side="left"
          @toggle="$emit('toggle')"
        />
        <button class="panel-add-btn" title="新任务 (Ctrl+Alt+N)" @click="$emit('create-task')">+ 新任务</button>
      </div>
      <div v-show="visible" class="panel-content">
        <div class="task-list">
          <div
            v-for="task in tasks"
            :key="task.id"
            class="task-item"
            :class="`task-${task.status}`"
            @click="$emit('select-task', task.id)"
          >
            <span class="task-status-icon">{{ statusIcon(task.status) }}</span>
            <span class="task-title">{{ task.label }}</span>
          </div>
          <div v-if="tasks.length === 0" class="task-empty">
            <span class="empty-hint">暂无任务，点击「+ 新任务」开始</span>
          </div>
        </div>
      </div>
    </aside>
    <div
      class="resize-handle resize-handle--left"
      @mousedown="$emit('resize', $event)"
    />
  </div>
</template>

<script setup lang="ts">
import PanelHeaderCollapse from '../common/PanelHeaderCollapse.vue'
import type { BuilderTask } from '../../stores/taskPanel'

interface Props {
  visible: boolean
  panelWidth: number
  tasks: BuilderTask[]
}

defineProps<Props>()

defineEmits<{
  (e: 'select-task', taskId: string): void
  (e: 'create-task'): void
  (e: 'resize', event: MouseEvent): void
  (e: 'toggle'): void
}>()

function statusIcon(status: BuilderTask['status']): string {
  const icons: Record<BuilderTask['status'], string> = {
    pending: '○',
    running: '●',
    done: '✓',
    error: '✗',
  }
  return icons[status]
}
</script>

<style scoped>
.left-group {
  display: flex;
  flex-direction: row;
}

.task-panel {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  border-right: 1px solid var(--shuxia-border);
  transition: width var(--shuxia-transition-base),
    flex var(--shuxia-transition-base);
}

.panel-header {
  height: 36px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 10px;
  border-bottom: 1px solid var(--shuxia-divider);
  user-select: none;
}

.panel-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
}

.panel-count {
  font-size: 11px;
  color: var(--shuxia-text-muted);
  padding: 1px 6px;
  background: var(--shuxia-bg-code);
  border-radius: var(--shuxia-radius-xs);
}

.panel-add-btn {
  margin-left: auto;
  background: transparent;
  border: none;
  color: var(--shuxia-accent);
  font-size: 12px;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: var(--shuxia-radius-xs);
}

.panel-add-btn:hover {
  background: var(--shuxia-accent-soft);
}

.panel-content {
  flex: 1;
  overflow-y: auto;
}

.task-list {
  padding: 4px 0;
}

.task-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  cursor: pointer;
  transition: background var(--shuxia-transition-fast);
}

.task-item:hover {
  background: var(--shuxia-bg-hover);
}

.task-status-icon {
  width: 16px;
  text-align: center;
  font-size: 12px;
  flex-shrink: 0;
}

.task-pending .task-status-icon { color: var(--shuxia-text-muted); }
.task-running .task-status-icon { color: var(--shuxia-info); }
.task-done .task-status-icon { color: var(--shuxia-success); }
.task-error .task-status-icon { color: var(--shuxia-error); }

.task-title {
  flex: 1;
  font-size: 12px;
  color: var(--shuxia-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-empty {
  padding: 24px 12px;
  text-align: center;
}

.empty-hint {
  font-size: 11px;
  color: var(--shuxia-text-muted);
}

.resize-handle {
  width: 4px;
  flex-shrink: 0;
  background: transparent;
  cursor: col-resize;
  transition: background var(--shuxia-transition-fast);
  z-index: 10;
}

.resize-handle:hover,
.resize-handle:active {
  background: var(--shuxia-accent);
}
</style>
