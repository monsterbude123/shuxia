/**
 * views/App.vue 源码级 smoke test (P2.2 收尾 + P2.3 — 全局命令面板守卫与注册)
 *
 * 项目当前未引入 @vue/test-utils（约束：不引入新依赖），
 * 沿用 SubcultureLibrary.test.ts / ImportView.test.ts 范式：
 * 通过 import.meta.glob('?raw') 读取 .vue 源码字符串，断言模板与脚本结构。
 *
 * 验证 (06-26-subculture-ux-redesign P2.2/P2.3)：
 *  - App.vue onMounted 注册全局命令项到 commandRegistryStore (D1)
 *  - App.vue onUnmounted 注销全局命令项 (D1)
 *  - onGlobalKeydown 含 input/textarea 守卫（spec L4-210 scenario "在 input/textarea 中按键不触发"）
 *  - 全局命令项含 home/novels/settings/import/world-builder/packages/pipeline + 写作视图 + toggle-theme
 *
 * 关联 spec: L4-210 scenario "在 input/textarea 中按键不触发" / "组件挂载位置" / "跨路由切换面板状态隔离"
 * 关联决策: design.md D1, D8
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./App.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./App.vue'] as string

describe('App.vue — 源码已加载', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

// ════════════════════════════════════════════════════════════════
// P2.3 input/textarea 守卫 (spec L4-210 scenario "在 input/textarea 中按键不触发", D8)
// ════════════════════════════════════════════════════════════════

describe('App.vue — P2.3 onGlobalKeydown input/textarea 守卫 (D8)', () => {
  it('onGlobalKeydown 函数存在', () => {
    expect(SOURCE).toMatch(/function onGlobalKeydown/)
  })

  it('识别 e.target.tagName（INPUT/TEXTAREA 守卫）', () => {
    expect(SOURCE).toMatch(/tagName/)
  })

  it('INPUT 标签触发 return（不唤起面板）', () => {
    expect(SOURCE).toMatch(/['"]INPUT['"]/)
  })

  it('TEXTAREA 标签触发 return（不唤起面板）', () => {
    expect(SOURCE).toMatch(/['"]TEXTAREA['"]/)
  })

  it('守卫逻辑位于 showCommandPalette 切换之前', () => {
    // 提取 onGlobalKeydown 函数体，断言 INPUT/TEXTAREA 守卫在 showCommandPalette 切换之前
    const fnMatch = SOURCE.match(/function onGlobalKeydown[\s\S]*?\n\}/)
    expect(fnMatch).toBeTruthy()
    if (fnMatch) {
      const body = fnMatch[0]
      const guardIdx = body.indexOf('TEXTAREA')
      const toggleIdx = body.indexOf('showCommandPalette.value')
      expect(guardIdx).toBeGreaterThan(-1)
      expect(toggleIdx).toBeGreaterThan(-1)
      expect(guardIdx).toBeLessThan(toggleIdx)
    }
  })
})

// ════════════════════════════════════════════════════════════════
// P2.2 收尾 — 全局命令注册 (D1, spec L4-210 scenario "组件挂载位置")
// ════════════════════════════════════════════════════════════════

describe('App.vue — P2.2 全局命令注册到 commandRegistryStore (D1)', () => {
  it('从 stores/commandRegistry 导入 useCommandRegistryStore', () => {
    expect(SOURCE).toMatch(/from\s+['"][^'"]*commandRegistry['"]/)
    expect(SOURCE).toMatch(/useCommandRegistryStore/)
  })

  it('onMounted 调用 registerGlobalCommands 注册全局命令', () => {
    expect(SOURCE).toMatch(/registerGlobalCommands/)
    // onMounted 函数体内调用 registerGlobalCommands
    const onMountedMatch = SOURCE.match(/onMounted\(\(\)\s*=>\s*\{([\s\S]*?)\}\)/)
    expect(onMountedMatch).toBeTruthy()
    if (onMountedMatch) {
      expect(onMountedMatch[1]).toMatch(/registerGlobalCommands\(\)/)
    }
  })

  it('onUnmounted 调用 unregisterGlobalCommands 注销全局命令', () => {
    expect(SOURCE).toMatch(/unregisterGlobalCommands/)
    const onUnmountedMatch = SOURCE.match(/onUnmounted\(\(\)\s*=>\s*\{([\s\S]*?)\}\)/)
    expect(onUnmountedMatch).toBeTruthy()
    if (onUnmountedMatch) {
      expect(onUnmountedMatch[1]).toMatch(/unregisterGlobalCommands\(\)/)
    }
  })

  it('registerGlobalCommands 调用 commandRegistryStore.register([...])', () => {
    expect(SOURCE).toMatch(/registerGlobalCommands[\s\S]*?commandRegistryStore\.register\(\[/)
  })

  it('unregisterGlobalCommands 调用 commandRegistryStore.unregister([...])', () => {
    expect(SOURCE).toMatch(/unregisterGlobalCommands[\s\S]*?commandRegistryStore\.unregister\(\[/)
  })
})

describe('App.vue — P2.2 全局命令项完整 (D1, spec L4-210 scenario "初始空查询展示三段")', () => {
  // 全局导航命令（「跳转」组）
  it('注册 home 命令（首页跳转）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]home['"]/)
  })

  it('注册 novels 命令（作品管理）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]novels['"]/)
  })

  it('注册 settings 命令（设置）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]settings['"]/)
  })

  it('注册 import 命令（导入）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]import['"]/)
  })

  it('注册 world-builder 命令（世界构建器）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]world-builder['"]/)
  })

  it('注册 packages 命令（包结构）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]packages['"]/)
  })

  it('注册 pipeline 命令（流水线）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]pipeline['"]/)
  })

  // 写作视图命令（needNovel=true，无 novelId 时由面板自动隐藏）
  it('注册写作视图命令（needNovel=true）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]overview['"]/)
    expect(SOURCE).toMatch(/id:\s*['"]volume['"]/)
    expect(SOURCE).toMatch(/id:\s*['"]chapter-plan['"]/)
    expect(SOURCE).toMatch(/id:\s*['"]chapter-write['"]/)
    expect(SOURCE).toMatch(/id:\s*['"]cast['"]/)
    expect(SOURCE).toMatch(/id:\s*['"]trails['"]/)
    expect(SOURCE).toMatch(/id:\s*['"]foreshadows['"]/)
    expect(SOURCE).toMatch(/id:\s*['"]audit['"]/)
  })

  // 全局操作命令（「操作」组）
  it('注册 toggle-theme 命令（切换主题）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]toggle-theme['"]/)
  })

  it('全局命令 category 为「跳转」或「操作」（spec L4-210 三段分组）', () => {
    expect(SOURCE).toMatch(/category:\s*['"]跳转['"]/)
    expect(SOURCE).toMatch(/category:\s*['"]操作['"]/)
  })

  it('写作视图命令含 needNovel: true 标记', () => {
    expect(SOURCE).toMatch(/needNovel:\s*true/)
  })
})

// ════════════════════════════════════════════════════════════════
// P8.4 isSubcultureRoute 独立布局判断 (D7, spec L4-211 scenario "顶栏全局导航剥离")
// 亚文化库路由走独立布局（不渲染 n-layout-sider），与 isWritingRoute 同级
// ════════════════════════════════════════════════════════════════

describe('App.vue — P8.4 isSubcultureRoute 独立布局 (D7, L4-211)', () => {
  it('isSubcultureRoute computed 存在', () => {
    expect(SOURCE).toMatch(/isSubcultureRoute/)
  })

  it('isSubcultureRoute 基于 route.path.startsWith 判断 /subculture-library', () => {
    expect(SOURCE).toMatch(/isSubcultureRoute\s*=\s*computed\(/)
    expect(SOURCE).toMatch(/route\.path\.startsWith\(['"]\/subculture-library['"]\)/)
  })

  it('独立布局 router-view v-if 含 isWritingRoute || isSubcultureRoute', () => {
    expect(SOURCE).toMatch(/v-if="isWritingRoute\s*\|\|\s*isSubcultureRoute"/)
  })

  it('SHALL NOT 仅以 isWritingRoute 作为独立布局唯一判断（P8 后亚文化库也走独立布局）', () => {
    // 独立布局的 v-if 必须包含 isSubcultureRoute，不能只有 isWritingRoute
    expect(SOURCE).not.toMatch(/v-if="isWritingRoute"\s+v-slot/)
  })
})
