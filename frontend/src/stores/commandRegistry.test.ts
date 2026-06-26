/**
 * stores/commandRegistry.ts 单元测试 (D1 — 命令面板注册表)
 *
 * 验证：
 *  - register(cmds) 追加命令到 commands
 *  - unregister(ids) 按 id 移除
 *  - 重复 id 去重（后注册覆盖）
 *  - clear() 清空
 *  - 跨实例隔离（createPinia 重新创建）
 *
 * 关联 spec: L4-210 scenario "组件挂载位置" / "跨路由切换面板状态隔离"
 * 关联决策: design.md D1
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { Tag, Search } from 'lucide-vue-next'
import type { Component } from 'vue'
import { useCommandRegistryStore, type Command } from './commandRegistry'

beforeEach(() => {
  setActivePinia(createPinia())
})

function makeCmd(overrides: Partial<Command> = {}): Command {
  return {
    id: 'cmd-1',
    label: '测试命令',
    category: '跳转',
    icon: Tag as unknown as Component,
    action: () => {},
    ...overrides,
  }
}

describe('commandRegistry — register (D1)', () => {
  it('初始 commands 为空数组', () => {
    const store = useCommandRegistryStore()
    expect(store.commands).toEqual([])
  })

  it('register 单个命令追加到 commands', () => {
    const store = useCommandRegistryStore()
    const cmd = makeCmd()
    store.register([cmd])
    expect(store.commands).toHaveLength(1)
    expect(store.commands[0].id).toBe('cmd-1')
  })

  it('register 多个命令一次性追加', () => {
    const store = useCommandRegistryStore()
    store.register([
      makeCmd({ id: 'a' }),
      makeCmd({ id: 'b' }),
      makeCmd({ id: 'c' }),
    ])
    expect(store.commands).toHaveLength(3)
    expect(store.commands.map(c => c.id)).toEqual(['a', 'b', 'c'])
  })

  it('重复 id 去重：后注册覆盖先注册', () => {
    const store = useCommandRegistryStore()
    store.register([makeCmd({ id: 'dup', label: '旧' })])
    store.register([makeCmd({ id: 'dup', label: '新' })])
    expect(store.commands).toHaveLength(1)
    expect(store.commands[0].label).toBe('新')
  })

  it('register 空数组不影响 commands', () => {
    const store = useCommandRegistryStore()
    store.register([makeCmd({ id: 'a' })])
    store.register([])
    expect(store.commands).toHaveLength(1)
  })
})

describe('commandRegistry — unregister (D1)', () => {
  it('unregister 按 id 移除单个命令', () => {
    const store = useCommandRegistryStore()
    store.register([makeCmd({ id: 'a' }), makeCmd({ id: 'b' })])
    store.unregister(['a'])
    expect(store.commands).toHaveLength(1)
    expect(store.commands[0].id).toBe('b')
  })

  it('unregister 批量移除多个 id', () => {
    const store = useCommandRegistryStore()
    store.register([makeCmd({ id: 'a' }), makeCmd({ id: 'b' }), makeCmd({ id: 'c' })])
    store.unregister(['a', 'c'])
    expect(store.commands).toHaveLength(1)
    expect(store.commands[0].id).toBe('b')
  })

  it('unregister 不存在的 id 静默无副作用', () => {
    const store = useCommandRegistryStore()
    store.register([makeCmd({ id: 'a' })])
    store.unregister(['not-exist'])
    expect(store.commands).toHaveLength(1)
  })

  it('unregister 空数组无副作用', () => {
    const store = useCommandRegistryStore()
    store.register([makeCmd({ id: 'a' })])
    store.unregister([])
    expect(store.commands).toHaveLength(1)
  })
})

describe('commandRegistry — clear (D1)', () => {
  it('clear 清空所有命令', () => {
    const store = useCommandRegistryStore()
    store.register([makeCmd({ id: 'a' }), makeCmd({ id: 'b' })])
    store.clear()
    expect(store.commands).toEqual([])
  })

  it('clear 空注册表无副作用', () => {
    const store = useCommandRegistryStore()
    store.clear()
    expect(store.commands).toEqual([])
  })
})

describe('commandRegistry — 跨路由切换隔离 (D1, L4-210 "跨路由切换面板状态隔离")', () => {
  it('不同 pinia 实例命令隔离', () => {
    const pinia1 = createPinia()
    setActivePinia(pinia1)
    const store1 = useCommandRegistryStore()
    store1.register([makeCmd({ id: 'route-a-cmd' })])

    // 切换到新 pinia（模拟路由切换后重新挂载）
    setActivePinia(createPinia())
    const store2 = useCommandRegistryStore()
    expect(store2.commands).toEqual([])

    // 旧 store 仍保留
    setActivePinia(pinia1)
    expect(useCommandRegistryStore().commands).toHaveLength(1)
  })

  it('业务页 onMounted register + onUnmounted unregister 模拟', () => {
    const store = useCommandRegistryStore()
    // 模拟 SubcultureLibrary onMounted
    store.register([
      makeCmd({ id: 'sc-go-library' }),
      makeCmd({ id: 'sc-new-entry' }),
    ])
    expect(store.commands).toHaveLength(2)

    // 模拟 onUnmounted
    store.unregister(['sc-go-library', 'sc-new-entry'])
    expect(store.commands).toEqual([])
  })
})

describe('commandRegistry — Command 接口字段 (D1)', () => {
  it('Command 含 id/label/category/icon/action 必填字段', () => {
    const store = useCommandRegistryStore()
    const action = vi.fn()
    store.register([{
      id: 'cmd-x',
      label: 'X',
      category: '操作',
      icon: Search as unknown as Component,
      action,
    }])
    const cmd = store.commands[0]
    expect(cmd.id).toBe('cmd-x')
    expect(cmd.label).toBe('X')
    expect(cmd.category).toBe('操作')
    expect(cmd.icon).toBeTruthy()
    expect(typeof cmd.action).toBe('function')
  })

  it('Command 可选字段 keywords/shortcut/needNovel', () => {
    const store = useCommandRegistryStore()
    store.register([{
      id: 'cmd-y',
      label: 'Y',
      category: '跳转',
      icon: Tag as unknown as Component,
      action: () => {},
      keywords: ['foo', 'bar'],
      shortcut: 'Ctrl+H',
      needNovel: true,
    }])
    const cmd = store.commands[0]
    expect(cmd.keywords).toEqual(['foo', 'bar'])
    expect(cmd.shortcut).toBe('Ctrl+H')
    expect(cmd.needNovel).toBe(true)
  })

  it('action 闭包可调用', () => {
    const store = useCommandRegistryStore()
    let called = 0
    store.register([makeCmd({ id: 'c', action: () => { called++ } })])
    store.commands[0].action()
    expect(called).toBe(1)
  })
})
