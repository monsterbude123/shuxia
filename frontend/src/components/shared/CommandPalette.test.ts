/**
 * components/shared/CommandPalette.vue 源码级 smoke test (D1, D8 — 命令面板改造)
 *
 * 项目约束：未引入 @vue/test-utils，沿用 import.meta.glob('?raw') 源码级断言范式。
 *
 * 验证 (06-26-subculture-ux-redesign P2.2)：
 *  - 读 commandRegistryStore.commands（删除硬编码 allCommands）
 *  - 三段分组渲染「跳转」「搜索」「操作」
 *  - 跨分组上下键导航（filtered 为扁平列表，自然跨组）
 *  - Tab 在输入框与列表间切换
 *  - 保留 visible 双向绑定 / Esc / Enter / ArrowUp/Down
 *
 * 关联 spec: L4-210 scenario "初始空查询展示三段" / "跨分组跳转" / "Tab 在输入框与列表间切换" / "Esc 关闭面板"
 * 关联决策: design.md D1, D8
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./CommandPalette.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./CommandPalette.vue'] as string

describe('CommandPalette.vue — 源码已加载', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

describe('CommandPalette.vue — 读 commandRegistryStore (D1, P2.2)', () => {
  it('从 stores/commandRegistry 导入 useCommandRegistryStore', () => {
    expect(SOURCE).toMatch(/from\s+['"][^'"]*commandRegistry['"]/)
    expect(SOURCE).toMatch(/useCommandRegistryStore/)
  })

  it('使用 commandRegistryStore.commands 作为命令来源', () => {
    expect(SOURCE).toMatch(/commandRegistryStore\.commands|registry\.commands|store\.commands/)
  })

  it('不再硬编码 allCommands computed 返回数组字面量', () => {
    // allCommands 应改为读 store，而非返回硬编码数组
    // 允许 allCommands computed 存在，但其内部应引用 store.commands
    expect(SOURCE).not.toMatch(/allCommands\s*=\s*computed\(\(\)\s*=>\s*\[/)
  })
})

describe('CommandPalette.vue — 三段分组渲染 (D1, L4-210 "初始空查询展示三段")', () => {
  it('含三段分组标题「跳转」「搜索」「操作」', () => {
    expect(SOURCE).toMatch(/跳转/)
    expect(SOURCE).toMatch(/搜索/)
    expect(SOURCE).toMatch(/操作/)
  })

  it('按 category 字段分组渲染（分组逻辑存在）', () => {
    // 应有按 category 分组的逻辑（grouped computed 或 v-for group）
    expect(SOURCE).toMatch(/category|grouped|groupBy|GROUPS/)
  })

  it('无匹配的分组整组隐藏（v-if 守卫分组）', () => {
    // 分组容器应有 v-if 守卫，空分组不渲染
    expect(SOURCE).toMatch(/v-if.*length|v-if.*\.length\s*>|filtered\.|group\.items/)
  })
})

describe('CommandPalette.vue — 跨分组键盘导航 (D1, L4-210 "跨分组跳转")', () => {
  it('filtered 为扁平列表（跨组导航的基础）', () => {
    expect(SOURCE).toMatch(/filtered/)
  })

  it('ArrowDown 增加 activeIndex', () => {
    expect(SOURCE).toMatch(/ArrowDown/)
    expect(SOURCE).toMatch(/activeIndex\.value\s*\+\s*1|activeIndex\.value\+\+|Math\.min/)
  })

  it('ArrowUp 减少 activeIndex', () => {
    expect(SOURCE).toMatch(/ArrowUp/)
    expect(SOURCE).toMatch(/activeIndex\.value\s*-\s*1|activeIndex\.value--|Math\.max/)
  })

  it('Enter 执行当前高亮项', () => {
    expect(SOURCE).toMatch(/Enter/)
    expect(SOURCE).toMatch(/execute\(|item\.action\(\)/)
  })

  it('Esc 关闭面板（保留 D8）', () => {
    expect(SOURCE).toMatch(/Escape/)
    expect(SOURCE).toMatch(/close\(\)/)
  })
})

describe('CommandPalette.vue — Tab 在输入框与列表间切换 (D1, L4-210 "Tab 切换")', () => {
  it('onKeydown 处理 Tab 键', () => {
    expect(SOURCE).toMatch(/Tab/)
  })

  it('Tab 切换焦点到列表（listFocused 或类似状态）', () => {
    expect(SOURCE).toMatch(/listFocused|focusIndex|tabIndex|focusMode/)
  })

  it('Shift+Tab 回到输入框', () => {
    expect(SOURCE).toMatch(/shiftKey/)
  })
})

describe('CommandPalette.vue — visible 双向绑定保留 (D8)', () => {
  it('props.visible 定义', () => {
    expect(SOURCE).toMatch(/defineProps.*visible|props:\s*\{[^}]*visible/s)
  })

  it('emit update:visible', () => {
    expect(SOURCE).toMatch(/update:visible/)
  })

  it('close 函数 emit update:visible false', () => {
    expect(SOURCE).toMatch(/function close|close\s*\(\)/)
    expect(SOURCE).toMatch(/update:visible.*false|emit\(['"]update:visible['"],\s*false\)/)
  })
})

describe('CommandPalette.vue — 过滤逻辑 (D1, L4-210 "跳转项可被关键词过滤")', () => {
  it('includes 子串匹配（Open Question Q1 初版）', () => {
    expect(SOURCE).toMatch(/\.includes\(/)
  })

  it('过滤 haystack 含 label + category + keywords', () => {
    expect(SOURCE).toMatch(/c\.label/)
    expect(SOURCE).toMatch(/c\.category/)
    expect(SOURCE).toMatch(/c\.keywords|\.keywords/)
  })
})
