<template>
  <n-config-provider :theme="naiveTheme" :theme-overrides="themeOverrides">

    <!-- 冷启动加载屏 -->
    <div v-if="showLoading" class="loading-overlay">
      <div class="loading-card">
        <n-spin :size="40" />
        <div class="loading-text">
          <span class="loading-title">书侠启动中</span>
          <span class="loading-step">{{ loadingStep }}</span>
        </div>
        <n-progress
          type="line"
          :percentage="loadingProgress"
          :indicator-placement="'inside'"
          :height="22"
          :border-radius="4"
          processing
        />
        <span v-if="loadingSlow" class="loading-slow">启动较慢，请稍候…</span>
      </div>
    </div>

    <!-- 主内容 (加载完成后显示) -->
    <template v-if="!showLoading">
    <n-dialog-provider>
      <n-message-provider>
      <n-notification-provider>
        <!-- 写作路由 → 独立布局（视图自行管理 TopBar/StatusBar） -->
        <router-view v-if="isWritingRoute" v-slot="{ Component }">
          <transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>

        <!-- 其他路由 → 原有简单布局 -->
        <n-layout v-else has-sider class="app-layout">
          <!-- ── 侧边栏 ── -->
          <n-layout-sider bordered collapse-mode="width" :width="220" class="app-sider">
            <!-- 品牌区 -->
            <div class="app-logo">
              <div class="logo-icon-wrap">
                <n-icon :size="22" color="var(--shuxia-accent)"><BookOpen /></n-icon>
              </div>
              <span class="logo-text">书侠 ShuXia</span>
              <span class="logo-version">{{ appStore.versionLabel }}</span>
            </div>

            <!-- 统计区 -->
            <div class="sidebar-stats" v-if="!statsLoading">
              <div class="sidebar-stats-grid">
                <div class="ss-item" title="作品数">
                  <span class="ss-val">{{ fmtNum(stats.totalNovels) }}</span>
                  <span class="ss-label">作品</span>
                </div>
                <div class="ss-item" title="章节数">
                  <span class="ss-val">{{ fmtNum(stats.totalChapters) }}</span>
                  <span class="ss-label">章节</span>
                </div>
                <div class="ss-item" title="总字数">
                  <span class="ss-val">{{ fmtWords(stats.totalWords) }}</span>
                  <span class="ss-label">字数</span>
                </div>
              </div>
            </div>

            <!-- 快捷书籍切换 -->
            <div class="sidebar-book-switch" v-if="bookOptions.length > 0">
              <n-select
                v-model:value="activeBookId"
                :options="bookOptions"
                placeholder="切换书籍..."
                size="small"
                :consistent-menu-width="false"
                filterable
                @update:value="goToBook"
              />
            </div>

            <!-- 导航菜单 -->
            <n-menu :value="currentRoute" :options="menuOptions" class="app-menu" @update:value="navigate" />

            <!-- 底部 -->
            <div class="app-sidebar-footer">
              <div class="sidebar-footer-row">
                <div class="health-dot" :style="{ background: backendOnline ? '#10B981' : '#EF4444' }" :title="backendOnline ? '后端在线' : '后端离线'" />
                <span class="health-text">{{ backendOnline ? "后端在线" : "后端离线" }}</span>
                <n-button quaternary size="tiny" @click="refreshAll" style="margin-left:auto" title="刷新数据">
                  <template #icon><n-icon :size="14"><RefreshCw /></n-icon></template>
                </n-button>
                <n-button quaternary size="tiny" @click="ui.cycleTheme()" :title="ui.resolvedDark ? '切换浅色' : '切换深色'">
                  <template #icon><n-icon :size="16" :component="themeIcon" /></template>
                </n-button>
              </div>
            </div>
          </n-layout-sider>

          <!-- ── 主内容区 ── -->
          <n-layout-content class="app-content">
            <router-view v-slot="{ Component }">
              <transition name="page-fade" mode="out-in">
                <component :is="Component" />
              </transition>
            </router-view>
          </n-layout-content>
        </n-layout>
      </n-notification-provider>
      </n-message-provider>
    </n-dialog-provider>
    </template>

    <!-- 选书对话框 -->
    <n-modal v-model:show="showBookPicker" title="选择作品" preset="card" style="max-width:420px">
      <template #header>
        <span style="font-weight:600">选择要进入的作品</span>
      </template>
      <div v-if="bookOptions.length === 0" style="padding:16px 0; text-align:center">
        <p style="color:var(--shuxia-text-muted); margin-bottom:12px">还没有作品</p>
        <n-button type="primary" @click="router.push('/'); showBookPicker = false">去创建</n-button>
      </div>
      <n-data-table
        v-else
        :columns="bookTableCols"
        :data="bookOptions"
        :row-key="(row: any) => row.value"
        :bordered="false"
        size="small"
        max-height="300"
        :row-props="(row: any) => ({ style: 'cursor:pointer', onClick: () => onBookPicked(row.value) })"
      />
    </n-modal>


    <!-- 命令面板 (Ctrl+K) -->
    <CommandPalette v-model:visible="showCommandPalette" />
  </n-config-provider>
</template>

<script setup lang="ts">
import api from "./api/client"
import { computed, h, onMounted, onUnmounted, ref, provide } from "vue"
import { useRouter, useRoute } from "vue-router"
import { NIcon, NModal, NButton, NDataTable, darkTheme, type GlobalThemeOverrides, type MenuOption } from "naive-ui"
import { Package, Settings, Edit, BookOpen, GitBranch, FileText, Columns3, Sun, Moon, RefreshCw, Globe, CheckCircle, Activity, BarChart3, Lock, Monitor } from "lucide-vue-next"
import { useUIStore } from "./stores/ui"
import { useAppStore } from "./stores/app"
import { NAIVE_DENSITY_BASE } from "./design/layoutDensity"
import CommandPalette from "./components/shared/CommandPalette.vue"

const router = useRouter()
const route = useRoute()
const ui = useUIStore()
const appStore = useAppStore()

const currentRoute = computed(() => route.path)
const isWritingRoute = computed(() => route.path.startsWith("/writing"))

const backendOnline = ref(false)
const showCommandPalette = ref(false)

// T4.6 Cold start loading
const showLoading = ref(true)
const loadingProgress = ref(0)
const loadingSlow = ref(false)
const loadingStep = ref("初始化服务…")
let slowTimer: ReturnType<typeof setTimeout> | null = null

async function runColdStart() {
  // Step 1: init service (0 -> 33)
  loadingStep.value = "初始化服务…"
  await animateProgress(0, 33, 400)
  // Step 2: connect backend (33 -> 66)
  loadingStep.value = "连接后端…"
  await animateProgress(33, 66, 500)
  // Step 3: ready (66 -> 100)
  loadingStep.value = "就绪"
  await animateProgress(66, 100, 300)

  showLoading.value = false
}

async function animateProgress(from: number, to: number, duration: number) {
  const steps = 10
  const stepMs = duration / steps
  const delta = (to - from) / steps
  for (let i = 1; i <= steps; i++) {
    await new Promise(r => setTimeout(r, stepMs))
    loadingProgress.value = Math.round(from + delta * i)
  }
}

// Timeout: 2s without completing -> show slow hint
slowTimer = setTimeout(() => {
  if (showLoading.value) loadingSlow.value = true
}, 2000)
provide("openCommandPalette", () => { showCommandPalette.value = true })
const stats = ref({ totalNovels: 0, totalChapters: 0, totalWords: 0 })
const statsLoading = ref(true)
const bookOptions = ref<{ label: string; value: string }[]>([])
const activeBookId = ref<string | null>(null)
let healthTimer: ReturnType<typeof setInterval> | null = null

function renderIcon(icon: any) { return () => h(NIcon, null, { default: () => h(icon) }) }

const themeIcon = computed(() => ui.resolvedDark ? Sun : Moon)

const isDark = computed(() => ui.resolvedDark)
const naiveTheme = computed(() => isDark.value ? darkTheme : undefined)

// ponytail: 保留用于 v0.7+ 可选浅色主题 | 触发条件: 产品决定支持主题切换时启用 | 添加日期: 2026-06-23
const LIGHT = {
  primary: "#4F46E5", primaryHover: "#6366F1", primaryPressed: "#4338CA", primarySuppl: "#818CF8",
  text1: "#0F172A", text2: "#475569", text3: "#64748B",
  border: "rgba(15,23,42,0.09)", divider: "rgba(15,23,42,0.06)",
  surface: "#FFFFFF", tableStriped: "#F8FAFC", tableHover: "#F8FAFC",
  inputBg: "#FFFFFF", drawerBg: "#EEF1F6", selectBorder: "#4F46E5",
} as const

const DARK = {
  primary: "#007acc", primaryHover: "#1a8ad4", primaryPressed: "#094771", primarySuppl: "#1a8ad4",
  text1: "#cccccc", text2: "#969696", text3: "#6a6a6a",
  border: "rgba(148,163,184,0.12)", divider: "rgba(148,163,184,0.08)",
  surface: "#252526", tableStriped: "#252526", tableHover: "#2d2d30",
  inputBg: "#2d2d30", drawerBg: "#1e1e1e", selectBorder: "#007acc",
} as const

const themeOverrides = computed<GlobalThemeOverrides>(() => {
  const p = isDark.value ? DARK : LIGHT
  const d = NAIVE_DENSITY_BASE
  return {
    common: {
      primaryColor: p.primary, primaryColorHover: p.primaryHover, primaryColorPressed: p.primaryPressed, primaryColorSuppl: p.primarySuppl,
    },
    Layout: { color: isDark.value ? "#0B1120" : "#EEF1F6" },
    Card: { borderRadius: `${d.borderRadius}px`, paddingMedium: `${d.cardPaddingMedium}px` },
    Button: { borderRadiusMedium: `${d.borderRadius}px` },
    Input: { borderRadius: `${d.borderRadiusSmall}px` },
    DataTable: { borderRadius: `${d.borderRadius}px`, thFontWeight: "600" },
    Select: { peers: { InternalSelection: { color: p.inputBg, borderActive: p.selectBorder, borderFocus: p.selectBorder } } },
    Drawer: { bodyPadding: "0", color: p.drawerBg },
    Alert: { border: "none" },
  }
})

// ── 门禁状态徽章 ──
const GATE_ICONS: Record<string, any> = {
  PASS: CheckCircle,
  CONDITIONAL: Activity,
  FAIL: BarChart3,
  LOCKED: Lock,
} as const

const GATE_COLORS: Record<string, string> = {
  PASS: "var(--shuxia-success)",
  CONDITIONAL: "var(--shuxia-warning)",
  FAIL: "var(--shuxia-error)",
  LOCKED: "var(--shuxia-text-muted)",
} as const

function renderMenuLabel(label: string, gateStatus?: string) {
  if (!gateStatus) return label
  const icon = GATE_ICONS[gateStatus]
  const color = GATE_COLORS[gateStatus] || "var(--shuxia-text-muted)"
  return () => h("span", { class: "menu-label-with-gate" }, [
    h("span", { class: "menu-label-text" }, label),
    icon ? h(NIcon, { size: 13, color, class: "menu-gate-badge" }, { default: () => h(icon) }) : null,
  ])
}

const menuOptions: MenuOption[] = [
  { label: "首页", key: "/", icon: renderIcon(Package) },
  {
    label: () => h("span", { class: "menu-pipeline-header" }, "创作流水线"),
    key: "_pipeline_header",
    type: "group",
    children: [
      { label: renderMenuLabel("P0·沙盒定义", "CONDITIONAL"), key: "/writing/overview/", icon: renderIcon(Globe) },
      { label: renderMenuLabel("P1·骨架搭建", "LOCKED"), key: "/writing/design/", icon: renderIcon(GitBranch) },
      { label: renderMenuLabel("P2·剧情编织", "LOCKED"), key: "/writing/plan/", icon: renderIcon(Columns3) },
      { label: renderMenuLabel("P3·细节降噪", "LOCKED"), key: "/writing/chapter/", icon: renderIcon(Edit) },
      { label: renderMenuLabel("P4·全局润色", "LOCKED"), key: "/writing/audit/", icon: renderIcon(CheckCircle) },
    ],
  },
  { label: "工作台", key: "/workbench-unified", icon: renderIcon(Monitor) },
  { label: "亚文化包", key: "/writing/packages", icon: renderIcon(FileText) },
  { label: "设置", key: "/settings", icon: renderIcon(Settings) },
]

// ── 选书对话框 ──
const showBookPicker = ref(false)
const pendingMenuKey = ref<string | null>(null)

const bookTableCols = computed(() => [
  { title: '作品', key: 'label', width: 250, ellipsis: { tooltip: true } },
  { title: '', key: 'arrow', width: 30, render: () => h('span', { style: 'color:var(--shuxia-text-muted)' }, '→') },
])

function navigate(key: string) {
  if (key === "_pipeline_header") return
  const novelId = route.params.novelId as string

  const MAP: Record<string, (nid: string) => string> = {
    "/writing/overview/": (n) => `/writing/${n}/overview`,
    "/writing/overview/world": (n) => `/writing/${n}/overview`,
    "/writing/overview/axiom": (n) => `/writing/${n}/overview`,
    "/writing/cast/": (n) => `/writing/${n}/cast`,
    "/writing/design/": (n) => `/writing/design/${n}`,
    "/writing/design/main": (n) => `/writing/design/${n}`,
    "/writing/volume/": (n) => `/writing/${n}/volume/1`,
    "/writing/foreshadows/": (n) => `/writing/${n}/foreshadows`,
    "/writing/foreshadows/recover": (n) => `/writing/${n}/foreshadows`,
    "/writing/plan/": (n) => `/writing/${n}/chapter/1/plan`,
    "/writing/plan/main": (n) => `/writing/${n}/chapter/1/plan`,
    "/writing/plan/enum": (n) => `/writing/${n}/chapter/1/plan`,
    "/writing/chapter/": (n) => `/writing/chapter/${n}`,
    "/writing/chapter/write": (n) => `/writing/chapter/${n}`,
    "/writing/audit/": (n) => `/writing/${n}/audit`,
    "/writing/audit/rhythm": (n) => `/writing/${n}/audit`,
    "/writing/audit/eval": (n) => `/writing/${n}/audit`,
  }

  const resolver = MAP[key]
  if (resolver) {
    if (novelId) { router.push(resolver(novelId)) }
    else if (bookOptions.value.length > 0) {
      pendingMenuKey.value = key
      showBookPicker.value = true
    } else {
      router.push("/writing/novels")
    }
  } else {
    router.push(key)
  }
}

function onBookPicked(novelId: string) {
  showBookPicker.value = false
  const key = pendingMenuKey.value
  if (!key) { router.push("/writing/novels"); return }
  const MAP: Record<string, (nid: string) => string> = {
    "/writing/overview/": (n) => `/writing/${n}/overview`,
    "/writing/overview/world": (n) => `/writing/${n}/overview`,
    "/writing/overview/axiom": (n) => `/writing/${n}/overview`,
    "/writing/cast/": (n) => `/writing/${n}/cast`,
    "/writing/design/": (n) => `/writing/design/${n}`,
    "/writing/design/main": (n) => `/writing/design/${n}`,
    "/writing/volume/": (n) => `/writing/${n}/volume/1`,
    "/writing/foreshadows/": (n) => `/writing/${n}/foreshadows`,
    "/writing/foreshadows/recover": (n) => `/writing/${n}/foreshadows`,
    "/writing/plan/": (n) => `/writing/${n}/chapter/1/plan`,
    "/writing/plan/main": (n) => `/writing/${n}/chapter/1/plan`,
    "/writing/plan/enum": (n) => `/writing/${n}/chapter/1/plan`,
    "/writing/chapter/": (n) => `/writing/chapter/${n}`,
    "/writing/chapter/write": (n) => `/writing/chapter/${n}`,
    "/writing/audit/": (n) => `/writing/${n}/audit`,
    "/writing/audit/rhythm": (n) => `/writing/${n}/audit`,
    "/writing/audit/eval": (n) => `/writing/${n}/audit`,
  }
  const resolver = MAP[key]
  if (resolver) router.push(resolver(novelId))
  else router.push("/writing/novels")
}

function goToBook(novelId: string) {
  router.push("/writing/novels")
  activeBookId.value = novelId
}

function fmtNum(n: number): string {
  if (n >= 10000) return (n / 10000).toFixed(1) + "w"
  if (n >= 1000) return (n / 1000).toFixed(1) + "k"
  return String(n)
}

function fmtWords(n: number): string {
  if (!n) return "0"
  if (n >= 10000) return (n / 10000).toFixed(1) + "w"
  if (n >= 1000) return (n / 1000).toFixed(1) + "k"
  return String(n)
}

async function checkHealth() {
  try {
    await api.get('/health')
      backendOnline.value = true
  } catch {
    backendOnline.value = false
  }
}

async function loadSidebarStats() {
  try {
    const resp = await api.get('/stats')
    const data = resp.data
    stats.value = {
      totalNovels: data.total_novels || 0,
      totalChapters: data.total_chapters || 0,
      totalWords: data.total_words || 0,
    }
  } catch { /* silent */ }
  finally { statsLoading.value = false }
}

async function loadBookOptions() {
  try {
    const resp = await api.get('/writing/novels')
    const data = resp.data
    const novels = data.novels || []
    bookOptions.value = novels.map((n: any) => ({
      label: n.title || '未命名',
      value: n.id,
    }))
  } catch { /* silent */ }
}

function refreshAll() {
  statsLoading.value = true
  checkHealth()
  loadSidebarStats()
  loadBookOptions()
}


function onGlobalKeydown(e: KeyboardEvent) {
  if ((e.ctrlKey || e.metaKey) && e.key === "k") {
    e.preventDefault()
    showCommandPalette.value = !showCommandPalette.value
  }
}


  runColdStart()
  onMounted(() => {
  checkHealth()
  loadSidebarStats()
  loadBookOptions()
  appStore.fetchVersion()
  healthTimer = setInterval(checkHealth, 30000)
  window.addEventListener("keydown", onGlobalKeydown)
})

onUnmounted(() => {
  if (healthTimer) clearInterval(healthTimer)
  if (slowTimer) clearTimeout(slowTimer)
  window.removeEventListener("keydown", onGlobalKeydown)
})
</script>

<style>
.app-layout { height: 100vh; overflow: hidden; }
.app-sider { height: 100vh; display: flex; flex-direction: column; }

/* 品牌 */
.app-logo {
  display: flex; align-items: center; gap: 8px;
  padding: 18px 18px 12px;
  border-bottom: 1px solid var(--shuxia-border);
}
.logo-icon-wrap {
  width: 34px; height: 34px; display: flex; align-items: center; justify-content: center;
  background: var(--shuxia-accent-soft); border-radius: 8px;
}
.logo-text {
  font-family: var(--shuxia-font-mono); font-size: 16px;
  font-weight: 600; color: var(--shuxia-text-primary);
}
.logo-version {
  font-family: var(--shuxia-font-mono); font-size: 10px;
  color: var(--shuxia-text-muted); background: var(--shuxia-bg-elevated);
  padding: 2px 6px; border-radius: 4px; margin-left: auto;
}

/* 侧边栏统计 */
.sidebar-stats {
  padding: 12px 18px;
  border-bottom: 1px solid var(--shuxia-divider);
}
.sidebar-stats-grid {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px;
}
.ss-item {
  display: flex; flex-direction: column; align-items: center;
  padding: 6px 4px; background: var(--shuxia-bg-elevated); border-radius: 8px;
  cursor: default;
}
.ss-val {
  font-size: 13px; font-weight: 700; font-family: var(--shuxia-font-mono);
  color: var(--shuxia-accent);
}
.ss-label {
  font-size: 10px; color: var(--shuxia-text-muted); margin-top: 1px;
}

/* 书籍快捷切换 */
.sidebar-book-switch {
  padding: 8px 14px;
  border-bottom: 1px solid var(--shuxia-divider);
}

/* 导航 */
.app-menu { flex: 1; overflow-y: auto; }

/* 底部 */
.app-sidebar-footer {
  display: flex; flex-direction: column; gap: 6px;
  padding: 10px 16px;
  border-top: 1px solid var(--shuxia-border);
  font-size: 12px; color: var(--shuxia-text-muted);
}
.sidebar-footer-row {
  display: flex; align-items: center; gap: 6px;
}
.health-dot {
  width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0;
  transition: background var(--shuxia-transition-base);
}
.health-text { line-height: 1; font-size: 11px; }

/* 主内容 */
.app-content { height: 100vh; overflow-y: auto; background: var(--shuxia-bg-base); }
.page-fade-enter-active, .page-fade-leave-active { transition: opacity 150ms ease; }
.page-fade-enter-from, .page-fade-leave-to { opacity: 0; }

/* 门禁徽章 */
.menu-label-with-gate { display: inline-flex; align-items: center; gap: 6px; width: 100%; }
.menu-label-text { flex: 1; }
.menu-gate-badge { flex-shrink: 0; }
.menu-pipeline-header {
  font-size: 10px; font-weight: 600; text-transform: uppercase;
  letter-spacing: 0.08em; color: var(--shuxia-text-muted);
  padding: var(--shuxia-space-xs) 0;
  margin: 0;
  line-height: 1.2;
}

/* ponytail: 压缩 n-menu group header 默认留白 | 触发条件: 升级 Naive UI ≥3.0 后删除本覆盖 */
:deep(.n-menu-item-group-header) {
  padding: var(--shuxia-space-xs) 12px;
  margin: 0;
}
:deep(.n-menu-item-group-header + .n-menu-item) {
  margin-top: 0;
}

/* T4.6 Cold start loading overlay */
.loading-overlay {
  position: fixed; inset: 0; z-index: 9999;
  display: flex; align-items: center; justify-content: center;
  background: var(--shuxia-bg-base);
}
.loading-card {
  display: flex; flex-direction: column; align-items: center; gap: 20px;
  padding: 48px 64px; border-radius: 16px;
  background: var(--shuxia-bg-elevated);
  box-shadow: 0 4px 24px rgba(0,0,0,0.08);
  min-width: 320px;
}
.loading-text {
  display: flex; flex-direction: column; align-items: center; gap: 4px;
}
.loading-title {
  font-family: var(--shuxia-font-heading); font-size: 20px; font-weight: 600;
  color: var(--shuxia-text-primary);
}
.loading-step {
  font-size: 13px; color: var(--shuxia-text-muted);
}
.loading-card .n-progress { width: 100%; }
.loading-slow {
  font-size: 12px; color: var(--shuxia-warning, #f0a020);
}
</style>
