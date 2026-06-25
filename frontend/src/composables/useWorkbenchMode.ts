import { ref, watch } from 'vue'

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

export function useWorkbenchMode() {
  function toggleMode() {
    currentMode.value = currentMode.value === 'convenience' ? 'expert' : 'convenience'
  }

  function setMode(mode: WorkbenchMode) {
    currentMode.value = mode
  }

  return { currentMode, toggleMode, setMode }
}
