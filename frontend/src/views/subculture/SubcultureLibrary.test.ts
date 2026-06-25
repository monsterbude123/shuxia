/**
 * views/subculture/SubcultureLibrary.vue 模板验证 (F01 — 删除条目确认对话框)
 *
 * 项目当前未引入 @vue/test-utils（约束：不引入新依赖），
 * 此测试以"源码级 smoke test"方式验证模板结构：
 *  - 删除按钮被 <n-popconfirm> 包裹
 *  - popconfirm 文案为指定确认语
 *  - @positive-click 触发 onRemove(item.id)
 *  - trigger 按钮保留 @click.stop 阻止冒泡（避免触发条目点击编辑）
 *
 * 注：通过 import.meta.glob('?raw') 读取 .vue 源码字符串，避免依赖 node:fs
 * （tsconfig.app.json 的 types 仅含 vite/client，未配置 node）。
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./SubcultureLibrary.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./SubcultureLibrary.vue'] as string

describe('SubcultureLibrary — 删除确认对话框 (F01)', () => {
  it('源码已加载', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })

  it('模板包含 <n-popconfirm> 包裹删除按钮', () => {
    expect(SOURCE).toContain('<n-popconfirm')
    expect(SOURCE).toContain('</n-popconfirm>')
  })

  it('popconfirm 文案为"确定删除此条目？此操作不可撤销。"', () => {
    expect(SOURCE).toContain('确定删除此条目？此操作不可撤销。')
  })

  it('通过 @positive-click="onRemove(item.id)" 触发删除', () => {
    expect(SOURCE).toMatch(/@positive-click="onRemove\(item\.id\)"/)
  })

  it('trigger 按钮保留 @click.stop 阻止冒泡', () => {
    // 删除按钮 trigger 必须阻止冒泡，否则点击会触发条目编辑
    expect(SOURCE).toMatch(/@click\.stop/)
  })

  it('onRemove 函数仍调用 deleteSubcultureItem', () => {
    expect(SOURCE).toMatch(/deleteSubcultureItem/)
  })
})
