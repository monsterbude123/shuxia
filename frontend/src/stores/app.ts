/**
 * App 全局状态 store (F02 — 版本号动态读取)
 *
 * 职责：
 *  - 从后端 /api/health 拉取版本号，提供给 App.vue 侧边栏和 SettingsView 关于卡片共用
 *  - 失败 fallback：versionLabel 显示 "v?"
 *  - 不重复 fetch：已加载后直接返回（除非 force=true）
 *
 * 使用：
 *   const appStore = useAppStore()
 *   await appStore.fetchVersion()      // onMounted 时调用一次
 *   appStore.versionLabel              // 模板中引用 → "v0.5.0" 或 "v?"
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getHealth } from '../api/health'

export const useAppStore = defineStore('app', () => {
  const version = ref<string | null>(null)
  const loaded = ref(false)

  /** 版本号展示标签：成功为 "v{version}"，未加载或失败为 "v?" */
  const versionLabel = computed(() => (version.value ? `v${version.value}` : 'v?'))

  /**
   * 拉取后端版本号。
   * @param force 已加载时是否强制重新拉取（默认 false）
   */
  async function fetchVersion(force = false) {
    if (loaded.value && !force) return
    try {
      const { data } = await getHealth()
      version.value = data.version
    } catch {
      version.value = null
    } finally {
      loaded.value = true
    }
  }

  return { version, versionLabel, fetchVersion }
})
