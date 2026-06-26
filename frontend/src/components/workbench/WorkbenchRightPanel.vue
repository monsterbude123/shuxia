<template>
  <div class="right-group">
    <div
      class="resize-handle resize-handle--right"
      @mousedown="$emit('resize', $event)"
    />
    <aside class="right-panel" :style="{ width: panelWidth + 'px' }">
      <div class="panel-header right-panel-header">
        <div class="right-tabs">
          <button
            class="right-tab"
            :class="{ active: activeTab === 'files' }"
            @click="$emit('update:activeTab', 'files')"
            title="文件"
          >📁 文件</button>
          <button
            class="right-tab"
            :class="{ active: activeTab === 'inspector' }"
            @click="$emit('update:activeTab', 'inspector')"
            title="检查器"
          >🔍 检查器</button>
          <button
            class="right-tab"
            :class="{ active: activeTab === 'skills' }"
            @click="$emit('update:activeTab', 'skills')"
            title="Skills"
          >🛠 Skills</button>
        </div>
        <PanelHeaderCollapse
          :collapsed="!visible"
          side="right"
          @toggle="$emit('toggle')"
        />
      </div>
      <div v-show="visible" class="right-panel-content">
        <FileTree
          v-if="activeTab === 'files'"
          :novel-id="novelId"
          @open-file="$emit('open-file', $event)"
        />
        <ContextInspector
          v-else-if="activeTab === 'inspector'"
          :novel-id="novelId"
          :chapter-num="activeChapterNum"
          @regenerate="$emit('inspector-regenerate', $event)"
          @save-snapshot="$emit('inspector-snapshot', $event)"
        />
        <template v-if="activeTab === 'skills'">
          <SkillManager />
          <div class="skills-footer">
            <NButton text type="primary" @click="$router.push('/settings/skills')">
              管理全部 Skills →
            </NButton>
          </div>
        </template>
      </div>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { NButton } from 'naive-ui'
import FileTree from './FileTree.vue'
import ContextInspector from './ContextInspector.vue'
import SkillManager from '../../views/settings/SkillManager.vue'
import PanelHeaderCollapse from '../common/PanelHeaderCollapse.vue'

type RightTab = 'files' | 'inspector' | 'skills'

interface Props {
  visible: boolean
  panelWidth: number
  novelId: string
  activeChapterNum: number | undefined
  activeTab: RightTab
}

defineProps<Props>()

defineEmits<{
  (e: 'update:activeTab', tab: RightTab): void
  (e: 'open-file', payload: { id: string; name: string }): void
  (e: 'resize', event: MouseEvent): void
  (e: 'inspector-regenerate', payload: { novelId: string; chapterNum: number }): void
  (e: 'inspector-snapshot', payload: { snapshotId: string }): void
  (e: 'toggle'): void
}>()
</script>

<style scoped>
.right-group {
  display: flex;
  flex-direction: row;
}

.right-panel {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  border-right: none;
  border-left: 1px solid var(--shuxia-border);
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

.right-panel-header {
  justify-content: flex-start;
}

.right-tabs {
  display: flex;
  gap: 2px;
}

.right-tab {
  height: 26px;
  padding: 0 10px;
  font-size: 11px;
  color: var(--shuxia-text-muted);
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  transition: all var(--shuxia-transition-fast);
  white-space: nowrap;
}

.right-tab:hover {
  color: var(--shuxia-text-primary);
}

.right-tab.active {
  color: var(--shuxia-accent);
  border-bottom-color: var(--shuxia-accent);
}

.right-panel-content {
  flex: 1;
  overflow-y: auto;
}

.skills-footer {
  padding: 10px 12px;
  border-top: 1px solid var(--shuxia-divider);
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
