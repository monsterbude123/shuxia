import { onMounted, onUnmounted } from "vue"

type KeyAction = { key: string; ctrl?: boolean; shift?: boolean; handler: () => void; description: string }

/**
 * 全局键盘快捷键组合式函数
 * Usage: useKeyboard([{ key: "s", ctrl: true, handler: save, description: "保存" }])
 */
export function useKeyboard(actions: KeyAction[]) {
  function onKeyDown(e: KeyboardEvent) {
    // Don't capture when in input/textarea (but allow Ctrl+S override in textarea)
    const tag = (e.target as HTMLElement)?.tagName
    const isInput = tag === "INPUT" || tag === "TEXTAREA"
    
    for (const action of actions) {
      if (isInput && !action.ctrl) continue // in inputs, only allow ctrl shortcuts
      
      const keyMatch = e.key.toLowerCase() === action.key.toLowerCase()
      const ctrlMatch = !!action.ctrl === (e.ctrlKey || e.metaKey)
      const shiftMatch = !!action.shift === e.shiftKey
      
      if (keyMatch && ctrlMatch && shiftMatch) {
        e.preventDefault()
        action.handler()
        return
      }
    }
  }

  onMounted(() => window.addEventListener("keydown", onKeyDown))
  onUnmounted(() => window.removeEventListener("keydown", onKeyDown))

  return { shortcuts: actions.map(a => `${a.ctrl ? "Ctrl+" : ""}${a.shift ? "Shift+" : ""}${a.key.toUpperCase()}: ${a.description}`) }
}
