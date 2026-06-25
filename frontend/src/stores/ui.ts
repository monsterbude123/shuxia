import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { storageKeys } from "../config/storageKeys"

export type ThemeMode = "light" | "dark" | "system" | "anchor"
export type FontSizePreset = "small" | "normal" | "large"

export const useUIStore = defineStore("ui", () => {
  const theme = ref<ThemeMode>(
    (localStorage.getItem(storageKeys.theme) as ThemeMode) || "system",
  )

  const resolvedDark = computed(() => {
    if (theme.value === "dark" || theme.value === "anchor") return true
    if (theme.value === "system") return window.matchMedia("(prefers-color-scheme: dark)").matches
    return false
  })

  const fontSize = ref<FontSizePreset>(
    (localStorage.getItem("shuxia-font-size") as FontSizePreset) || "normal",
  )

  function applyTheme() {
    if (theme.value === "anchor") {
      document.documentElement.setAttribute("data-theme", "anchor")
    } else {
      const dark = resolvedDark.value
      document.documentElement.setAttribute("data-theme", dark ? "dark" : "light")
    }
  }

  function setTheme(t: ThemeMode) {
    theme.value = t
    localStorage.setItem(storageKeys.theme, t)
    applyTheme()
  }

  function cycleTheme() {
    const order: ThemeMode[] = ["light", "dark", "anchor", "system"]
    const idx = order.indexOf(theme.value)
    setTheme(order[(idx + 1) % order.length])
  }

  function setFontSize(fs: FontSizePreset) {
    fontSize.value = fs
    localStorage.setItem("shuxia-font-size", fs)
    const sizes = { small: 13, normal: 14, large: 16 }
    document.documentElement.style.fontSize = sizes[fs] + "px"
  }

  // 初始化
  applyTheme()
  setFontSize(fontSize.value)

  // 监听系统主题变化
  if (typeof window !== "undefined" && window.matchMedia) {
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
      if (theme.value === "system") applyTheme()
    })
  }

  return { theme, resolvedDark, fontSize, setTheme, cycleTheme, setFontSize }
})
