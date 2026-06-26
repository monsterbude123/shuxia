/**
 * 命令面板注册表 Pinia store (D1 — 命令面板架构)
 *
 * App.vue 根级 <CommandPalette> 单例通过此 store 获取命令项，
 * 业务页（SubcultureLibrary / PackageDetailView / ImportView）onMounted 注册、
 * onUnmounted 注销，实现跨路由切换时命令项自动刷新。
 *
 * 关联 spec: L4-210 scenario "组件挂载位置" / "跨路由切换面板状态隔离"
 * 关联决策: design.md D1
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Component } from 'vue'

/** 命令项接口（spec L4-210 + design.md D1） */
export interface Command {
  /** 唯一 ID（业务页命名空间，如 'sc-go-library'） */
  id: string
  /** 显示名称 */
  label: string
  /** 分组：「跳转」/「搜索」/「操作」 */
  category: string
  /** 关键词（用于 includes 子串匹配过滤，spec L4-210 Open Question Q1 初版 includes） */
  keywords?: string[]
  /** lucide-vue-next 图标组件 */
  icon: Component
  /** 快捷键提示文字（如 'Ctrl+K'） */
  shortcut?: string
  /** 触发动作（闭包捕获路由/store 上下文） */
  action: () => void
  /** 需要 novelId 才显示（写作视图命令用） */
  needNovel?: boolean
}

export const useCommandRegistryStore = defineStore('commandRegistry', () => {
  /** 已注册命令列表（响应式，CommandPalette computed 依赖此 ref） */
  const commands = ref<Command[]>([])

  /**
   * 注册命令项。
   *
   * - 重复 id：后注册覆盖先注册（spec L4-210 scenario "跨路由切换面板状态隔离"
   *   要求路由切换时命令刷新，去重保证同一业务页多次 onMounted 不膨胀）
   * - 业务页应在 onMounted 同步调用（非异步），确保面板唤起时命令已就绪
   */
  function register(cmds: Command[]): void {
    if (cmds.length === 0) return
    const merged = [...commands.value]
    for (const cmd of cmds) {
      const idx = merged.findIndex(c => c.id === cmd.id)
      if (idx >= 0) {
        merged[idx] = cmd // 后注册覆盖（去重，避免同一业务页多次 onMounted 膨胀）
      } else {
        merged.push(cmd)
      }
    }
    commands.value = merged
  }

  /**
   * 按 id 注销命令项。
   *
   * 业务页 onUnmounted 调用，传入 onMounted 时注册的 id 列表。
   * 不存在的 id 静默忽略（避免组件卸载顺序导致的竞态）。
   */
  function unregister(ids: string[]): void {
    if (ids.length === 0) return
    const removeSet = new Set(ids)
    commands.value = commands.value.filter(c => !removeSet.has(c.id))
  }

  /** 清空所有命令项（路由切到非亚文化域时可调用） */
  function clear(): void {
    commands.value = []
  }

  return {
    commands,
    register,
    unregister,
    clear,
  }
})
