import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

export type WorkbenchMode = 'convenience' | 'expert'

const STORAGE_KEY = 'shuxia-workbench-mode'
const LEGACY_KEY = 'shuxia-workbench-layout'

function migrateLegacy(): void {
  const legacyValue = localStorage.getItem(LEGACY_KEY)
  if (legacyValue === null) return

  const mapping: Record<string, string> = {
    'trae': 'expert',
    'unified': 'expert',
    'simple': 'convenience',
    'default': 'convenience',
  }
  const newValue = (mapping[legacyValue] ?? 'convenience') as WorkbenchMode
  localStorage.setItem(STORAGE_KEY, newValue)
  localStorage.removeItem(LEGACY_KEY)
}

function readMode(): WorkbenchMode {
  migrateLegacy()
  const stored = localStorage.getItem(STORAGE_KEY)
  if (stored === 'expert' || stored === 'convenience') return stored
  return 'convenience'
}

// singleton ref to share across components
const currentMode = ref<WorkbenchMode>(readMode())

// sync writes back to localStorage
watch(currentMode, (val) => {
  localStorage.setItem(STORAGE_KEY, val)
})

/**
 * 同步路由到当前 mode。
 * 必须在组件 setup 阶段调用（useRoute/useRouter 的约束）。
 *
 * 路由同步规则：
 * - /workbench-unified 切到 convenience → 跳到 /writing/:novelId（无 novelId 则不跳）
 * - /writing/chapter/:novelId → 章节编辑器是便利模式专用，切到 expert 时只切 ref 不跳路由
 * - /writing/:novelId → 同路由切组件，由 DynamicWorkbenchRouter 监听 currentMode
 * - 其他路由 → 不跳
 */
function syncRoute(router: ReturnType<typeof useRouter>, path: string, novelId: string, mode: WorkbenchMode) {
  // /workbench-unified → 切到便利模式时跳到 /writing/:novelId
  if (path === '/workbench-unified' && mode === 'convenience' && novelId) {
    router.push(`/writing/${novelId}`)
    return
  }

  // /writing/chapter/:novelId（章节编辑器）→ 不跳路由（便利模式专用）
  if (path.startsWith('/writing/chapter/')) {
    return
  }

  // /writing/:novelId → 同路由切组件，不跳转
  if (path.match(/^\/writing\/[^/]+$/)) {
    return
  }
}

export function useWorkbenchMode() {
  const route = useRoute()
  const router = useRouter()

  function toggleMode() {
    const next = currentMode.value === 'convenience' ? 'expert' : 'convenience'
    currentMode.value = next
    syncRoute(router, route.path, route.params.novelId as string, next)
  }

  function setMode(mode: WorkbenchMode) {
    currentMode.value = mode
    syncRoute(router, route.path, route.params.novelId as string, mode)
  }

  return { currentMode, toggleMode, setMode }
}
