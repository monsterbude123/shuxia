<template>
  <Transition name="panel-slide">
    <div v-if="visible" class="trae-editor" :class="{ 'terminal-full': terminalFullMode }">
      <!-- 文件标签栏 -->
      <div class="editor-tabs" v-if="!terminalFullMode">
        <div
          v-for="tab in tabs"
          :key="tab.id"
          class="editor-tab"
          :class="{ active: activeTab === tab.id }"
          @click="$emit('update:activeTab', tab.id)"
        >
          <span class="tab-icon">{{ tab.icon }}</span>
          <span class="tab-name">{{ tab.name }}</span>
          <button class="tab-close" @click.stop="$emit('close-tab', tab.id)">×</button>
        </div>
      </div>

      <!-- 面包屑 + 工具栏 -->
      <div class="editor-toolbar" v-if="!terminalFullMode">
        <div class="editor-breadcrumb">
          <span v-for="(seg, i) in breadcrumb" :key="i" class="breadcrumb-seg">
            <span v-if="i > 0" class="breadcrumb-sep">›</span>
            <span class="breadcrumb-text">{{ seg }}</span>
          </span>
        </div>
        <div class="editor-toolbar-actions">
          <button class="toolbar-btn" :class="{ active: view === 'preview' }" @click="$emit('update:view', 'preview')">预览</button>
          <button class="toolbar-btn" :class="{ active: view === 'markdown' }" @click="$emit('update:view', 'markdown')">Markdown</button>
        </div>
      </div>

      <!-- 编辑器内容区 -->
      <div class="editor-content" v-if="!terminalFullMode">
        <div class="editor-markdown" v-if="view === 'markdown'">
          <div class="md-line" v-for="(line, i) in markdownLines" :key="i">
            <span class="line-num">{{ i + 1 }}</span>
            <span class="line-content" :class="lineClass(line)">{{ line }}</span>
          </div>
        </div>
        <div class="editor-preview" v-else>
          <p>预览模式</p>
        </div>
      </div>

      <!-- 底部面板（终端等） -->
      <WorkbenchTraeBottomPanel
        :visible="!terminalFullMode ? true : false"
        :collapsed="bottomPanelCollapsed"
        :terminal-full-mode="terminalFullMode"
        :active-tab="activeBottomTab"
        :tabs="bottomTabs"
        @update:active-tab="(t: string) => $emit('update:bottomTab', t)"
        @toggle-collapse="$emit('toggle-bottom')"
      />
    </div>
  </Transition>
</template>

<script setup lang="ts">
import WorkbenchTraeBottomPanel from './WorkbenchTraeBottomPanel.vue'

interface TabDef {
  id: string
  name: string
  icon: string
}

interface Props {
  visible: boolean
  terminalFullMode: boolean
  tabs: TabDef[]
  activeTab: string
  breadcrumb: string[]
  view: 'preview' | 'markdown'
  bottomPanelCollapsed: boolean
  activeBottomTab: string
  bottomTabs: string[]
  markdownLines: string[]
}

defineProps<Props>()

defineEmits<{
  (e: 'update:activeTab', tabId: string): void
  (e: 'close-tab', tabId: string): void
  (e: 'update:view', view: 'preview' | 'markdown'): void
  (e: 'toggle-bottom'): void
  (e: 'update:bottomTab', tab: string): void
}>()

function lineClass(line: string): string {
  if (line.startsWith('# ')) return 'md-h1'
  if (line.startsWith('## ')) return 'md-h2'
  if (line.startsWith('- ')) return 'md-list'
  if (line.startsWith('**') && line.endsWith('**')) return 'md-bold'
  return ''
}
</script>

<style scoped>
.trae-editor {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: var(--shuxia-bg-base);
}

.editor-tabs {
  display: flex;
  align-items: center;
  height: 36px;
  background: var(--shuxia-bg-code);
  border-bottom: 1px solid var(--shuxia-border);
  overflow-x: auto;
  flex-shrink: 0;
}

.editor-tab {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 12px;
  height: 100%;
  font-size: 12px;
  color: var(--shuxia-text-muted);
  background: transparent;
  border: none;
  border-right: 1px solid var(--shuxia-border);
  cursor: pointer;
  white-space: nowrap;
  transition: all var(--shuxia-transition-fast);
}

.editor-tab:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
}

.editor-tab.active {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-base);
  border-bottom: 2px solid var(--shuxia-accent);
}

.tab-icon { font-size: 12px; }
.tab-name { font-family: var(--shuxia-font-mono); }

.tab-close {
  width: 16px;
  height: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--shuxia-radius-xs);
  color: var(--shuxia-text-muted);
  font-size: 12px;
  cursor: pointer;
  opacity: 0;
  transition: opacity var(--shuxia-transition-fast);
}

.editor-tab:hover .tab-close { opacity: 1; }
.tab-close:hover { background: var(--shuxia-bg-hover); color: var(--shuxia-text-primary); }

.editor-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 28px;
  padding: 0 12px;
  background: var(--shuxia-bg-surface);
  border-bottom: 1px solid var(--shuxia-border);
  flex-shrink: 0;
}

.editor-breadcrumb {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--shuxia-text-muted);
}

.breadcrumb-sep { color: var(--shuxia-text-muted); opacity: 0.5; }
.breadcrumb-text { cursor: pointer; }
.breadcrumb-text:hover { color: var(--shuxia-text-primary); }

.editor-toolbar-actions { display: flex; gap: 4px; }

.toolbar-btn {
  padding: 2px 8px;
  font-size: 11px;
  color: var(--shuxia-text-muted);
  background: transparent;
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-xs);
  cursor: pointer;
}

.toolbar-btn:hover { color: var(--shuxia-text-primary); background: var(--shuxia-bg-hover); }

.toolbar-btn.active {
  color: var(--shuxia-accent);
  border-color: var(--shuxia-accent-border);
  background: var(--shuxia-accent-soft);
}

.editor-content {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
}

.editor-markdown {
  padding: 16px 24px;
  font-family: var(--shuxia-font-mono);
  font-size: 13px;
  line-height: 1.7;
}

.md-line { display: flex; gap: 16px; }

.line-num {
  width: 32px;
  text-align: right;
  color: var(--shuxia-text-muted);
  opacity: 0.4;
  user-select: none;
  flex-shrink: 0;
  font-size: 12px;
}

.line-content { flex: 1; color: var(--shuxia-text-primary); }

.md-h1 { color: var(--shuxia-accent); font-weight: 700; font-size: 16px; }
.md-h2 { color: var(--shuxia-accent); font-weight: 600; font-size: 14px; }
.md-list { color: var(--shuxia-text-secondary); }
.md-bold { font-weight: 700; color: var(--shuxia-text-primary); }

.editor-preview { padding: 24px; color: var(--shuxia-text-muted); }

.trae-editor.terminal-full { flex: 1; }
</style>
