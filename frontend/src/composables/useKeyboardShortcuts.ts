import { onMounted, onUnmounted } from "vue"

/**
 * 快捷键处理器映射（全部可选）
 */
export interface KeyboardShortcutHandlers {
  commandPalette?: () => void
  toggleContextInspector?: () => void
  toggleTaskPanel?: () => void
  sendChatMessage?: () => void
  newFile?: () => void
  saveFile?: () => void
  closeTab?: () => void
  reopenTab?: () => void
  switchView?: (index: number) => void
  focusFileTree?: () => void
  focusAgentBuilder?: () => void
  focusSkillPanel?: () => void
  navigateDiff?: (direction: "up" | "down") => void
  acceptDiff?: () => void
  rejectDiff?: () => void
  skillComplete?: () => void
  fullSearch?: () => void
  rename?: () => void
  splitPane?: () => void
}

interface Binding {
  ctrlKey: boolean
  shiftKey: boolean
  altKey: boolean
  key: string
  handler: () => void
  /** 允许在 input/textarea 焦点时触发 */
  allowInInput?: boolean
}

function isInputFocused(el: EventTarget | null): boolean {
  const tag = (el as HTMLElement)?.tagName
  return tag === "INPUT" || tag === "TEXTAREA" || (el as HTMLElement)?.isContentEditable === true
}

/**
 * 全局键盘快捷键组合式函数
 *
 * Usage:
 *   useKeyboardShortcuts({
 *     saveFile: () => editor.save(),
 *     commandPalette: () => showPalette.value = true,
 *   })
 *
 * - 所有 handler 可选，未提供则对应快捷键无效果（不报错）
 * - 在 input/textarea 焦点时默认不拦截，Ctrl+N/S/W 除外
 */
export function useKeyboardShortcuts(handlers: KeyboardShortcutHandlers) {
  const bindings: Binding[] = buildBindings(handlers)

  function onKeyDown(e: KeyboardEvent) {
    const inInput = isInputFocused(e.target)

    for (const b of bindings) {
      if (inInput && !b.allowInInput) continue

      const keyMatch = e.key.toLowerCase() === b.key.toLowerCase()
      const ctrlMatch = b.ctrlKey === (e.ctrlKey || e.metaKey)
      const shiftMatch = b.shiftKey === e.shiftKey
      const altMatch = b.altKey === (e.altKey || false)

      if (keyMatch && ctrlMatch && shiftMatch && altMatch) {
        e.preventDefault()
        b.handler()
        return
      }
    }
  }

  onMounted(() => window.addEventListener("keydown", onKeyDown))
  onUnmounted(() => window.removeEventListener("keydown", onKeyDown))

  return { bindings }
}

function buildBindings(h: KeyboardShortcutHandlers): Binding[] {
  const list: Binding[] = []

  const add = (
    handler: (() => void) | undefined,
    opts: { ctrl?: boolean; shift?: boolean; alt?: boolean; key: string; allowInInput?: boolean },
  ) => {
    if (!handler) return
    list.push({
      ctrlKey: opts.ctrl ?? false,
      shiftKey: opts.shift ?? false,
      altKey: opts.alt ?? false,
      key: opts.key,
      handler,
      allowInInput: opts.allowInInput ?? false,
    })
  }

  add(h.commandPalette, { ctrl: true, key: "k" })
  add(h.toggleContextInspector, { ctrl: true, key: "j" })
  add(h.toggleTaskPanel, { ctrl: true, key: "`" })
  add(h.sendChatMessage, { ctrl: true, key: "enter" })
  add(h.newFile, { ctrl: true, key: "n", allowInInput: true })
  add(h.saveFile, { ctrl: true, key: "s", allowInInput: true })
  add(h.closeTab, { ctrl: true, key: "w", allowInInput: true })
  add(h.reopenTab, { ctrl: true, shift: true, key: "t" })
  add(h.switchView ? () => h.switchView!(1) : undefined, { ctrl: true, key: "1" })
  add(h.switchView ? () => h.switchView!(2) : undefined, { ctrl: true, key: "2" })
  add(h.switchView ? () => h.switchView!(3) : undefined, { ctrl: true, key: "3" })
  add(h.switchView ? () => h.switchView!(4) : undefined, { ctrl: true, key: "4" })
  add(h.focusFileTree, { ctrl: true, shift: true, key: "e" })
  add(h.focusAgentBuilder, { ctrl: true, shift: true, key: "a" })
  add(h.focusSkillPanel, { ctrl: true, shift: true, key: "k" })
  add(h.navigateDiff ? () => h.navigateDiff!("up") : undefined, { alt: true, key: "arrowup" })
  add(h.navigateDiff ? () => h.navigateDiff!("down") : undefined, { alt: true, key: "arrowdown" })
  add(h.acceptDiff, { alt: true, key: "enter" })
  add(h.rejectDiff, { alt: true, key: "backspace" })
  add(h.skillComplete, { ctrl: true, key: "/" })
  add(h.fullSearch, { ctrl: true, shift: true, key: "f" })
  add(h.rename, { key: "f2" })
  add(h.splitPane, { ctrl: true, shift: true, key: "d" })

  return list
}
