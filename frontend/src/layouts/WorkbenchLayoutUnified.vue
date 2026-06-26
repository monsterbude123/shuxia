<template>
  <n-config-provider :theme="darkTheme">
    <div class="unified-layout">
      <!-- ══ TitleBar (36px): Logo + 项目 + ModeTabs + 模型选择 + 窗口控制 ═══ -->
      <header class="unified-titlebar">
        <div class="titlebar-left">
          <span class="titlebar-logo" title="书侠 ShuXia">⊞</span>
          <span class="titlebar-project">{{ projectName }}</span>
        </div>
        <div class="titlebar-center">
          <div class="mode-tabs">
            <button
              v-for="mode in visibleModes"
              :key="mode.id"
              class="mode-tab"
              :class="{ active: activeMode === mode.id }"
              @click="switchMode(mode.id)"
            >
              <span v-if="mode.icon" class="mode-icon">{{ mode.icon }}</span>
              <span class="mode-label">{{ mode.label }}</span>
            </button>
          </div>
          <WorkbenchModeSwitch />
        </div>
        <div class="titlebar-right">
          <n-dropdown
            trigger="click"
            :options="modelOptions"
            @select="handleModelSelect"
          >
            <button class="titlebar-model-btn" title="切换模型">
              <span class="model-icon">⚡</span>
              <span class="model-name">{{ currentModelLabel }}</span>
              <span class="model-arrow">▾</span>
            </button>
          </n-dropdown>
          <button class="titlebar-ctrl" title="最小化" aria-label="最小化" @click="minimizeWindow"><Minus :size="14" /></button>
          <button class="titlebar-ctrl" title="最大化" aria-label="最大化" @click="maximizeWindow"><Square :size="12" /></button>
          <button class="titlebar-ctrl titlebar-close" title="关闭" aria-label="关闭" @click="closeWindow"><X :size="14" /></button>
        </div>
      </header>

      <!-- ═══ 主体区域 ═══ -->
      <div class="unified-body">
        <!-- ── 左侧 TaskPanel ── -->
        <WorkbenchLeftPanel
          :visible="panelVisibility.taskPanel"
          :panel-width="panelWidths.taskPanel"
          :tasks="taskList"
          @select-task="selectTask"
          @create-task="createNewTask"
          @resize="(e: MouseEvent) => startResize('taskPanel', 1, 200, 400, e)"
          @toggle="panelVisibility.taskPanel = !panelVisibility.taskPanel"
        />

        <!-- ── 中间区域：AgentChat + Editor ── -->
        <main class="unified-center">
          <!-- AgentChat 面板 -->
          <div
            class="agent-group"
            :class="{ 'agent-fullwidth': activeMode === 'agent' }"
          >
            <aside
              class="agent-chat"
              :style="activeMode === 'agent' ? {} : { width: panelWidths.agentChat + 'px' }"
            >
              <div class="panel-header">
                <div class="agent-tabs">
                  <button
                    class="agent-tab"
                    :class="{ active: agentTab === 'chat' }"
                    @click="agentTab = 'chat'"
                  >💬 Chat</button>
                  <button
                    class="agent-tab"
                    :class="{ active: agentTab === 'builder' }"
                    @click="agentTab = 'builder'"
                  >📋 Builder</button>
                </div>
                <PanelHeaderCollapse
                  :collapsed="!panelVisibility.agentChat"
                  title="Chat"
                  side="left"
                  @toggle="panelVisibility.agentChat = !panelVisibility.agentChat"
                />
              </div>
              <div v-show="panelVisibility.agentChat" class="agent-content">
                <TaskPanelChat
                  v-if="agentTab === 'chat'"
                  @diff-accept="onDiffAccept"
                  @diff-reject="onDiffReject"
                  @diff-ask="onDiffAsk"
                />
                <TaskPanelBuilder v-else />
              </div>
            </aside>
            <div
              v-if="activeMode !== 'agent'"
              class="resize-handle resize-handle--agent"
              @mousedown="startResize('agentChat', 1, 240, 480, $event)"
            />
          </div>

          <!-- Editor 区域 -->
          <div
            class="editor-area"
            :class="{
              'editor-fullwidth': activeMode === 'doc',
              'settings-mode': activeMode === 'settings',
            }"
          >
            <!-- 编辑器模式面板头 -->
            <div v-if="activeMode !== 'doc' && activeMode !== 'settings'" class="panel-header">
              <span class="panel-title">编辑器</span>
              <PanelHeaderCollapse
                :collapsed="!panelVisibility.editor"
                title="编辑器"
                side="left"
                @toggle="panelVisibility.editor = !panelVisibility.editor"
              />
            </div>
            <!-- 文档浏览模式 -->
            <DocBrowserView v-if="activeMode === 'doc'" />
            <!-- 设置模式 -->
            <div v-else-if="activeMode === 'settings'" class="settings-panel">
              <div class="settings-tabs">
                <button
                  class="settings-tab"
                  :class="{ active: settingsTab === 'general' }"
                  @click="settingsTab = 'general'"
                >⚙ 常规</button>
                <button
                  class="settings-tab"
                  :class="{ active: settingsTab === 'rules' }"
                  @click="settingsTab = 'rules'"
                >📜 规则</button>
              </div>
              <div class="settings-tab-content">
                <SettingsView v-if="settingsTab === 'general'" />
                <RuleManager v-else />
              </div>
            </div>
            <!-- 编辑器模式 -->
            <template v-else>
              <TabBar
                @select="handleTabSelect"
                @close="handleTabClose"
                @close-others="handleTabCloseOthers"
                @close-right="handleTabCloseRight"
                @switch-view="handleTabSwitchView"
              />
              <div v-show="panelVisibility.editor" class="editor-content-wrap">
                <EditorView v-if="activeView === 'editor'" :novel-id="novelId" />
                <GraphView v-else-if="activeView === 'graph'" />
                <TableView v-else-if="activeView === 'table'" />
                <PipelineView v-else-if="activeView === 'pipeline'" :novel-id="novelId" :chapter-number="activeChapterNum" />
              </div>
            </template>
          </div>
        </main>

        <!-- ── 右侧切换面板 ── -->
        <AgentInspector
          v-if="activeMode === 'agent'"
        />
        <WorkbenchRightPanel
          v-else
          :visible="panelVisibility.rightPanel"
          :panel-width="panelWidths.rightPanel"
          :novel-id="novelId"
          :active-chapter-num="activeChapterNum"
          :active-tab="rightTab"
          @update:active-tab="(t: RightTab) => rightTab = t"
          @open-file="openFileInEditor"
          @resize="(e: MouseEvent) => startResize('rightPanel', -1, 200, 400, e)"
          @inspector-regenerate="onInspectorRegenerate"
          @inspector-snapshot="onInspectorSnapshot"
          @toggle="panelVisibility.rightPanel = !panelVisibility.rightPanel"
        />
      </div>

      <!-- ═══ BottomPanel ═══ -->
      <WorkbenchBottomPanel
        :visible="panelVisibility.bottomPanel"
        :collapsed="bottomPanelCollapsed"
        :active-mode="activeMode"
        :active-tab="activeBottomTab"
        :tabs="bottomTabs"
        :novel-id="novelId"
        :pipeline-writing="pipelineWriting"
        @update:active-tab="(t: string) => activeBottomTab = t"
        @toggle-collapse="bottomPanelCollapsed = !bottomPanelCollapsed"
      />

      <!-- ═══ 建议条 ═══ -->
      <div v-if="suggestions.length > 0 && !suggestionsCollapsed" class="unified-suggestions">
        <div class="suggestions-header">
          <span class="suggestions-icon">💡</span>
          <span class="suggestions-title">{{ suggestions.length }} 条建议</span>
          <button class="suggestions-close" @click="suggestionsCollapsed = true">✕</button>
        </div>
        <div class="suggestions-list">
          <div v-for="(s, i) in suggestions" :key="i" class="suggestion-item" :class="`sug-${s.type}`">
            <span class="sug-icon">{{ suggestionIcon(s.type) }}</span>
            <span class="sug-text">{{ s.message }}</span>
          </div>
        </div>
      </div>

      <!-- ═══ StatusBar (24px) ═══ -->
      <StatusBar />
    </div>
  </n-config-provider>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { darkTheme } from 'naive-ui'
import { useTaskPanelStore, type BuilderTask } from '../stores/taskPanel'
import { useTabStore, type Tab } from '../stores/tabStore'
import { useModelRouter } from '../composables/useModelRouter'
import TaskPanelChat from '../components/workbench/TaskPanelChat.vue'
import TaskPanelBuilder from '../components/workbench/TaskPanelBuilder.vue'
import TabBar from '../components/workbench/TabBar.vue'
import EditorView from '../components/workbench/views/EditorView.vue'
import GraphView from '../components/workbench/views/GraphView.vue'
import TableView from '../components/workbench/views/TableView.vue'
import PipelineView from '../components/workbench/views/PipelineView.vue'
import StatusBar from '../components/layout/StatusBar.vue'
import SettingsView from '../views/SettingsView.vue'
import RuleManager from '../views/settings/RuleManager.vue'
import WorkbenchLeftPanel from '../components/workbench/WorkbenchLeftPanel.vue'
import WorkbenchRightPanel from '../components/workbench/WorkbenchRightPanel.vue'
import WorkbenchBottomPanel from '../components/workbench/WorkbenchBottomPanel.vue'
import AgentInspector from '../components/workbench/AgentInspector.vue'
import DocBrowserView from '../views/workbench/DocBrowserView.vue'
import PanelHeaderCollapse from '../components/common/PanelHeaderCollapse.vue'
import { Minus, Square, X } from 'lucide-vue-next'
import { getSuggestions, type WritingSuggestion } from '../api/writing'
import { useWorkbenchMode } from '@/composables/useWorkbenchMode'
import WorkbenchModeSwitch from '@/components/layout/WorkbenchModeSwitch.vue'

// ── 路由 / Store ──
const route = useRoute()
const novelId = computed(() => (route.params.novelId as string) || '')
const taskPanelStore = useTaskPanelStore()
const tabStore = useTabStore()

// ── 项目名称 ──
const projectName = computed(() => novelId.value ? `ShuXia · ${novelId.value}` : 'ShuXia')

// ── 模型路由 ──
const { availableModels, effectiveModelId, setGlobalDefault, loadModelsFromServer } = useModelRouter()
const modelOptions = computed(() =>
  availableModels.value.map((m) => ({
    label: `${m.name} (${m.provider})`,
    key: m.id,
    disabled: !m.available,
  }))
)
const currentModelLabel = computed(() => {
  const m = availableModels.value.find((x) => x.id === effectiveModelId.value)
  return m ? m.name : '选择模型'
})
function handleModelSelect(key: string) {
  setGlobalDefault(key)
}

// ── ModeTabs ──
type WorkbenchMode = 'follow' | 'agent' | 'editor' | 'doc' | 'settings' | 'terminal'
interface ModeDef {
  id: WorkbenchMode
  label: string
  icon: string
}
const modes: ModeDef[] = [
  { id: 'follow', label: '实时跟随', icon: '' },
  { id: 'agent', label: '智能体', icon: '🤖' },
  { id: 'editor', label: '编辑器', icon: '📝' },
  { id: 'doc', label: '文档', icon: '📖' },
  { id: 'settings', label: '设置', icon: '⚙' },
  { id: 'terminal', label: '终端', icon: '⌨' },
]
const activeMode = ref<WorkbenchMode>('follow')

// ── 工作台模式（便利/专家） ──
const workbenchMode = useWorkbenchMode()
const visibleModes = computed(() => {
  if (workbenchMode.currentMode.value === 'convenience') {
    return modes.filter(m => ['follow', 'editor', 'doc', 'settings'].includes(m.id))
  }
  return modes
})

// ── 面板可见性与宽度 ──
interface PanelVisibility {
  taskPanel: boolean
  agentChat: boolean
  editor: boolean
  rightPanel: boolean
  bottomPanel: boolean
  agentInspector: boolean
}
interface PanelWidths {
  taskPanel: number
  agentChat: number
  rightPanel: number
}

const LS_VIS_KEY = 'shuxia-unified-visibility'
const LS_WIDTH_KEY = 'shuxia-unified-widths'

function loadVisibility(): PanelVisibility {
  try {
    const raw = localStorage.getItem(LS_VIS_KEY)
    if (raw) return { ...defaultVisibility, ...JSON.parse(raw) }
  } catch { /* */ }
  return { ...defaultVisibility }
}
function loadWidths(): PanelWidths {
  try {
    const raw = localStorage.getItem(LS_WIDTH_KEY)
    if (raw) return { ...defaultWidths, ...JSON.parse(raw) }
  } catch { /* */ }
  return { ...defaultWidths }
}

const defaultVisibility: PanelVisibility = {
  taskPanel: true, agentChat: true, editor: true, rightPanel: true, bottomPanel: true,
  agentInspector: true,
}
const defaultWidths: PanelWidths = { taskPanel: 260, agentChat: 320, rightPanel: 260 }

const panelVisibility = ref<PanelVisibility>(loadVisibility())
const panelWidths = ref<PanelWidths>(loadWidths())

watch(panelVisibility, (v) => {
  try { localStorage.setItem(LS_VIS_KEY, JSON.stringify(v)) } catch { /* */ }
}, { deep: true })
watch(panelWidths, (w) => {
  try { localStorage.setItem(LS_WIDTH_KEY, JSON.stringify(w)) } catch { /* */ }
}, { deep: true })

function switchMode(mode: WorkbenchMode) {
  activeMode.value = mode
  switch (mode) {
    case 'follow':
      panelVisibility.value = { taskPanel: true, agentChat: true, editor: true, rightPanel: true, bottomPanel: true, agentInspector: false }
      bottomPanelCollapsed.value = false
      break
    case 'agent':
      panelVisibility.value = { taskPanel: true, agentChat: true, editor: false, rightPanel: true, bottomPanel: true, agentInspector: true }
      break
    case 'editor':
      panelVisibility.value = { taskPanel: false, agentChat: true, editor: true, rightPanel: true, bottomPanel: true, agentInspector: false }
      break
    case 'doc':
      panelVisibility.value = { taskPanel: false, agentChat: false, editor: true, rightPanel: false, bottomPanel: true, agentInspector: false }
      break
    case 'settings':
      panelVisibility.value = { taskPanel: false, agentChat: false, editor: true, rightPanel: false, bottomPanel: false, agentInspector: false }
      break
    case 'terminal':
      panelVisibility.value = { taskPanel: false, agentChat: false, editor: false, rightPanel: false, bottomPanel: true, agentInspector: false }
      bottomPanelCollapsed.value = false
      break
  }
}

// ── AgentChat Tab ──
const agentTab = ref<'chat' | 'builder'>('chat')

function onDiffAccept(diffId: string) { taskPanelStore.acceptDiff(diffId) }
function onDiffReject(diffId: string) { taskPanelStore.rejectDiff(diffId) }
function onDiffAsk(diffId: string) { void diffId }

// ── 左侧任务列表 ──
const taskList = computed<BuilderTask[]>(() => taskPanelStore.tasks)
function selectTask(taskId: string) { taskPanelStore.activeTaskId = taskId }
function createNewTask() {
  agentTab.value = 'builder'
  panelVisibility.value.agentChat = true
  if (activeMode.value === 'doc' || activeMode.value === 'terminal') {
    switchMode('follow')
  }
}

// ── 编辑器 Tab ──
const activeView = computed(() => tabStore.activeTab?.type || 'editor')
function handleTabSelect(tabId: string) { tabStore.setActiveTab(tabId) }
function handleTabClose(tabId: string) { tabStore.closeTab(tabId) }
function handleTabCloseOthers(tabId: string) { tabStore.closeOthers(tabId) }
function handleTabCloseRight(tabId: string) { tabStore.closeRight(tabId) }
function handleTabSwitchView(payload: { tabId: string; type: string }) {
  const tab = tabStore.tabs.find((t) => t.id === payload.tabId)
  if (tab) tab.type = payload.type as Tab['type']
}

// ── 右侧面板 Tab ──
type RightTab = 'files' | 'inspector' | 'skills'
const rightTab = ref<RightTab>('files')

// ── 设置子 Tab ──
const settingsTab = ref<'general' | 'rules'>('general')

// ── 章节级透明化 ──
const activeChapterNum = computed<number | undefined>(() => {
  const path = tabStore.activeTab?.path || ''
  const m = path.match(/^\/chapter\/(\d+)$/)
  return m ? Number(m[1]) : undefined
})

let userOverrideRightTab = false
watch(rightTab, () => { userOverrideRightTab = true })
watch(() => tabStore.activeTabId, () => { userOverrideRightTab = false })
watch(activeChapterNum, (num) => {
  if (num !== undefined && !userOverrideRightTab) {
    rightTab.value = 'inspector'
  }
}, { immediate: true })

// ── 文件树 → 编辑器 ──
function openFileInEditor(payload: { id: string; name: string }) {
  if (activeMode.value === 'agent' || activeMode.value === 'terminal' || activeMode.value === 'settings') {
    switchMode('follow')
  }
  tabStore.openTab({
    title: payload.name,
    path: `/file/${payload.id}`,
    type: 'editor',
    filePath: payload.name,
    icon: 'file-text',
  })
}

// ── BottomPanel ──
interface BottomTabDef { id: string; label: string }
const bottomTabs: BottomTabDef[] = [
  { id: 'output', label: '输出' },
  { id: 'terminal', label: '终端' },
  { id: 'pipeline', label: '管线' },
  { id: 'problems', label: '问题' },
]
const activeBottomTab = ref('output')
const bottomPanelCollapsed = ref(false)
const pipelineWriting = computed(() => taskPanelStore.isRunning)

// ── ContextInspector 事件处理 ──
function onInspectorRegenerate(payload: { novelId: string; chapterNum: number }) {
  activeBottomTab.value = 'pipeline'
  if (bottomPanelCollapsed.value) bottomPanelCollapsed.value = false
  void payload
}
function onInspectorSnapshot(payload: { snapshotId: string }) { void payload }

// ── 面板拖拽 ──
const isResizing = ref(false)

function startResize(
  panelKey: keyof PanelWidths,
  direction: 1 | -1,
  min: number,
  max: number,
  e: MouseEvent,
) {
  e.preventDefault()
  isResizing.value = true
  const startX = e.clientX
  const startW = panelWidths.value[panelKey]
  let rafId = 0
  let pendingW = startW

  const onMove = (ev: MouseEvent) => {
    if (!isResizing.value) return
    const delta = (ev.clientX - startX) * direction
    pendingW = Math.max(min, Math.min(max, startW + delta))
    if (!rafId) {
      rafId = requestAnimationFrame(() => {
        panelWidths.value[panelKey] = pendingW
        rafId = 0
      })
    }
  }
  const onUp = () => {
    isResizing.value = false
    if (rafId) cancelAnimationFrame(rafId)
    panelWidths.value[panelKey] = pendingW
    document.removeEventListener('mousemove', onMove)
    document.removeEventListener('mouseup', onUp)
    document.body.classList.remove('unified-resizing')
  }
  document.body.classList.add('unified-resizing')
  document.addEventListener('mousemove', onMove)
  document.addEventListener('mouseup', onUp)
}

// ── 窗口控制 ──
async function minimizeWindow() {
  try { const { getCurrentWindow } = await import('@tauri-apps/api/window'); await getCurrentWindow().minimize() } catch { /* */ }
}
async function maximizeWindow() {
  try { const { getCurrentWindow } = await import('@tauri-apps/api/window'); await getCurrentWindow().toggleMaximize() } catch { /* */ }
}
async function closeWindow() {
  try { const { getCurrentWindow } = await import('@tauri-apps/api/window'); await getCurrentWindow().close() } catch { /* */ }
}

// ── 深色主题 ──
const prevTheme = ref<string | null>(null)

// ── AI 建议 ──
const suggestions = ref<WritingSuggestion[]>([])
const suggestionsCollapsed = ref(false)

function suggestionIcon(type: string): string {
  const icons: Record<string, string> = {
    foreshadow_stale: '🔮', character_absent: '👤', context_hole: '🕳',
    word_frequency: '📊', world_violation: '🌍',
  }
  return icons[type] || '💡'
}

async function fetchSuggestions() {
  if (!novelId.value) return
  try {
    const { data } = await getSuggestions(novelId.value)
    suggestions.value = data.suggestions || []
  } catch { /* */ }
}

watch(novelId, (id) => {
  if (id) { suggestionsCollapsed.value = false; fetchSuggestions() }
})

onMounted(() => {
  prevTheme.value = document.documentElement.getAttribute('data-theme')
  document.documentElement.setAttribute('data-theme', 'dark')
  loadModelsFromServer()
})
onUnmounted(() => {
  if (prevTheme.value) {
    document.documentElement.setAttribute('data-theme', prevTheme.value)
  } else {
    document.documentElement.removeAttribute('data-theme')
  }
})
</script>

<style scoped>
/* ═══════════════════════════════════════════════════════════════
   统一工作台布局引擎 — Trae 风格 + 透明化恢复
   ══════════════════════════════════════════════════════════════ */
.unified-layout {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
  background: var(--shuxia-bg-base);
  color: var(--shuxia-text-primary);
}

/* ── TitleBar ── */
.unified-titlebar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 36px;
  flex-shrink: 0;
  background: var(--shuxia-bg-code);
  border-bottom: 1px solid var(--shuxia-border);
  -webkit-app-region: drag;
}

.titlebar-left {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 12px;
  -webkit-app-region: no-drag;
}

.titlebar-logo { font-size: 16px; color: var(--shuxia-accent); font-weight: 700; }
.titlebar-project { font-size: 12px; color: var(--shuxia-text-secondary); font-family: var(--shuxia-font-mono); }

.titlebar-center {
  flex: 1;
  display: flex;
  justify-content: center;
  -webkit-app-region: no-drag;
}

.titlebar-right {
  display: flex;
  align-items: center;
  gap: 4px;
  padding-right: 4px;
  -webkit-app-region: no-drag;
}

.titlebar-model-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  height: 26px;
  padding: 0 10px;
  background: transparent;
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-xs);
  color: var(--shuxia-text-secondary);
  font-size: 12px;
  cursor: pointer;
  transition: all var(--shuxia-transition-fast);
}
.titlebar-model-btn:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
  border-color: var(--shuxia-accent-border);
}
.model-icon { color: var(--shuxia-accent); font-size: 11px; }
.model-name { max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.model-arrow { font-size: 10px; opacity: 0.6; }

.titlebar-ctrl {
  width: 36px; height: 36px;
  display: flex; align-items: center; justify-content: center;
  background: transparent; border: none;
  color: var(--shuxia-text-muted); font-size: 14px; cursor: pointer;
}
.titlebar-ctrl:hover { background: var(--shuxia-bg-hover); color: var(--shuxia-text-primary); }
.titlebar-close:hover { background: var(--shuxia-error); color: #fff; }

/* ── ModeTabs ── */
.mode-tabs { display: flex; align-items: center; gap: 2px; height: 100%; padding: 0 8px; }
.mode-tab {
  display: flex; align-items: center; gap: 6px;
  padding: 0 12px; height: 28px;
  background: transparent; border: none; border-radius: var(--shuxia-radius-xs);
  color: var(--shuxia-text-muted); font-size: 12px; cursor: pointer;
  transition: all var(--shuxia-transition-fast); white-space: nowrap;
}
.mode-tab:hover { background: var(--shuxia-bg-hover); color: var(--shuxia-text-primary); }
.mode-tab.active { background: var(--shuxia-accent-soft); color: var(--shuxia-accent); }
.mode-icon { font-size: 14px; }
.mode-label { font-weight: 500; }

/* ── 主体区域 ── */
.unified-body { flex: 1; display: flex; min-height: 0; }

/* ── AgentChat ── */
.agent-group { display: flex; flex-direction: row; }
.agent-group.agent-fullwidth { flex: 1; }
.agent-group.agent-fullwidth .agent-chat { flex: 1; width: auto !important; border-right: none; }

.agent-chat {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  border-right: 1px solid var(--shuxia-border);
  transition: width var(--shuxia-transition-base), flex var(--shuxia-transition-base);
}

.panel-header {
  height: 36px; flex-shrink: 0;
  display: flex; align-items: center; gap: 8px;
  padding: 0 10px;
  border-bottom: 1px solid var(--shuxia-divider);
  user-select: none;
}

.agent-tabs { display: flex; gap: 2px; }
.agent-tab {
  height: 26px; padding: 0 12px; font-size: 12px;
  color: var(--shuxia-text-muted); background: transparent; border: none;
  border-bottom: 2px solid transparent; cursor: pointer;
  transition: all var(--shuxia-transition-fast);
}
.agent-tab:hover { color: var(--shuxia-text-primary); }
.agent-tab.active { color: var(--shuxia-accent); border-bottom-color: var(--shuxia-accent); }

.agent-content { flex: 1; overflow: hidden; display: flex; flex-direction: column; }

/* ── Editor ── */
.unified-center { flex: 1; display: flex; min-width: 0; }

.editor-area {
  flex: 1; display: flex; flex-direction: column;
  min-width: 0; background: var(--shuxia-bg-base);
}
.editor-area.editor-fullwidth { flex: 1; }
.editor-area.settings-mode { background: var(--shuxia-bg-surface); }
.editor-content-wrap { flex: 1; overflow: hidden; min-height: 0; }

.settings-panel { flex: 1; overflow-y: auto; padding: 16px; }
.settings-tabs { display: flex; gap: 2px; margin-bottom: 12px; border-bottom: 1px solid var(--shuxia-border); padding-bottom: 0; }
.settings-tab {
  padding: 6px 16px; font-size: 13px; background: transparent; border: none;
  border-bottom: 2px solid transparent; color: var(--shuxia-text-muted); cursor: pointer;
  transition: all var(--shuxia-transition-fast);
}
.settings-tab:hover { color: var(--shuxia-text-primary); }
.settings-tab.active { color: var(--shuxia-accent); border-bottom-color: var(--shuxia-accent); }
.settings-tab-content { flex: 1; overflow: hidden; }

/* ── 拖拽分隔条 ── */
.resize-handle {
  width: 4px; flex-shrink: 0;
  background: transparent; cursor: col-resize;
  transition: background var(--shuxia-transition-fast); z-index: 10;
}
.resize-handle:hover,
.resize-handle:active { background: var(--shuxia-accent); }

/* ── Panel collapse/expand animation ── */
.panel-slide-enter-active,
.panel-slide-leave-active {
  transition: opacity var(--shuxia-transition-fast), max-width var(--shuxia-transition-fast);
  overflow: hidden;
}
.panel-slide-enter-from,
.panel-slide-leave-to { opacity: 0; max-width: 0; }

/* ── AI 建议条 ── */
.unified-suggestions {
  flex-shrink: 0; border-top: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-elevated); max-height: 120px; overflow-y: auto;
}
.suggestions-header {
  display: flex; align-items: center; gap: 6px;
  padding: 4px 12px; background: var(--shuxia-bg-code);
  border-bottom: 1px solid var(--shuxia-divider);
}
.suggestions-icon { font-size: 12px; }
.suggestions-title { font-size: 11px; font-weight: 500; color: var(--shuxia-text-secondary); }
.suggestions-close {
  margin-left: auto; background: transparent; border: none;
  color: var(--shuxia-text-muted); font-size: 10px; cursor: pointer; padding: 2px 4px;
}
.suggestions-close:hover { color: var(--shuxia-text-primary); }
.suggestions-list { display: flex; flex-direction: column; padding: 4px 0; }
.suggestion-item {
  display: flex; align-items: center; gap: 8px; padding: 3px 12px;
  font-size: 11px; transition: background var(--shuxia-transition-fast);
}
.suggestion-item:hover { background: var(--shuxia-bg-hover); }
.sug-icon { font-size: 12px; flex-shrink: 0; }
.sug-text { color: var(--shuxia-text-secondary); line-height: 1.4; }
.sug-foreshadow_stale { border-left: 3px solid var(--shuxia-warning); }
.sug-character_absent { border-left: 3px solid var(--shuxia-error); }
.sug-context_hole { border-left: 3px solid var(--shuxia-info); }
.sug-word_frequency { border-left: 3px solid var(--shuxia-accent); }
.sug-world_violation { border-left: 3px solid var(--shuxia-warning); }

/* ── 模式切换动画 ── */
.unified-center > * {
  transition: flex var(--shuxia-transition-base), width var(--shuxia-transition-base), opacity var(--shuxia-transition-fast);
}
</style>

<!-- 全局样式：拖拽预览线 + 性能优化 -->
<style>
body.unified-resizing {
  cursor: col-resize !important;
  user-select: none !important;
}
body.unified-resizing .resize-handle {
  background: var(--shuxia-accent) !important;
}
body.unified-resizing .agent-chat,
body.unified-resizing .task-panel,
body.unified-resizing .right-panel,
body.unified-resizing .unified-center > * {
  transition: none !important;
}
</style>
