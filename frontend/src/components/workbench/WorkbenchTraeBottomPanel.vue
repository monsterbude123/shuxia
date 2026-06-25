<template>
  <div class="editor-bottom-panel" :class="{ collapsed: collapsed, 'full-mode': terminalFullMode }">
    <div class="bottom-panel-tabs">
      <button
        v-for="tab in tabs"
        :key="tab"
        class="bottom-tab"
        :class="{ active: activeTab === tab }"
        @click="$emit('update:activeTab', tab)"
      >{{ tab }}</button>
      <button
        v-if="!terminalFullMode"
        class="bottom-panel-toggle"
        @click="$emit('toggle-collapse')"
      >{{ collapsed ? '▲' : '▼' }}</button>
    </div>
    <div v-if="!collapsed || terminalFullMode" class="bottom-panel-content">
      <div v-if="activeTab === '终端'" class="terminal-area">
        <span class="terminal-prompt">(base) PS D:\workspace\ai-dev\shuxia&gt;</span>
      </div>
      <div v-else class="bottom-panel-empty">
        <span class="empty-text">{{ activeTab }} — 暂无内容</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
interface Props {
  visible: boolean
  collapsed: boolean
  terminalFullMode: boolean
  activeTab: string
  tabs: string[]
}

defineProps<Props>()

defineEmits<{
  (e: 'update:activeTab', tab: string): void
  (e: 'toggle-collapse'): void
}>()
</script>

<style scoped>
.editor-bottom-panel {
  flex-shrink: 0;
  border-top: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-code);
  transition: height var(--shuxia-transition-fast);
}

.editor-bottom-panel.collapsed { height: 28px; }
.editor-bottom-panel:not(.collapsed) { height: 200px; }
.editor-bottom-panel.full-mode {
  flex: 1;
  height: auto !important;
  border-top: none;
}

.editor-bottom-panel.full-mode .bottom-panel-content {
  height: auto;
  flex: 1;
}

.bottom-panel-tabs {
  display: flex;
  align-items: center;
  height: 28px;
  padding: 0 8px;
  gap: 2px;
  border-bottom: 1px solid var(--shuxia-border);
}

.bottom-tab {
  padding: 0 10px;
  height: 24px;
  font-size: 11px;
  color: var(--shuxia-text-muted);
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
}

.bottom-tab:hover { color: var(--shuxia-text-primary); }
.bottom-tab.active { color: var(--shuxia-text-primary); border-bottom-color: var(--shuxia-accent); }

.bottom-panel-toggle {
  margin-left: auto;
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  color: var(--shuxia-text-muted);
  font-size: 10px;
  cursor: pointer;
}

.bottom-panel-toggle:hover { color: var(--shuxia-text-primary); }

.bottom-panel-content {
  height: calc(100% - 28px);
  overflow-y: auto;
}

.terminal-area {
  padding: 8px 12px;
  font-family: var(--shuxia-font-mono);
  font-size: 12px;
  color: var(--shuxia-text-primary);
}

.terminal-prompt { color: var(--shuxia-success); }

.bottom-panel-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}

.empty-text { font-size: 12px; color: var(--shuxia-text-muted); }
</style>
