<template>
  <div
    v-if="visible"
    class="unified-bottom"
    :class="{
      collapsed: collapsed,
      'full-mode': activeMode === 'terminal',
    }"
  >
    <div class="bottom-tabs">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        class="bottom-tab"
        :class="{ active: activeTab === tab.id }"
        @click="$emit('update:activeTab', tab.id)"
      >{{ tab.label }}</button>
      <button
        v-if="activeMode !== 'terminal'"
        class="bottom-toggle"
        @click="$emit('toggle-collapse')"
        :title="collapsed ? '展开' : '折叠'"
      >{{ collapsed ? '▲' : '▼' }}</button>
    </div>
    <div v-if="!collapsed || activeMode === 'terminal'" class="bottom-content">
      <!-- 输出 -->
      <div v-if="activeTab === 'output'" class="bottom-pane">
        <div class="bottom-placeholder">
          <span class="placeholder-label">📋 输出</span>
          <span class="placeholder-hint">AI 执行日志与任务输出将在此显示</span>
        </div>
      </div>
      <!-- 终端 -->
      <div v-else-if="activeTab === 'terminal'" class="bottom-pane">
        <TerminalPanel />
      </div>
      <!-- 管线 -->
      <div v-else-if="activeTab === 'pipeline'" class="bottom-pane">
        <PipelinePanel :novel-id="novelId" :writing="pipelineWriting" />
      </div>
      <!-- 问题 -->
      <div v-else-if="activeTab === 'problems'" class="bottom-pane">
        <div class="bottom-placeholder">
          <span class="placeholder-label">⚠ 问题</span>
          <span class="placeholder-hint">审核 Agent 审查结果将在此显示</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import TerminalPanel from './TerminalPanel.vue'
import PipelinePanel from './PipelinePanel.vue'

interface BottomTabDef {
  id: string
  label: string
}

interface Props {
  visible: boolean
  collapsed: boolean
  activeMode: string
  activeTab: string
  tabs: BottomTabDef[]
  novelId: string
  pipelineWriting: boolean
}

defineProps<Props>()

defineEmits<{
  (e: 'update:activeTab', tabId: string): void
  (e: 'toggle-collapse'): void
}>()
</script>

<style scoped>
.unified-bottom {
  flex-shrink: 0;
  border-top: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-code);
  transition: height var(--shuxia-transition-fast);
  display: flex;
  flex-direction: column;
}

.unified-bottom.collapsed {
  height: 32px;
}

.unified-bottom:not(.collapsed) {
  height: 220px;
}

.unified-bottom.full-mode {
  flex: 1;
  height: auto !important;
}

.bottom-tabs {
  display: flex;
  align-items: center;
  height: 32px;
  padding: 0 8px;
  gap: 2px;
  border-bottom: 1px solid var(--shuxia-border);
  flex-shrink: 0;
}

.bottom-tab {
  padding: 0 12px;
  height: 28px;
  font-size: 11px;
  color: var(--shuxia-text-muted);
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  transition: all var(--shuxia-transition-fast);
}

.bottom-tab:hover {
  color: var(--shuxia-text-primary);
}

.bottom-tab.active {
  color: var(--shuxia-text-primary);
  border-bottom-color: var(--shuxia-accent);
}

.bottom-toggle {
  margin-left: auto;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  color: var(--shuxia-text-muted);
  font-size: 10px;
  cursor: pointer;
}

.bottom-toggle:hover {
  color: var(--shuxia-text-primary);
}

.bottom-content {
  flex: 1;
  overflow: hidden;
  display: flex;
}

.bottom-pane {
  flex: 1;
  overflow-y: auto;
  padding: 8px 12px;
  font-family: var(--shuxia-font-mono);
  font-size: 12px;
}

.bottom-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  gap: 8px;
  color: var(--shuxia-text-muted);
}

.placeholder-label {
  font-size: 14px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
}

.placeholder-hint {
  font-size: 11px;
  color: var(--shuxia-text-muted);
  font-family: var(--shuxia-font-mono);
}
</style>
