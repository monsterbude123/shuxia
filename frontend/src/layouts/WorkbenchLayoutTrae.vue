<template>
  <n-config-provider :theme="darkTheme">
    <div class="trae-layout">
      <!-- ══ TitleBar (36px) ═══ -->
      <header class="trae-titlebar">
        <div class="titlebar-left">
          <span class="titlebar-logo" title="书侠 ShuXia">⊞</span>
          <span class="titlebar-project">{{ projectName }}</span>
        </div>
        <div class="titlebar-center">
          <ModeTabs @mode-change="handleModeChange" />
        </div>
        <div class="titlebar-right">
          <button class="titlebar-ctrl" title="最小化">─</button>
          <button class="titlebar-ctrl" title="最大化">□</button>
          <button class="titlebar-ctrl titlebar-close" title="关闭"></button>
        </div>
      </header>

      <!-- ═══ 主体区域 ═══ -->
      <div class="trae-body">
        <!-- ── 左侧 TaskPanel ── -->
        <WorkbenchTraeLeftPanel
          :visible="taskPanelVisible"
          :panel-width="taskPanelWidth"
          :tasks="mockTasks"
          @resize="(e: MouseEvent) => startTaskPanelResize(e)"
        />

        <!-- ── 中间区域：AgentChat + Editor ── -->
        <main class="trae-center">
          <!-- AgentChat 面板 -->
          <Transition name="panel-slide">
            <div
              v-if="agentChatVisible"
              class="trae-agent-group"
              :class="{ 'agent-fullwidth': activeMode === 'agent' }"
            >
              <aside
                class="trae-agent-chat"
                :style="activeMode === 'agent' ? {} : { width: agentChatWidth + 'px' }"
              >
                <div class="panel-header">
                  <span class="panel-title">
                    <span class="agent-avatar">🤖</span>
                    <span>SOLO Agent</span>
                  </span>
                </div>
                <div class="panel-content agent-messages">
                  <div v-for="msg in mockMessages" :key="msg.id" class="agent-message" :class="msg.role">
                    <div v-if="msg.role === 'agent'" class="msg-header">
                      <span class="msg-agent-name">SOLO Agent</span>
                    </div>
                    <div v-if="msg.thought" class="msg-thought">
                      <span class="thought-label">思考过程</span>
                      <p>{{ msg.thought }}</p>
                    </div>
                    <div v-if="msg.refs?.length" class="msg-refs">
                      <span v-for="ref in msg.refs" :key="ref" class="msg-ref">🔗 {{ ref }}</span>
                    </div>
                    <div class="msg-content">
                      <p>{{ msg.content }}</p>
                    </div>
                  </div>
                </div>
                <div class="agent-input-area">
                  <span class="agent-input-prefix">@SOLO Agent</span>
                  <input
                    class="agent-input"
                    placeholder="输入 '/' 获取更多能力，如 '/plan', '/spec'"
                  />
                </div>
              </aside>
              <div
                v-if="activeMode !== 'agent'"
                class="resize-handle resize-handle--agent"
                @mousedown="startAgentChatResize"
              />
            </div>
          </Transition>

          <!-- Editor 区域 -->
          <WorkbenchTraeEditorArea
            :visible="editorVisible"
            :terminal-full-mode="terminalFullMode"
            :tabs="editorTabs"
            :active-tab="activeEditorTab"
            :breadcrumb="breadcrumb"
            :view="editorView"
            :bottom-panel-collapsed="bottomPanelCollapsed"
            :active-bottom-tab="activeBottomTab"
            :bottom-tabs="bottomPanelTabs"
            :markdown-lines="mockMarkdownLines"
            @update:active-tab="(id: string) => activeEditorTab = id"
            @close-tab="(id: string) => closeEditorTab(id)"
            @update:view="(v: 'preview' | 'markdown') => editorView = v"
            @toggle-bottom="bottomPanelCollapsed = !bottomPanelCollapsed"
            @update:bottom-tab="(t: string) => activeBottomTab = t"
          />
        </main>

        <!-- ── 右侧 FileExplorer ── -->
        <Transition name="panel-slide">
          <div v-if="fileExplorerVisible" class="trae-right-group">
            <div class="resize-handle resize-handle--right" @mousedown="startFileExplorerResize" />
            <aside class="trae-file-explorer" :style="{ width: fileExplorerWidth + 'px' }">
              <div class="panel-header">
                <span class="panel-title">资源管理器</span>
                <div class="panel-actions">
                  <button class="panel-action-btn" title="刷新" @click="refreshExplorer">🔄</button>
                  <button class="panel-action-btn" title="新建文件" @click="createNewFile">📄</button>
                  <button class="panel-action-btn" title="新建文件夹" @click="createNewFolder">📁</button>
                </div>
              </div>
              <div class="panel-content">
                <FileTree ref="fileTreeRef" @open-file="openFileInEditor" />
              </div>
            </aside>
          </div>
        </Transition>
      </div>

      <!-- ═══ StatusBar ═══ -->
      <StatusBar />
    </div>
  </n-config-provider>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { darkTheme } from 'naive-ui'
import ModeTabs from '../components/layout/ModeTabs.vue'
import StatusBar from '../components/layout/StatusBar.vue'
import FileTree from '../components/workbench/FileTree.vue'
import WorkbenchTraeLeftPanel from '../components/workbench/WorkbenchTraeLeftPanel.vue'
import WorkbenchTraeEditorArea from '../components/workbench/WorkbenchTraeEditorArea.vue'

// ── 项目名称 ──
const projectName = 'ShuXia_EditProject'

// ── 当前模式 ──
type WorkbenchMode = 'editor' | 'agent' | 'terminal' | 'other'
const activeMode = ref<WorkbenchMode>('editor')

// ── 面板可见性 ──
const taskPanelVisible = ref(true)
const agentChatVisible = ref(true)
const fileExplorerVisible = ref(true)
const editorVisible = ref(true)
const bottomPanelCollapsed = ref(false)
const terminalFullMode = ref(false)

// ── 模式切换 ──
function handleModeChange(mode: string) {
  activeMode.value = (['editor', 'agent', 'terminal'].includes(mode) ? mode : 'other') as WorkbenchMode
  switch (activeMode.value) {
    case 'agent':
      taskPanelVisible.value = true
      agentChatVisible.value = true
      fileExplorerVisible.value = false
      editorVisible.value = false
      terminalFullMode.value = false
      break
    case 'terminal':
      taskPanelVisible.value = false
      agentChatVisible.value = false
      fileExplorerVisible.value = false
      editorVisible.value = true
      terminalFullMode.value = true
      bottomPanelCollapsed.value = false
      break
    default:
      taskPanelVisible.value = true
      agentChatVisible.value = true
      fileExplorerVisible.value = true
      editorVisible.value = true
      terminalFullMode.value = false
  }
}

// ── 面板宽度 ──
const taskPanelWidth = ref(260)
const agentChatWidth = ref(320)
const fileExplorerWidth = ref(260)

// ── 编辑器状态 ──
const activeEditorTab = ref('tab-1')
const editorView = ref<'preview' | 'markdown'>('markdown')
const activeBottomTab = ref('终端')

const editorTabs = ref([
  { id: 'tab-1', name: 'README.md', icon: '📄' },
  { id: 'tab-2', name: 'project_rules.md', icon: '📄' },
  { id: 'tab-3', name: '灵感思路1.md', icon: '📄' },
  { id: 'tab-4', name: 'spec.md', icon: '📄' },
])

const breadcrumb = ['.trae', 'rules', 'project_rules.md', '# 压缩锚点 — 永不丢失的硬核约束']
const bottomPanelTabs = ['问题', '输出', '调试控制台', '终端', 'Claude Code', '书签']

// ── Mock 任务数据 ──
interface MockTask {
  id: string
  title: string
  time: string
  status: 'done' | 'running' | 'pending' | 'failed'
}

const mockTasks: MockTask[] = [
  { id: 't1', title: '任务中断', time: '6月19日 04:52', status: 'failed' },
  { id: 't2', title: '优化AI创作材料', time: '6月19日 04:49', status: 'running' },
  { id: 't3', title: 'Analyze Log File', time: '6月18日 22:12', status: 'done' },
  { id: 't4', title: '(2) 分析旧项目创意', time: '6月18日 17:31', status: 'done' },
  { id: 't5', title: 'Review Trae Wor...', time: '6月18日 16:52', status: 'done' },
  { id: 't6', title: '整合并管理项目', time: '6月18日 16:14', status: 'done' },
  { id: 't7', title: '合并小真剧情与', time: '6月18日 16:04', status: 'done' },
  { id: 't8', title: '(1) 分析旧项目创意', time: '6月18日 15:57', status: 'done' },
  { id: 't9', title: '分析旧项目创意', time: '6月18日 15:27', status: 'done' },
  { id: 't10', title: '分析旧项目创意', time: '6月18日 14:31', status: 'done' },
]

// ── Mock Agent 消息 ──
interface MockMessage {
  id: string
  role: 'agent' | 'user'
  thought?: string
  refs?: string[]
  content: string
}

const mockMessages: MockMessage[] = [
  {
    id: 'm1', role: 'agent',
    thought: '这两个问题切中了引擎设计的核心。让我从质量防线和多章续写两个维度来回答。',
    refs: ['skill-novel-engine/references/gate_protocol.md', 'skill-novel-engine/workflows/P3_细节障碍.md'],
    content: '先看一下门禁协议和多章工作流的设计。',
  },
  {
    id: 'm2', role: 'agent',
    content: '好问题。这两个问题直击引擎的薄弱环节。让我诚实作答。\n\n一、当前的质量防线：四层，每层都有漏斗',
  },
]

// ── Mock Markdown 内容 ──
const mockMarkdownLines = ref([
  '# 书侠世界生成准则', '',
  '**逻辑基准**：',
  '- 灵气不可再生，越用越少，禁止出现无限能量。',
  '- 战斗必须考虑"负荷"与"代偿"，禁止主角无代价越级强杀。',
  '- 空间尺度巨大，跨洲必须有合理的交通/时间逻辑。',
  '- **参考风格**：融合《凡人修仙传》的写实逻辑与《遮天》的宏大意境。',
  '', '# Trae 创作约束协议', '',
  '**目标读者**',
  'Z世代、资深网文读者、对硬核科幻与硬核修真有审美要求的年轻人。',
  '', '**核心风格约束（Style Constants）**', '',
  '1. **叙事视域**：采用"工程师观测视角"。拒绝宏大的玄学形容词，将修真现象拆解为：**能量、波频、协议、硬件、算力**。',
])

// ── 面板拖拽 ──
const isResizing = ref(false)

function createResizeHandler(
  widthRef: { value: number },
  min: number,
  max: number,
  direction: 1 | -1,
) {
  return function startResize(e: MouseEvent) {
    e.preventDefault()
    isResizing.value = true
    const startX = e.clientX
    const startW = widthRef.value
    let rafId = 0
    let pendingW = startW

    const onMove = (ev: MouseEvent) => {
      if (!isResizing.value) return
      const delta = (ev.clientX - startX) * direction
      pendingW = Math.max(min, Math.min(max, startW + delta))
      if (!rafId) {
        rafId = requestAnimationFrame(() => {
          widthRef.value = pendingW
          rafId = 0
        })
      }
    }
    const onUp = () => {
      isResizing.value = false
      if (rafId) cancelAnimationFrame(rafId)
      widthRef.value = pendingW
      document.removeEventListener('mousemove', onMove)
      document.removeEventListener('mouseup', onUp)
      document.body.classList.remove('trae-resizing')
    }
    document.body.classList.add('trae-resizing')
    document.addEventListener('mousemove', onMove)
    document.addEventListener('mouseup', onUp)
  }
}

const startTaskPanelResize = createResizeHandler(taskPanelWidth, 200, 400, 1)
const startAgentChatResize = createResizeHandler(agentChatWidth, 240, 480, 1)
const startFileExplorerResize = createResizeHandler(fileExplorerWidth, 200, 400, -1)

// ── 资源管理器操作 ──
const fileTreeRef = ref<InstanceType<typeof FileTree> | null>(null)
function createNewFile() { fileTreeRef.value?.createRootItem('file') }
function createNewFolder() { fileTreeRef.value?.createRootItem('folder') }
function refreshExplorer() { fileTreeRef.value?.$forceUpdate() }

// ── 编辑器标签操作 ──
function openFileInEditor(payload: { id: string; name: string }) {
  if (activeMode.value !== 'editor' && activeMode.value !== 'other') {
    handleModeChange('editor')
  }
  const existing = editorTabs.value.find(t => t.id === payload.id)
  if (existing) { activeEditorTab.value = existing.id; return }
  const newTab = { id: payload.id, name: payload.name, icon: '📄' }
  editorTabs.value.push(newTab)
  activeEditorTab.value = newTab.id
}

function closeEditorTab(tabId: string) {
  const idx = editorTabs.value.findIndex(t => t.id === tabId)
  editorTabs.value = editorTabs.value.filter(t => t.id !== tabId)
  if (activeEditorTab.value === tabId && editorTabs.value.length > 0) {
    activeEditorTab.value = editorTabs.value[Math.min(idx, editorTabs.value.length - 1)].id
  }
}

// ── 深色主题 ──
const prevTheme = ref<string | null>(null)
onMounted(() => {
  prevTheme.value = document.documentElement.getAttribute('data-theme')
  document.documentElement.setAttribute('data-theme', 'dark')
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
   Trae IDE 布局引擎
   ══════════════════════════════════════════════════════════════ */
.trae-layout {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
  background: var(--shuxia-bg-base);
  color: var(--shuxia-text-primary);
}

/* ── TitleBar ── */
.trae-titlebar {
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

.titlebar-center { flex: 1; display: flex; justify-content: center; -webkit-app-region: no-drag; }

.titlebar-right { display: flex; align-items: center; -webkit-app-region: no-drag; }

.titlebar-ctrl {
  width: 36px; height: 36px;
  display: flex; align-items: center; justify-content: center;
  background: transparent; border: none;
  color: var(--shuxia-text-muted); font-size: 14px; cursor: pointer;
}

.titlebar-ctrl:hover { background: var(--shuxia-bg-hover); color: var(--shuxia-text-primary); }
.titlebar-close:hover { background: var(--shuxia-error); color: #fff; }

/* ── 主体区域 ── */
.trae-body { flex: 1; display: flex; min-height: 0; }

/* ── 面板通用 ── */
.trae-agent-chat,
.trae-file-explorer {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  border-right: 1px solid var(--shuxia-border);
  transition: width var(--shuxia-transition-base), flex var(--shuxia-transition-base);
}

.trae-file-explorer { border-right: none; border-left: 1px solid var(--shuxia-border); }

.panel-header {
  height: 36px; flex-shrink: 0;
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 10px;
  border-bottom: 1px solid var(--shuxia-divider);
  user-select: none;
}

.panel-title {
  font-size: 12px; font-weight: 600; color: var(--shuxia-text-secondary);
  display: flex; align-items: center; gap: 6px;
}

.panel-actions { display: flex; gap: 2px; }

.panel-action-btn {
  width: 24px; height: 24px;
  display: flex; align-items: center; justify-content: center;
  background: transparent; border: none; border-radius: var(--shuxia-radius-xs);
  color: var(--shuxia-text-muted); font-size: 12px; cursor: pointer;
}

.panel-action-btn:hover { color: var(--shuxia-text-primary); background: var(--shuxia-bg-hover); }
.panel-content { flex: 1; overflow-y: auto; }

/* ── 拖拽分隔条 ── */
.resize-handle {
  width: 4px; flex-shrink: 0;
  background: transparent; cursor: col-resize;
  transition: background var(--shuxia-transition-fast); z-index: 10;
}
.resize-handle:hover,
.resize-handle:active { background: var(--shuxia-accent); }

/* ── Agent Chat ── */
.agent-avatar { font-size: 14px; }

.agent-messages { padding: 8px; display: flex; flex-direction: column; gap: 12px; }

.agent-message { display: flex; flex-direction: column; gap: 4px; }
.msg-header { display: flex; align-items: center; }
.msg-agent-name { font-size: 11px; font-weight: 600; color: var(--shuxia-accent); }

.msg-thought {
  background: var(--shuxia-bg-code); border-radius: var(--shuxia-radius-sm);
  padding: 8px 10px; font-size: 12px; color: var(--shuxia-text-secondary);
  border-left: 2px solid var(--shuxia-accent);
}

.thought-label { font-size: 10px; color: var(--shuxia-text-muted); display: block; margin-bottom: 4px; }
.msg-thought p { margin: 0; line-height: 1.5; }
.msg-refs { display: flex; flex-wrap: wrap; gap: 4px; }

.msg-ref {
  font-size: 10px; color: var(--shuxia-info); background: var(--shuxia-bg-code);
  padding: 2px 6px; border-radius: var(--shuxia-radius-xs); cursor: pointer;
}
.msg-ref:hover { background: var(--shuxia-bg-hover); }

.msg-content { font-size: 13px; line-height: 1.6; color: var(--shuxia-text-primary); }
.msg-content p { margin: 0; }

.agent-input-area {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 10px; border-top: 1px solid var(--shuxia-divider);
  background: var(--shuxia-bg-elevated);
}

.agent-input-prefix { font-size: 11px; color: var(--shuxia-accent); font-weight: 600; flex-shrink: 0; }

.agent-input {
  flex: 1; background: transparent; border: none;
  color: var(--shuxia-text-primary); font-size: 12px; outline: none;
}
.agent-input::placeholder { color: var(--shuxia-text-muted); }

/* ── Panel group wrappers ── */
.trae-agent-group,
.trae-right-group { display: flex; flex-direction: row; }

.trae-center { flex: 1; display: flex; min-width: 0; }

.trae-agent-group.agent-fullwidth { flex: 1; }
.trae-agent-group.agent-fullwidth .trae-agent-chat { flex: 1; width: auto !important; border-right: none; }

/* ── Panel collapse animation ── */
.panel-slide-enter-active,
.panel-slide-leave-active {
  transition: opacity var(--shuxia-transition-fast), max-width var(--shuxia-transition-fast);
  overflow: hidden;
}
.panel-slide-enter-from,
.panel-slide-leave-to { opacity: 0; max-width: 0; }

/* ── 模式切换动画 ── */
.trae-center > * {
  transition: flex var(--shuxia-transition-base), width var(--shuxia-transition-base), opacity var(--shuxia-transition-fast);
}
</style>

<!-- 全局样式 -->
<style>
body.trae-resizing {
  cursor: col-resize !important;
  user-select: none !important;
}
body.trae-resizing .resize-handle { background: var(--shuxia-accent) !important; }
body.trae-resizing .trae-agent-chat,
body.trae-resizing .trae-task-panel,
body.trae-resizing .trae-file-explorer,
body.trae-resizing .trae-center > * { transition: none !important; }
</style>
