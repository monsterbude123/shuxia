<template>
  <Transition name="panel-slide">
    <div v-if="visible" class="trae-left-group">
      <aside class="trae-task-panel" :style="{ width: panelWidth + 'px' }">
        <div class="panel-header">
          <span class="panel-title">
            <button class="panel-add-btn" title="新任务 (Ctrl+Alt+N)" @click="$emit('create-task')">+ 新任务</button>
          </span>
          <span class="panel-count">任务 {{ tasks.length }}</span>
        </div>
        <div class="panel-content">
          <div class="task-list">
            <div
              v-for="task in tasks"
              :key="task.id"
              class="task-item"
              :class="`task-${task.status}`"
            >
              <span class="task-status-icon">{{ statusIcon(task.status) }}</span>
              <span class="task-title">{{ task.title }}</span>
              <span class="task-time">{{ task.time }}</span>
            </div>
          </div>
        </div>
      </aside>
      <div class="resize-handle resize-handle--left" @mousedown="$emit('resize', $event)" />
    </div>
  </Transition>
</template>

<script setup lang="ts">
interface MockTask {
  id: string
  title: string
  time: string
  status: 'done' | 'running' | 'pending' | 'failed'
}

interface Props {
  visible: boolean
  panelWidth: number
  tasks: MockTask[]
}

defineProps<Props>()

defineEmits<{
  (e: 'create-task'): void
  (e: 'resize', event: MouseEvent): void
}>()

function statusIcon(status: MockTask['status']): string {
  const icons: Record<MockTask['status'], string> = {
    done: '✓',
    running: '●',
    pending: '○',
    failed: '✗',
  }
  return icons[status]
}
</script>

<style scoped>
.trae-left-group {
  display: flex;
  flex-direction: row;
}

.trae-task-panel {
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
  justify-content: space-between;
  padding: 0 10px;
  border-bottom: 1px solid var(--shuxia-divider);
  user-select: none;
}

.panel-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
  display: flex;
  align-items: center;
  gap: 6px;
}

.panel-count {
  font-size: 11px;
  color: var(--shuxia-text-muted);
}

.panel-add-btn {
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

.task-done .task-status-icon { color: var(--shuxia-success); }
.task-running .task-status-icon { color: var(--shuxia-info); }
.task-pending .task-status-icon { color: var(--shuxia-text-muted); }
.task-failed .task-status-icon { color: var(--shuxia-error); }

.task-title {
  flex: 1;
  font-size: 12px;
  color: var(--shuxia-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-time {
  font-size: 10px;
  color: var(--shuxia-text-muted);
  flex-shrink: 0;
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
