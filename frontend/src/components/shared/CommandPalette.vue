<template>
  <Teleport to="body">
    <div v-if="visible" class="command-palette-overlay" @click.self="close">
      <div class="command-palette">
        <n-input
          ref="inputRef"
          v-model:value="query"
          size="large"
          placeholder="搜索命令... (跳转 / 搜索 / 操作)"
          clearable
          :autofocus="true"
          @keydown="onInputKeydown"
        >
          <template #prefix>
            <n-icon :size="18" :component="SearchIcon" />
          </template>
        </n-input>
        <div class="command-palette-results" v-if="filtered.length > 0">
          <div
            v-for="group in grouped"
            :key="group.key"
            class="command-palette-group"
          >
            <div class="cpg-header">{{ group.label }}</div>
            <div
              v-for="item in group.items"
              :key="item.id"
              class="command-palette-item"
              :class="{ active: flatIndex(item.id) === activeIndex }"
              :tabindex="flatIndex(item.id) === activeIndex ? 0 : -1"
              @click="execute(item)"
              @mouseenter="activeIndex = flatIndex(item.id)"
              @keydown="onItemKeydown($event, item)"
            >
              <div class="cpi-left">
                <n-icon :size="16" :component="item.icon" />
                <span class="cpi-label">{{ item.label }}</span>
              </div>
              <span class="cpi-kbd" v-if="item.shortcut">{{ item.shortcut }}</span>
            </div>
          </div>
        </div>
        <div class="command-palette-empty" v-else-if="query">
          <span>无匹配命令</span>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
/**
 * CommandPalette — 全局命令面板 (D1, D8)
 *
 * 06-26-subculture-ux-redesign P2.2 改造：
 *  - 命令来源从硬编码改为 commandRegistryStore.commands（D1）
 *  - 三段分组渲染「跳转」「搜索」「操作」（spec L4-210 "初始空查询展示三段"）
 *  - 跨分组上下键导航（filtered 扁平列表，activeIndex 跨组递增）
 *  - Tab 在输入框与列表间切换（spec L4-210 "Tab 在输入框与列表间切换"）
 *
 * 保留（D8 契约）：
 *  - visible 双向绑定
 *  - Esc 关闭 / Enter 执行 / ArrowUp/Down 导航
 *  - Cmd+K 唤起由 App.vue onGlobalKeydown 处理
 */
import { ref, computed, watch, nextTick } from "vue"
import { useRoute } from "vue-router"
import { NIcon } from "naive-ui"
import { Search } from "lucide-vue-next"
import { useCommandRegistryStore } from "../../stores/commandRegistry"
import type { Command } from "../../stores/commandRegistry"

const SearchIcon = Search

// ── props ──
const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{ "update:visible": [v: boolean] }>()

// ── deps ──
const route = useRoute()
const commandRegistryStore = useCommandRegistryStore()

// ── state ──
const query = ref("")
const activeIndex = ref(0)
const inputRef = ref<{ focus: () => void } | null>(null)
/** 焦点模式：true=列表，false=输入框（spec L4-210 "Tab 在输入框与列表间切换"） */
const listFocused = ref(false)

// ── novelId（needNovel 命令可见性） ──
const novelId = computed(() => (route.params.novelId as string) || "")

// ── 命令来源：commandRegistryStore (D1) ──
const allCommands = computed<Command[]>(() => commandRegistryStore.commands)

// ── 三段分组定义（spec L4-210 "初始空查询展示三段"） ──
const GROUPS: Array<{ key: string; label: string }> = [
  { key: "跳转", label: "跳转" },
  { key: "搜索", label: "搜索" },
  { key: "操作", label: "操作" },
]

// ── 过滤（扁平列表，跨组键盘导航的基础） ──
const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  const cmds = allCommands.value.filter((c) => {
    if (c.needNovel && !novelId.value) return false
    return true
  })
  if (!q) return cmds
  return cmds.filter((c) => {
    const haystack = [c.label, c.category, ...(c.keywords || [])].join(" ").toLowerCase()
    return haystack.includes(q)
  })
})

// ── 分组渲染（无匹配项的分组整组隐藏，spec L4-210 "跳转项可被关键词过滤"） ──
const grouped = computed(() =>
  GROUPS.map((g) => ({
    ...g,
    items: filtered.value.filter((c) => c.category === g.key),
  })).filter((g) => g.items.length > 0),
)

/** 根据命令 id 在 filtered 扁平列表中的位置 */
function flatIndex(id: string): number {
  return filtered.value.findIndex((c) => c.id === id)
}

// ── methods ──
function close() {
  emit("update:visible", false)
  query.value = ""
  activeIndex.value = 0
  listFocused.value = false
}

function execute(item: Command) {
  item.action()
  close()
}

function clampActiveIndex() {
  if (filtered.value.length === 0) {
    activeIndex.value = 0
    return
  }
  if (activeIndex.value >= filtered.value.length) {
    activeIndex.value = filtered.value.length - 1
  }
  if (activeIndex.value < 0) activeIndex.value = 0
}

/** 输入框 keydown：Esc/Arrow/Enter/Tab（spec L4-210 键盘导航） */
function onInputKeydown(e: KeyboardEvent) {
  if (e.key === "Escape") { close(); return }
  if (e.key === "ArrowDown") {
    e.preventDefault()
    clampActiveIndex()
    activeIndex.value = Math.min(activeIndex.value + 1, filtered.value.length - 1)
    return
  }
  if (e.key === "ArrowUp") {
    e.preventDefault()
    activeIndex.value = Math.max(activeIndex.value - 1, 0)
    return
  }
  if (e.key === "Enter") {
    e.preventDefault()
    const item = filtered.value[activeIndex.value]
    if (item) execute(item)
    return
  }
  // Tab：从输入框切到列表（spec L4-210 "Tab 在输入框与列表间切换"）
  if (e.key === "Tab") {
    e.preventDefault()
    if (filtered.value.length > 0) {
      listFocused.value = true
      clampActiveIndex()
      // 焦点交由浏览器聚焦 tabindex=0 的 active 项
    }
    return
  }
}

/** 列表项 keydown：Shift+Tab 回输入框，Tab/Arrow 跨组导航 */
function onItemKeydown(e: KeyboardEvent, _item: Command) {
  if (e.key === "Escape") { close(); return }
  if (e.key === "Tab") {
    e.preventDefault()
    if (e.shiftKey) {
      // Shift+Tab：回到输入框（spec L4-210 "再次按 Shift+Tab SHALL 回到输入框"）
      listFocused.value = false
      nextTick(() => inputRef.value?.focus())
    } else {
      // Tab：在列表内向下移动
      activeIndex.value = Math.min(activeIndex.value + 1, filtered.value.length - 1)
    }
    return
  }
  if (e.key === "ArrowDown") {
    e.preventDefault()
    activeIndex.value = Math.min(activeIndex.value + 1, filtered.value.length - 1)
    return
  }
  if (e.key === "ArrowUp") {
    e.preventDefault()
    activeIndex.value = Math.max(activeIndex.value - 1, 0)
    return
  }
  if (e.key === "Enter") {
    e.preventDefault()
    const item = filtered.value[activeIndex.value]
    if (item) execute(item)
    return
  }
}

// ── auto-focus on open ──
watch(() => props.visible, async (v) => {
  if (v) {
    query.value = ""
    activeIndex.value = 0
    listFocused.value = false
    await nextTick()
    inputRef.value?.focus()
  }
})
</script>

<style scoped>
.command-palette-overlay {
  position: fixed;
  inset: 0;
  z-index: 9999;
  display: flex;
  justify-content: center;
  padding-top: 18vh;
  background: rgba(0, 0, 0, 0.45);
  backdrop-filter: blur(4px);
}
.command-palette {
  width: 560px;
  max-height: 60vh;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-elevated);
  border: 1px solid var(--shuxia-border);
  border-radius: 12px;
  box-shadow: 0 16px 48px rgba(0, 0, 0, 0.35);
  overflow: hidden;
}
.command-palette :deep(.n-input) {
  --n-border: none;
  --n-border-hover: none;
  --n-border-focus: none;
  --n-box-shadow-focus: none;
}
.command-palette :deep(.n-input-wrapper) {
  padding: 12px 16px;
  border-bottom: 1px solid var(--shuxia-border);
}
.command-palette-results {
  overflow-y: auto;
  padding: 6px;
}
.command-palette-group {
  margin-bottom: 4px;
}
.cpg-header {
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--shuxia-text-muted);
  padding: 8px 12px 4px;
}
.command-palette-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 120ms ease;
}
.command-palette-item.active {
  background: var(--shuxia-accent-soft);
  outline: 2px solid var(--shuxia-accent);
  outline-offset: -2px;
}
.cpi-left {
  display: flex;
  align-items: center;
  gap: 10px;
}
.cpi-label {
  font-size: 14px;
  font-weight: 500;
  color: var(--shuxia-text-primary);
}
.cpi-kbd {
  font-family: var(--shuxia-font-mono);
  font-size: 11px;
  color: var(--shuxia-text-muted);
}
.command-palette-empty {
  padding: 32px 16px;
  text-align: center;
  color: var(--shuxia-text-muted);
  font-size: 13px;
}
</style>
