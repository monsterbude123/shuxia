<template>
  <header class="subculture-topbar">
    <!-- 左侧：品牌 + 工作区切换器（spec L4-211 scenario "顶栏全局导航剥离"） -->
    <div class="subculture-topbar__brand">
      <span class="subculture-topbar__logo">SHUXIA</span>
      <span class="subculture-topbar__sep">/</span>
      <n-dropdown trigger="click" :options="workspaceOptions" @select="onSwitchWorkspace">
        <button type="button" class="workspace-switcher">
          <n-icon :size="14"><LayoutGrid /></n-icon>
          <span class="workspace-switcher__label">亚文化工作区</span>
          <n-icon :size="12"><ChevronDown /></n-icon>
        </button>
      </n-dropdown>
    </div>

    <!-- 右侧：命令面板入口 + 单一主 CTA -->
    <div class="subculture-topbar__actions">
      <!-- 命令面板入口（spec L4-211 scenario "顶栏命令面板入口可见"） -->
      <n-button quaternary size="small" @click="openCmdPalette" title="快捷键 Cmd+K / Ctrl+K">
        <template #icon><n-icon :size="14"><Search /></n-icon></template>
        <span class="cmd-hint">搜索 <kbd class="kbd">⌘K</kbd></span>
      </n-button>

      <!-- 单一主 CTA「导入新包」（橙色 #F97316，spec scenario "单一主 CTA"） -->
      <n-button class="topbar-cta" size="small" @click="emit('navigate-import')">
        <template #icon><n-icon :size="14"><Upload /></n-icon></template>
        导入新包
      </n-button>
    </div>
  </header>
</template>

<script setup lang="ts">
/**
 * SubcultureTopBar — 亚文化库顶栏 (P8.3, spec L4-211)
 *
 * 顶栏收敛为：工作区切换器 + 命令面板入口（⌘K）+ 单一主 CTA「导入新包」
 * 次级操作（创建/提取）已收敛到命令面板操作组与右栏空态引导卡，不在顶栏渲染。
 *
 * 关联 spec: subculture-master-detail-diff (L4-211) scenario "顶栏命令面板入口可见" / "单一主 CTA"
 * 关联决策: design.md D8（命令面板 inject）
 */
import { inject } from 'vue'
import { useRouter } from 'vue-router'
import { NButton, NIcon, NDropdown } from 'naive-ui'
import { Search, Upload, LayoutGrid, ChevronDown } from 'lucide-vue-next'

const emit = defineEmits<{
  (e: 'navigate-import'): void
}>()

const router = useRouter()

// ── D8: 命令面板 inject（spec scenario "顶栏命令面板入口可见"） ──
const openCommandPalette = inject<() => void>('openCommandPalette', () => {})
function openCmdPalette() {
  openCommandPalette()
}

// ── 工作区切换器选项（spec scenario "顶栏全局导航剥离"） ──
const workspaceOptions = [
  { label: '亚文化工作区', key: '/subculture-library' },
  { label: '首页', key: '/' },
  { label: '创作流水线', key: '/pipeline' },
  { label: '工作台', key: '/writing' },
  { label: '亚文化包', key: '/packages' },
  { label: '设置', key: '/settings' },
]

function onSwitchWorkspace(key: string) {
  router.push(key)
}
</script>

<style scoped>
.subculture-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  height: 52px;
  background: var(--shuxia-bg-surface);
  border-bottom: 1px solid var(--shuxia-border);
  flex-shrink: 0;
}

.subculture-topbar__brand {
  display: flex;
  align-items: center;
  gap: 8px;
  font-family: var(--shuxia-font-mono);
}

.subculture-topbar__logo {
  font-size: 14px;
  font-weight: 700;
  color: var(--shuxia-accent);
  letter-spacing: 0.12em;
}

.subculture-topbar__sep {
  color: var(--shuxia-text-muted);
}

.workspace-switcher {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 8px;
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm);
  background: transparent;
  cursor: pointer;
  font-size: 13px;
  color: var(--shuxia-text-secondary);
  transition: border-color 0.15s;
}

.workspace-switcher:hover {
  border-color: var(--shuxia-accent);
  color: var(--shuxia-accent);
}

.workspace-switcher__label {
  font-family: var(--shuxia-font-mono);
}

.subculture-topbar__actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.cmd-hint {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.kbd {
  display: inline-block;
  padding: 1px 5px;
  font-size: 10px;
  font-family: var(--shuxia-font-mono);
  background: var(--shuxia-bg-elevated);
  border: 1px solid var(--shuxia-border);
  border-radius: 3px;
  color: var(--shuxia-text-muted);
}

/* 单一主 CTA 橙色（spec scenario "单一主 CTA"：#F97316） */
.topbar-cta {
  background: #F97316 !important;
  border-color: #F97316 !important;
  color: #fff !important;
}

.topbar-cta:hover {
  background: #ea680c !important;
  border-color: #ea680c !important;
}

@media (max-width: 1023px) {
  .subculture-topbar {
    padding: 0 12px;
  }

  .cmd-hint .kbd {
    display: none;
  }
}
</style>
