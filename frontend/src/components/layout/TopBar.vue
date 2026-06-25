<template>
  <div class="topbar">
    <div class="topbar-left">
      <!-- 品牌标识 — 点击返回首页 -->
      <div class="topbar-brand" @click="router.push('/')" title="返回首页">
        <n-icon :size="18" color="var(--shuxia-accent)"><BookOpen /></n-icon>
        <span class="topbar-brand-text">书侠 ShuXia</span>
      </div>
      <span class="topbar-divider" />
      <!-- 项目选择器 -->
      <n-select
        v-model:value="selectedNovel"
        :options="novelOptions"
        placeholder="选择作品..."
        size="small"
        class="topbar-novel-select"
        :consistent-menu-width="false"
        filterable
        @update:value="onNovelChange"
      />
      <!-- 面包屑 -->
      <n-breadcrumb class="topbar-breadcrumb">
        <n-breadcrumb-item v-for="item in breadcrumbs" :key="item.label" @click="item.route && router.push(item.route)">
          {{ item.label }}
        </n-breadcrumb-item>
      </n-breadcrumb>
    </div>

    <div class="topbar-right">
      <n-select
        v-model:value="selectedModel"
        :options="modelOptions"
        size="small"
        class="topbar-model-select"
        :consistent-menu-width="false"
      />
      <n-button quaternary size="small" @click="emit('search')" title="全局搜索 (Ctrl+Shift+F)">
        <template #icon><n-icon :size="16"><Search /></n-icon></template>
        <span class="topbar-kbd">Ctrl+Shift+F</span>
      </n-button>
      <n-button quaternary size="small" @click="openCommandPalette()" title="命令面板 (Ctrl+K)">
        <template #icon><n-icon :size="16"><Zap /></n-icon></template>
        <span class="topbar-kbd">Ctrl+K</span>
      </n-button>
      <n-button quaternary size="small" @click="ui.cycleTheme()" :title="ui.resolvedDark ? '切换浅色' : '切换深色'">
        <template #icon><n-icon :size="16" :component="themeIcon" /></template>
      </n-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, inject, ref, watch } from "vue"
import { useRouter, useRoute } from "vue-router"
import { NIcon } from "naive-ui"
import { Search, Zap, Sun, Moon, BookOpen } from "lucide-vue-next"
import { useUIStore } from "../../stores/ui"
import { useWritingStore } from "../../stores/writing"

const emit = defineEmits<{
  search: []
}>()

const openCommandPalette = inject<() => void>("openCommandPalette", () => {})

const router = useRouter()
const route = useRoute()
const ui = useUIStore()
const writingStore = useWritingStore()

const themeIcon = computed(() => (ui.resolvedDark ? Sun : Moon))

const novelOptions = computed(() =>
  writingStore.novels.map((n: { title: string; id: string }) => ({ label: n.title || "未命名", value: n.id }))
)

const selectedNovel = computed(() => (route.params.novelId as string) || null)

// ── 模型选择器 ──
const LS_KEY = 'shuxia-model-preference'
const modelOptions = [
  { label: 'DeepSeek-V3', value: 'deepseek-v3' },
  { label: 'GPT-4', value: 'gpt-4' },
  { label: 'Claude 3.5 Sonnet', value: 'claude-3.5-sonnet' },
  { label: 'GPT-4o Mini', value: 'gpt-4o-mini' },
  { label: 'DeepSeek Chat', value: 'deepseek-chat' },
]

const selectedModel = ref<string>(localStorage.getItem(LS_KEY) || 'deepseek-v3')

watch(selectedModel, (val) => {
  localStorage.setItem(LS_KEY, val)
})

function onNovelChange(novelId: string) {
  writingStore.setCurrentNovel(novelId)
  router.push(`/writing/${novelId}`)
}

const breadcrumbs = computed(() => {
  const items: { label: string; route?: string }[] = []
  const p = route.path
  const novelId = (route.params.novelId as string) || ""

  if (p.startsWith("/writing")) {
    items.push({ label: "写作", route: "/writing/novels" })
    if (novelId) {
      const novel = writingStore.novels.find((n: { id: string }) => n.id === novelId)
      items.push({ label: novel?.title || novelId, route: `/writing/${novelId}` })
    }
    if (p.includes("/volume/")) {
      const vol = route.params.n as string
      items.push({ label: `卷${vol}`, route: `/writing/${novelId}/volume/${vol}` })
    }
    if (p.includes("/cast")) items.push({ label: "角色分配" })
    else if (p.includes("/trails")) items.push({ label: "角色轨迹" })
    else if (p.includes("/chapter/")) {
      const ch = (route.params.chapterNum || route.params.n || route.query.ch) as string
      if (ch) {
        items.push({ label: `第${ch}章` })
        if (p.endsWith("/plan")) items.push({ label: "章节计划" })
      } else {
        items.push({ label: "章节写作" })
      }
    }
    else if (p.includes("/foreshadows")) items.push({ label: "伏笔" })
    else if (p.includes("/overview")) items.push({ label: "设计总览" })
    else if (p.includes("/audit")) items.push({ label: "审计" })
  }

  return items
})
</script>

<style scoped>
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 36px;
  padding: 0 12px;
  background: var(--shuxia-bg-code);
  color: var(--shuxia-text-primary);
}
.topbar-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.topbar-right {
  display: flex;
  align-items: center;
  gap: 4px;
}
.topbar-brand {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 4px;
  user-select: none;
  cursor: pointer;
  border-radius: var(--shuxia-radius-sm);
  transition: background 120ms;
}
.topbar-brand:hover {
  background: var(--shuxia-bg-surface);
}
.topbar-brand-text {
  font-family: var(--shuxia-font-mono);
  font-size: 13px;
  font-weight: 600;
  color: var(--shuxia-accent);
  letter-spacing: 0.02em;
}
.topbar-divider {
  width: 1px;
  height: 18px;
  background: var(--shuxia-border);
  flex-shrink: 0;
}
.topbar-novel-select {
  width: 180px;
}
.topbar-model-select {
  width: 160px;
}
.topbar-breadcrumb {
  font-size: 12px;
}
.topbar-kbd {
  font-family: var(--shuxia-font-mono);
  font-size: 10px;
  color: var(--shuxia-text-muted);
  margin-left: 4px;
}
</style>
