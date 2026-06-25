<template>
  <n-config-provider :theme="darkTheme">
    <div class="workbench-layout">
      <!-- ═══ TopBar 36px ═══ -->
      <header class="workbench-topbar">
        <TopBar @search="showSearch = true" @command-palette="showSearch = true" />
      </header>

      <!-- ═══ 中间行：ActivityBar + Sidebar + MainArea + RightPanel ═══ -->
      <div class="workbench-middle">
        <!-- ActivityBar 48px -->
        <nav class="activitybar">
          <div class="activitybar-icons">
            <button class="activitybar-btn" :class="{ active: sidebarVisible }" @click="sidebarVisible = !sidebarVisible" title="文件 (Ctrl+Shift+E)">📁</button>
            <button class="activitybar-btn" @click="showSearch = true" title="搜索 (Ctrl+Shift+F)">🔍</button>
            <button class="activitybar-btn" :class="{ active: activeRightTab === 'agent' && rightPanelVisible }" @click="openAgentBuilder" title="Agent Builder (Ctrl+Shift+A)">🤖</button>
            <button class="activitybar-btn" :class="{ active: activeRightTab === 'skill' && rightPanelVisible }" @click="openSkillPanel" title="Skill 面板 (Ctrl+Shift+K)">⚡</button>
            <button class="activitybar-btn" @click="goToSettings" title="设置">⚙️</button>
          </div>
          <div class="activitybar-bottom">
            <button class="activitybar-btn" @click="goToAccount" title="账户">👤</button>
          </div>
        </nav>

        <!-- Sidebar 220px (可拖拽) -->
        <Transition name="panel-slide">
          <div v-if="sidebarVisible" class="sidebar-group">
            <aside class="sidebar" :style="{ width: sidebarWidth + 'px' }">
              <div class="sidebar-titlebar">
                <span class="sidebar-title">📁 文件归档</span>
                <div class="sidebar-actions">
                  <button class="sidebar-action-btn" title="新建文件">+</button>
                  <button class="sidebar-action-btn" title="搜索文件">🔍</button>
                </div>
              </div>
              <div class="sidebar-content">
                <FileTree />
              </div>
            </aside>
            <div
              class="resize-handle resize-handle--sidebar"
              @mousedown="startSidebarResize"
            />
          </div>
        </Transition>

        <!-- MainArea (flex-1) -->
        <main class="mainarea">
          <!-- 标签栏 36px -->
          <TabBar
            @select="handleTabSelect"
            @close="handleTabClose"
            @close-others="handleTabCloseOthers"
            @close-right="handleTabCloseRight"
            @switch-view="handleTabSwitchView"
          />
          <!-- 内容区 (keep-alive) -->
          <div class="mainarea-content">
            <EditorView v-if="activeView === 'editor'" />
            <GraphView v-else-if="activeView === 'graph'" />
            <TableView v-else-if="activeView === 'table'" />
            <PipelineView v-else-if="activeView === 'pipeline'" :nodes="mockPipelineNodes" :stream-events="mockStreamEvents" />
          </div>
          <!-- 视图切换栏 -->
          <div class="view-switcher">
            <button class="view-switch-btn" :class="{ active: activeView === 'editor' }" @click="switchActiveView('editor')" title="编辑 (Ctrl+1)">📝 编辑</button>
            <button class="view-switch-btn" :class="{ active: activeView === 'graph' }" @click="switchActiveView('graph')" title="关系图 (Ctrl+2)">🔗 关系图</button>
            <button class="view-switch-btn" :class="{ active: activeView === 'table' }" @click="switchActiveView('table')" title="数据表 (Ctrl+3)">📊 数据表</button>
            <button class="view-switch-btn" :class="{ active: activeView === 'pipeline' }" @click="switchActiveView('pipeline')" title="管线 (Ctrl+4)">🔧 管线</button>
          </div>
        </main>

        <!-- 右侧面板分隔条 + RightPanel -->
        <Transition name="panel-slide">
          <div v-if="rightPanelVisible" class="right-panel-group">
            <div
              class="resize-handle resize-handle--right"
              @mousedown="startRightPanelResize"
            />
            <aside class="right-panel" :style="{ width: rightPanelWidth + 'px' }">
              <div class="right-panel-titlebar">
                <div class="right-panel-tabs">
                  <button
                    class="right-panel-tab"
                    :class="{ active: activeRightTab === 'inspector' }"
                    @click="activeRightTab = 'inspector'"
                  >🔍 检查器</button>
                  <button
                    class="right-panel-tab"
                    :class="{ active: activeRightTab === 'picker' }"
                    @click="activeRightTab = 'picker'"
                  >📦 选择器</button>
                </div>
                <button class="right-panel-close" @click="rightPanelVisible = false" title="关闭 (Ctrl+J)">×</button>
              </div>
              <div class="right-panel-content">
                <ContextInspector v-if="activeRightTab === 'inspector'" :novel-id="novelId" />
                <ContextPicker v-if="activeRightTab === 'picker'" />
              </div>
            </aside>
          </div>
        </Transition>
      </div>

      <!-- ═══ TaskPanel (默认 240px, 可折叠, 底部拖拽调整高度) ═══ -->
      <TaskPanel v-if="taskPanelVisible" />

      <!-- ═══ BottomBar 28px ═══ -->
      <BottomBar />

      <!-- 全局搜索模态 -->
      <GlobalSearchModal v-model:show="showSearch" />

      <!-- 命令面板 (Ctrl+K) -->
      <CommandPalette v-model:visible="showCommandPalette" />
    </div>
  </n-config-provider>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { darkTheme } from "naive-ui"
import { useWritingStore } from "../stores/writing"
import { useTabStore, type Tab } from "../stores/tabStore"
import { useLlmStatus } from "../composables/useLlmStatus"
import { useKeyboardShortcuts } from "../composables/useKeyboardShortcuts"
import TopBar from "../components/layout/TopBar.vue"
import GlobalSearchModal from "../components/layout/GlobalSearchModal.vue"
import CommandPalette from "../components/shared/CommandPalette.vue"
import TaskPanel from "../components/workbench/TaskPanel.vue"
import FileTree from "../components/workbench/FileTree.vue"
import TabBar from "../components/workbench/TabBar.vue"
import ContextInspector from "../components/workbench/ContextInspector.vue"
import ContextPicker from "../components/workbench/ContextPicker.vue"
import EditorView from "../components/workbench/views/EditorView.vue"
import GraphView from "../components/workbench/views/GraphView.vue"
import TableView from "../components/workbench/views/TableView.vue"
import PipelineView from "../components/workbench/views/PipelineView.vue"
import BottomBar from "../components/layout/BottomBar.vue"

const route = useRoute()
const router = useRouter()
const novelId = computed(() => route.params.novelId as string)
const writingStore = useWritingStore()
const tabStore = useTabStore()
useLlmStatus()

// ── 从 store 驱动当前视图 ──
const activeView = computed(() => tabStore.activeTab?.type || 'editor')

// ── TabBar 事件处理器 ──
function handleTabSelect(tabId: string) {
  tabStore.setActiveTab(tabId)
}

function handleTabClose(tabId: string) {
  tabStore.closeTab(tabId)
}

function handleTabCloseOthers(tabId: string) {
  tabStore.closeOthers(tabId)
}

function handleTabCloseRight(tabId: string) {
  tabStore.closeRight(tabId)
}

function handleTabSwitchView(payload: { tabId: string; type: string }) {
  const tab = tabStore.tabs.find(t => t.id === payload.tabId)
  if (tab) {
    tab.type = payload.type as Tab['type']
  }
}

function switchActiveView(type: Tab['type']) {
  if (tabStore.activeTab) {
    tabStore.activeTab.type = type
  }
}

// ── ActivityBar 按钮处理器 ──
function openAgentBuilder() {
  rightPanelVisible.value = true
  activeRightTab.value = 'inspector'
}

function openSkillPanel() {
  rightPanelVisible.value = true
  activeRightTab.value = 'picker'
}

function goToSettings() {
  router.push('/settings')
}

function goToAccount() {
  router.push('/settings') // ponytail: 暂时复用设置页 | 触发: 有独立账户页时替换路由
}

const showSearch = ref(false)
const showCommandPalette = ref(false)
const rightPanelVisible = ref(false)
const activeRightTab = ref<'inspector' | 'picker'>('inspector')
const taskPanelVisible = ref(true)
const sidebarVisible = ref(true)

// ── Mock 管线数据（2 done + 1 running + 1 pending） ──
const mockPipelineNodes = ref([
  {
    id: 'ctx_load',
    name: '上下文加载',
    status: 'done' as const,
    durationMs: 1247,
    tokenCost: 4520,
    inputSummary: '章节#42 + 角色状态快照(3角色) + 伏笔列表(7项)',
    outputSummary: '上下文 Token 4,520 / 预算 32,000 — 就绪',
    errorMessage: '',
    input: { chapterId: 42, chapterTitle: '破而后立', characterCount: 3, foreshadowCount: 7 },
    output: { tokenCount: 4520, budgetRemaining: 27480, status: 'ready' },
  },
  {
    id: 'agent_exec',
    name: 'Agent 执行',
    status: 'running' as const,
    durationMs: null,
    tokenCost: null,
    inputSummary: '已加载上下文 + 写作指令: "续写主角突破瓶颈段落, 保持压迫感"',
    outputSummary: '生成中...',
    errorMessage: '',
    input: { instruction: '续写主角突破瓶颈段落, 保持压迫感', maxTokens: 12000, temperature: 0.8 },
    output: null,
    traceback: '',
  },
  {
    id: 'quality_review',
    name: '质量审查',
    status: 'done' as const,
    durationMs: 2150,
    tokenCost: 3200,
    inputSummary: 'Agent 执行输出(847字正文) → 审查规则集 v2.1',
    outputSummary: '评分 87/100 · 3 处建议 · 通过',
    errorMessage: '',
    input: { draftWordCount: 847, reviewRuleVersion: 'v2.1', checkItems: ['节奏', '角色一致性', '伏笔回收'] },
    output: { score: 87, suggestions: 3, passed: true, details: { pacing: 90, character: 85, foreshadow: 86 } },
  },
  {
    id: 'output',
    name: '结果输出',
    status: 'pending' as const,
    durationMs: null,
    tokenCost: null,
    inputSummary: '—',
    outputSummary: '—',
    errorMessage: '',
    input: null,
    output: null,
  },
])

const mockStreamEvents = ref([
  { id: 'evt-1', type: 'info', content: '上下文加载完成 — 4,520 tokens', ts: '2026-06-24T14:10:01Z' },
  { id: 'evt-2', type: 'agent', content: 'Agent 开始执行 — 分析章节节奏...', ts: '2026-06-24T14:10:03Z' },
  { id: 'evt-3', type: 'agent', content: '识别伏笔 #F-12: "剑痕" 需在本章回收', ts: '2026-06-24T14:10:05Z' },
  { id: 'evt-4', type: 'agent', content: '角色状态: 萧炎 (重伤/愤怒), 药老 (沉睡)', ts: '2026-06-24T14:10:08Z' },
  { id: 'evt-5', type: 'review', content: '质量审查 — 评分 87/100 · 3 处建议 · 通过', ts: '2026-06-24T14:10:12Z' },
])

// ── 面板尺寸 ──
const sidebarWidth = ref(220)
const rightPanelWidth = ref(360)
// ── 拖拽调整 Sidebar 宽度 ──
let sidebarResizing = false
function startSidebarResize(e: MouseEvent) {
  sidebarResizing = true
  const startX = e.clientX
  const startW = sidebarWidth.value
  const onMove = (ev: MouseEvent) => {
    if (!sidebarResizing) return
    const w = Math.max(160, Math.min(480, startW + (ev.clientX - startX)))
    sidebarWidth.value = w
  }
  const onUp = () => {
    sidebarResizing = false
    document.removeEventListener("mousemove", onMove)
    document.removeEventListener("mouseup", onUp)
  }
  document.addEventListener("mousemove", onMove)
  document.addEventListener("mouseup", onUp)
}

// ── 拖拽调整 RightPanel 宽度 ──
let rightPanelResizing = false
function startRightPanelResize(e: MouseEvent) {
  rightPanelResizing = true
  const startX = e.clientX
  const startW = rightPanelWidth.value
  const onMove = (ev: MouseEvent) => {
    if (!rightPanelResizing) return
    const w = Math.max(280, Math.min(600, startW - (ev.clientX - startX)))
    rightPanelWidth.value = w
  }
  const onUp = () => {
    rightPanelResizing = false
    document.removeEventListener("mousemove", onMove)
    document.removeEventListener("mouseup", onUp)
  }
  document.addEventListener("mousemove", onMove)
  document.addEventListener("mouseup", onUp)
}

// ── 键盘快捷键 ──
useKeyboardShortcuts({
  commandPalette: () => { showCommandPalette.value = !showCommandPalette.value },
  toggleContextInspector: () => { rightPanelVisible.value = !rightPanelVisible.value },
  toggleTaskPanel: () => { taskPanelVisible.value = !taskPanelVisible.value },
  focusFileTree: () => { sidebarVisible.value = true },
  focusAgentBuilder: () => { rightPanelVisible.value = true; activeRightTab.value = 'inspector' },
  focusSkillPanel: () => { rightPanelVisible.value = true; activeRightTab.value = 'picker' },
  fullSearch: () => { showSearch.value = true },
  switchView: (index: number) => {
    const types: Tab['type'][] = ['editor', 'graph', 'table', 'pipeline']
    if (types[index - 1]) switchActiveView(types[index - 1])
  },
})

// 写作工作台强制深色主题
const prevTheme = ref<string | null>(null)
onMounted(() => {
  prevTheme.value = document.documentElement.getAttribute("data-theme")
  document.documentElement.setAttribute("data-theme", "dark")
})
onUnmounted(() => {
  if (prevTheme.value) {
    document.documentElement.setAttribute("data-theme", prevTheme.value)
  } else {
    document.documentElement.removeAttribute("data-theme")
  }
})
</script>

<style scoped>
/* ═══════════════════════════════════════════════════════════════
   布局引擎
   ═══════════════════════════════════════════════════════════════ */
.workbench-layout {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
  background: var(--shuxia-bg-base);
  color: var(--shuxia-text-primary);
}

/* ── TopBar ── */
.workbench-topbar {
  height: 36px;
  flex-shrink: 0;
  border-bottom: 1px solid var(--shuxia-border);
}

/* ── 中间行 ── */
.workbench-middle {
  flex: 1;
  display: flex;
  min-height: 0;
}

/* ── ActivityBar ── */
.activitybar {
  width: 48px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background: var(--shuxia-bg-code);
  border-right: 1px solid var(--shuxia-border);
  padding: 6px 0;
}
.activitybar-icons,
.activitybar-bottom {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}
.activitybar-btn {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--shuxia-radius-sm);
  color: var(--shuxia-text-muted);
  font-size: 16px;
  cursor: pointer;
  transition: color var(--shuxia-transition-fast),
    background var(--shuxia-transition-fast);
  position: relative;
}
.activitybar-btn:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
}
.activitybar-btn.active {
  color: var(--shuxia-accent);
}
.activitybar-btn.active::before {
  content: "";
  position: absolute;
  left: 0;
  top: 8px;
  bottom: 8px;
  width: 2px;
  background: var(--shuxia-accent);
  border-radius: 0 2px 2px 0;
}

/* ── Sidebar ── */
.sidebar {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  border-right: 1px solid var(--shuxia-border);
}
.sidebar-titlebar {
  height: 36px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 10px;
  border-bottom: 1px solid var(--shuxia-divider);
  user-select: none;
}
.sidebar-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
  letter-spacing: 0.02em;
}
.sidebar-actions {
  display: flex;
  gap: 2px;
}
.sidebar-action-btn {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--shuxia-radius-xs);
  color: var(--shuxia-text-muted);
  font-size: 13px;
  cursor: pointer;
}
.sidebar-action-btn:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
}
.sidebar-content {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

/* ── 拖拽分隔条 ── */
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

/* ── MainArea ── */
.mainarea {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
/* 内容区 */
.mainarea-content {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
}
/* 视图切换栏 */
.view-switcher {
  height: 32px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 0 8px;
  background: var(--shuxia-bg-elevated);
  border-top: 1px solid var(--shuxia-border);
}
.view-switch-btn {
  height: 24px;
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 0 10px;
  font-size: 11px;
  color: var(--shuxia-text-muted);
  background: transparent;
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-xs);
  cursor: pointer;
  transition: color var(--shuxia-transition-fast),
    background var(--shuxia-transition-fast),
    border-color var(--shuxia-transition-fast);
}
.view-switch-btn:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
}
.view-switch-btn.active {
  color: var(--shuxia-accent);
  border-color: var(--shuxia-accent-border);
  background: var(--shuxia-accent-soft);
}

/* ── RightPanel ── */
.right-panel {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  border-left: 1px solid var(--shuxia-border);
}
.right-panel-titlebar {
  height: 36px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 4px 0 10px;
  border-bottom: 1px solid var(--shuxia-divider);
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
  user-select: none;
}
.right-panel-tabs {
  display: flex;
  gap: 2px;
}
.right-panel-tab {
  height: 26px;
  padding: 0 10px;
  font-size: 11px;
  color: var(--shuxia-text-muted);
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  transition: color var(--shuxia-transition-fast), border-color var(--shuxia-transition-fast);
}
.right-panel-tab:hover {
  color: var(--shuxia-text-primary);
}
.right-panel-tab.active {
  color: var(--shuxia-accent);
  border-bottom-color: var(--shuxia-accent);
}
.right-panel-close {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--shuxia-radius-xs);
  color: var(--shuxia-text-muted);
  font-size: 16px;
  cursor: pointer;
}
.right-panel-close:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
}
.right-panel-content {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

/* ── Panel group wrappers (for Transition) ── */
.sidebar-group {
  display: flex;
  flex-direction: row;
}
.right-panel-group {
  display: flex;
  flex-direction: row;
}

/* ── Panel collapse/expand animation ── */
.panel-slide-enter-active,
.panel-slide-leave-active {
  transition: opacity var(--shuxia-transition-fast),
    max-width var(--shuxia-transition-fast);
  overflow: hidden;
}
.panel-slide-enter-from,
.panel-slide-leave-to {
  opacity: 0;
  max-width: 0;
}


</style>
