/**
 * views/subculture/components/TypeBadge.vue 源码级 smoke test (D5 — 类型徽章组件)
 *
 * 项目约束：未引入 @vue/test-utils，沿用 import.meta.glob('?raw') 源码级断言范式。
 *
 * 验证：
 *  - Props 接收 type (string|null) + size ('sm'|'md')
 *  - 使用 getBadgeConfig 获取配置
 *  - 渲染 n-icon + label + 配色（背景 color+20 透明度，文字 color）
 *  - size 'sm' / 'md' 差异
 *
 * 关联 spec: L4-212 scenario "色盲可达性"（图标+文字+颜色三重）
 * 关联决策: design.md D5
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./TypeBadge.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./TypeBadge.vue'] as string

describe('TypeBadge.vue — 源码已加载', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

describe('TypeBadge.vue — Props 契约 (D5)', () => {
  it('定义 props.type (string|null)，含默认值 null', () => {
    expect(SOURCE).toMatch(/type:\s*\{[^}]*type:\s*String/)
    expect(SOURCE).toMatch(/default:\s*null|default:\s*\(\)\s*=>\s*null/)
  })

  it('定义 props.size (sm|md)，默认 md', () => {
    expect(SOURCE).toMatch(/size:\s*\{[^}]*type:\s*String/)
    expect(SOURCE).toMatch(/default:\s*['"]md['"]/)
  })

  it('size validator 限定 sm|md', () => {
    expect(SOURCE).toMatch(/validator/)
    expect(SOURCE).toMatch(/['"]sm['"]/)
    expect(SOURCE).toMatch(/['"]md['"]/)
  })
})

describe('TypeBadge.vue — 使用 typeBadgeConfig (D5 单一来源)', () => {
  it('从 constants/typeBadgeConfig 导入 getBadgeConfig', () => {
    expect(SOURCE).toMatch(/from\s+['"][^'"]*typeBadgeConfig['"]/)
    expect(SOURCE).toMatch(/getBadgeConfig/)
  })

  it('computed cfg 调用 getBadgeConfig(props.type)', () => {
    expect(SOURCE).toMatch(/getBadgeConfig\s*\(\s*props\.type/)
  })
})

describe('TypeBadge.vue — 渲染结构 (D5, L4-212 "色盲可达性")', () => {
  it('渲染 <span class="type-badge"> 根元素', () => {
    expect(SOURCE).toMatch(/class="type-badge"/)
  })

  it('渲染 n-icon 绑定 cfg.icon', () => {
    expect(SOURCE).toMatch(/<n-icon/)
    expect(SOURCE).toMatch(/:component="cfg\.icon"/)
  })

  it('渲染 cfg.label 文字', () => {
    expect(SOURCE).toMatch(/{{\s*cfg\.label\s*}}/)
  })

  it('背景色使用 cfg.color + 20 透明度衍生', () => {
    expect(SOURCE).toMatch(/cfg\.color\s*\+\s*['"]20['"]/)
  })

  it('文字颜色使用 cfg.color', () => {
    expect(SOURCE).toMatch(/color:\s*cfg\.color/)
  })
})

describe('TypeBadge.vue — size 变体 (D5)', () => {
  it('含 size sm 与 md 样式区分', () => {
    expect(SOURCE).toMatch(/type-badge--sm|type-badge--md|\.sm\b/)
  })

  it('computed class 绑定 size 修饰符', () => {
    expect(SOURCE).toMatch(/type-badge--\$\{|`type-badge--\$\{/)
  })
})
