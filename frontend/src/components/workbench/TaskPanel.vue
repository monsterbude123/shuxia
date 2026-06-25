<template>
  <div class="tp-root" :style="{ height: collapsed ? '36px' : panelHeight + 'px' }">
    <!-- 拖拽手柄（不可折叠时显示） -->
    <div
      v-if="!collapsed"
      class="tp-resize-handle"
      @mousedown="startResize"
    />

    <!-- 标题栏 -->
    <div class="tp-head">
      <div class="tp-head-left">
        <!-- 模式切换 Tab -->
        <div class="tp-tabs">
          <button
            class="tp-tab"
            :class="{ 'tp-tab--active': activeTab === 'chat' }"
            @click="activeTab = 'chat'"
          >💬 Chat</button>
          <button
            class="tp-tab"
            :class="{ 'tp-tab--active': activeTab === 'builder' }"
            @click="activeTab = 'builder'"
          >📋 Builder</button>
        </div>
      </div>
      <div class="tp-head-right">
        <button
          class="tp-collapse-btn"
          @click="collapsed = !collapsed"
          :title="collapsed ? '展开' : '折叠'"
        >
          {{ collapsed ? '▴' : '▾' }}
        </button>
      </div>
    </div>

    <!-- 面板内容 -->
    <div v-show="!collapsed" class="tp-body">
      <TaskPanelChat
        v-if="activeTab === 'chat'"
        @diff-accept="onDiffAccept"
        @diff-reject="onDiffReject"
        @diff-ask="onDiffAsk"
      />
      <TaskPanelBuilder v-else />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onUnmounted } from "vue"
import TaskPanelChat from "./TaskPanelChat.vue"
import TaskPanelBuilder from "./TaskPanelBuilder.vue"
import { useTaskPanelStore } from "@/stores/taskPanel"

const activeTab = ref<"chat" | "builder">("chat")
const collapsed = ref(false)

// --- 高度拖拽 ---
const panelHeight = ref(240)
const MIN_HEIGHT = 150
const MAX_HEIGHT = 600

let resizing = false

function startResize(e: MouseEvent) {
  resizing = true
  const startY = e.clientY
  const startH = panelHeight.value

  const onMove = (ev: MouseEvent) => {
    if (!resizing) return
    const h = Math.max(MIN_HEIGHT, Math.min(MAX_HEIGHT, startH - (ev.clientY - startY)))
    panelHeight.value = h
  }
  const onUp = () => {
    resizing = false
    document.removeEventListener("mousemove", onMove)
    document.removeEventListener("mouseup", onUp)
  }
  document.addEventListener("mousemove", onMove)
  document.addEventListener("mouseup", onUp)
}

onUnmounted(() => {
  // cleanup in case component unmounts during drag
  resizing = false
})

// --- Diff actions ---
const taskPanelStore = useTaskPanelStore()

function onDiffAccept(id: string) {
  taskPanelStore.acceptDiff(id)
}

function onDiffReject(id: string) {
  taskPanelStore.rejectDiff(id)
}

// ponytail: diff ask 需要接入追问对话流 | 触发条件: 实现追问消息链后接入
function onDiffAsk(_id: string) {
  // Ask follow-up: switch to chat input with context
}
</script>

<style scoped>
.tp-root {
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  border-top: 1px solid var(--shuxia-border);
  transition: height var(--shuxia-transition-fast);
  position: relative;
  flex-shrink: 0;
}

/* ── 拖拽手柄 ── */
.tp-resize-handle {
  position: absolute;
  top: -2px;
  left: 0;
  right: 0;
  height: 4px;
  cursor: row-resize;
  z-index: 10;
  transition: background var(--shuxia-transition-fast);
}
.tp-resize-handle:hover {
  background: var(--shuxia-accent);
}

/* ── 标题栏 ── */
.tp-head {
  height: 36px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 8px;
  border-bottom: 1px solid var(--shuxia-divider);
  user-select: none;
}
.tp-head-left {
  display: flex;
  align-items: center;
  gap: 6px;
}
.tp-head-right {
  display: flex;
  gap: 2px;
}

/* ── Tab 按钮 ── */
.tp-tabs {
  display: flex;
  gap: 2px;
}
.tp-tab {
  height: 28px;
  padding: 0 12px;
  font-size: 12px;
  color: var(--shuxia-text-muted);
  background: transparent;
  border: none;
  border-radius: var(--shuxia-radius-sm);
  cursor: pointer;
  transition: color var(--shuxia-transition-fast),
    background var(--shuxia-transition-fast);
}
.tp-tab:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
}
.tp-tab--active {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-elevated);
}

/* ── 折叠按钮 ── */
.tp-collapse-btn {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--shuxia-radius-xs);
  color: var(--shuxia-text-muted);
  font-size: 12px;
  cursor: pointer;
}
.tp-collapse-btn:hover {
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-hover);
}

/* ── 内容区 ── */
.tp-body {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}
</style>
