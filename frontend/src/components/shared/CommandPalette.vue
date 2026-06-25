<template>
  <Teleport to="body">
    <div v-if="visible" class="command-palette-overlay" @click.self="close">
      <div class="command-palette">
        <n-input
          ref="inputRef"
          v-model:value="query"
          size="large"
          placeholder="搜索命令... (视图跳转 / 快捷操作)"
          clearable
          :autofocus="true"
          @keydown="onKeydown"
        >
          <template #prefix>
            <n-icon :size="18" :component="SearchIcon" />
          </template>
        </n-input>
        <div class="command-palette-results" v-if="filtered.length > 0">
          <div
            v-for="(item, idx) in filtered"
            :key="item.id"
            class="command-palette-item"
            :class="{ active: idx === activeIndex }"
            @click="execute(item)"
            @mouseenter="activeIndex = idx"
          >
            <div class="cpi-left">
              <n-icon :size="16" :component="item.icon" />
              <span class="cpi-label">{{ item.label }}</span>
              <span class="cpi-category">{{ item.category }}</span>
            </div>
            <span class="cpi-kbd" v-if="item.shortcut">{{ item.shortcut }}</span>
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
import { ref, computed, watch, nextTick } from "vue"
import { useRouter, useRoute } from "vue-router"
import { NIcon } from "naive-ui"
import {
  Search, BookOpen, Layers, FileText, Users, GitBranch,
  Eye, ShieldAlert, Home, Settings, Upload, Globe,
  Sun, Moon, Package, Play,
} from "lucide-vue-next"
import { useUIStore } from "../../stores/ui"
import type { Component } from "vue"

const SearchIcon = Search

// ── props ──
const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{ "update:visible": [v: boolean] }>()

// ── deps ──
const router = useRouter()
const route = useRoute()
const ui = useUIStore()

// ── state ──
const query = ref("")
const activeIndex = ref(0)
const inputRef = ref<{ focus: () => void } | null>(null)

// ── novelId ──
const novelId = computed(() => (route.params.novelId as string) || "")

// ── commands ──
interface Command {
  id: string
  label: string
  category: string
  keywords: string[]
  icon: Component
  shortcut?: string
  action: () => void
  /** 需要 novelId 才显示 */
  needNovel?: boolean
}

const allCommands = computed<Command[]>(() => {
  const nid = novelId.value
  return [
    // ── 视图跳转 ──
    { id: "home", label: "首页", category: "视图跳转", keywords: ["home", "首页"], icon: Home, shortcut: "Ctrl+H", action: () => router.push("/") },
    { id: "novels", label: "作品管理", category: "视图跳转", keywords: ["作品", "novels", "管理"], icon: BookOpen, action: () => router.push("/writing/novels") },
    { id: "settings", label: "设置", category: "视图跳转", keywords: ["设置", "settings"], icon: Settings, action: () => router.push("/settings") },
    { id: "import", label: "导入", category: "视图跳转", keywords: ["导入", "import", "上传"], icon: Upload, action: () => router.push("/import") },
    { id: "world-builder", label: "世界构建器", category: "视图跳转", keywords: ["世界", "构建", "world"], icon: Globe, action: () => router.push("/world-builder") },
    { id: "packages", label: "包结构", category: "视图跳转", keywords: ["包", "结构", "package"], icon: Package, action: () => router.push("/writing/packages") },
    { id: "pipeline", label: "流水线", category: "视图跳转", keywords: ["流水线", "pipeline", "任务"], icon: Play, action: () => router.push("/writing/pipeline") },
    // ── 写作视图（需要 novelId） ──
    { id: "overview", label: "设计总纲", category: "写作视图", keywords: ["总纲", "overview", "设计"], icon: BookOpen, needNovel: true, action: () => router.push(`/writing/${nid}/overview`) },
    { id: "volume", label: "分卷设计", category: "写作视图", keywords: ["分卷", "volume", "卷"], icon: Layers, needNovel: true, action: () => router.push(`/writing/${nid}/volume/1`) },
    { id: "chapter-plan", label: "章节计划", category: "写作视图", keywords: ["章节", "chapter", "计划"], icon: FileText, needNovel: true, action: () => router.push(`/writing/${nid}/chapter/1/plan`) },
    { id: "chapter-write", label: "章节写作", category: "写作视图", keywords: ["写作", "编写", "write"], icon: FileText, needNovel: true, action: () => router.push(`/writing/chapter/${nid}`) },
    { id: "cast", label: "角色分配", category: "写作视图", keywords: ["角色", "cast", "分配"], icon: Users, needNovel: true, action: () => router.push(`/writing/${nid}/cast`) },
    { id: "trails", label: "角色轨迹", category: "写作视图", keywords: ["轨迹", "trails", "角色"], icon: GitBranch, needNovel: true, action: () => router.push(`/writing/${nid}/trails`) },
    { id: "foreshadows", label: "伏笔管理", category: "写作视图", keywords: ["伏笔", "foreshadows", "埋"], icon: Eye, needNovel: true, action: () => router.push(`/writing/${nid}/foreshadows`) },
    { id: "audit", label: "审���", category: "写作视图", keywords: ["审计", "audit", "检查"], icon: ShieldAlert, needNovel: true, action: () => router.push(`/writing/${nid}/audit`) },
    // ── 快捷操作 ──
    { id: "toggle-theme", label: "切换主题", category: "快捷操作", keywords: ["主题", "theme", "深色", "浅色"], icon: ui.resolvedDark ? Sun : Moon, shortcut: "Ctrl+T", action: () => ui.cycleTheme() },
    // 全局搜索由外部 emit 处理
  ]
})

// ── 过滤 ──
const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  const cmds = allCommands.value.filter((c) => {
    if (c.needNovel && !novelId.value) return false
    return true
  })
  if (!q) return cmds
  return cmds.filter((c) => {
    const haystack = [c.label, c.category, ...c.keywords].join(" ").toLowerCase()
    return haystack.includes(q)
  })
})

// ── methods ──
function close() {
  emit("update:visible", false)
  query.value = ""
  activeIndex.value = 0
}

function execute(item: Command) {
  item.action()
  close()
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === "Escape") { close(); return }
  if (e.key === "ArrowDown") { e.preventDefault(); activeIndex.value = Math.min(activeIndex.value + 1, filtered.value.length - 1); return }
  if (e.key === "ArrowUp") { e.preventDefault(); activeIndex.value = Math.max(activeIndex.value - 1, 0); return }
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
.cpi-category {
  font-size: 11px;
  color: var(--shuxia-text-muted);
  background: var(--shuxia-bg-code);
  padding: 2px 6px;
  border-radius: 4px;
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
