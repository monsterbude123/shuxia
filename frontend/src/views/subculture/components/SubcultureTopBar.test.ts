/**
 * SubcultureTopBar.vue 源码级 smoke test (P8.3 — spec L4-211)
 *
 * 顶栏收敛为：工作区切换器 + 命令面板入口（⌘K）+ 单一主 CTA「导入新包」
 * SHALL NOT 显示双搜索框 / "+ 新建条目" / "从亚文化包提取"
 *
 * 关联 spec: subculture-master-detail-diff (L4-211) scenario "顶栏命令面板入口可见" / "单一主 CTA"
 * 关联决策: design.md D8（命令面板 inject）
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./SubcultureTopBar.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./SubcultureTopBar.vue'] as string

describe('SubcultureTopBar — 源码已加载 (P8.3, L4-211)', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

// ════════════════════════════════════════════════════════════════
// spec scenario "顶栏命令面板入口可见"
// ════════════════════════════════════════════════════════════════

describe('SubcultureTopBar — 命令面板入口 (L4-211)', () => {
  it('含命令面板入口按钮（放大镜图标 + ⌘K 提示）', () => {
    // spec: 顶栏 SHALL 显示命令面板入口按钮（含放大镜图标 + Cmd+K 提示文字）
    expect(SOURCE).toMatch(/Search|搜索/i)
    expect(SOURCE).toMatch(/⌘K|Cmd\+K|Ctrl\+K/)
  })

  it('点击命令面板入口调 inject(openCommandPalette) (D8)', () => {
    expect(SOURCE).toMatch(/inject\(['"]openCommandPalette['"]\)|openCommandPalette/)
  })

  it('SHALL NOT 显示独立"搜索包"输入框', () => {
    // spec: SHALL NOT 显示独立的"搜索包"与"搜索条目"输入框
    // 顶栏不应含 n-input 搜索框（搜索已收敛到命令面板）
    expect(SOURCE).not.toMatch(/搜索包|searchTerm|placeholder="搜索包/)
  })

  it('SHALL NOT 显示独立"搜索条目"输入框', () => {
    expect(SOURCE).not.toMatch(/搜索条目|entrySearchTerm|placeholder="搜索条目/)
  })
})

// ════════════════════════════════════════════════════════════════
// spec scenario "单一主 CTA"
// ════════════════════════════════════════════════════════════════

describe('SubcultureTopBar — 单一主 CTA (L4-211)', () => {
  it('含「导入新包」主 CTA 按钮（橙色 #F97316）', () => {
    // spec: 顶栏 SHALL 仅显示一个主 CTA 按钮「导入新包」（橙色 #F97316）
    expect(SOURCE).toMatch(/导入新包/)
    expect(SOURCE).toMatch(/#F97316|f97316/)
  })

  it('点击「导入新包」emit navigate-import 事件', () => {
    expect(SOURCE).toMatch(/navigate-import|navigateImport|router\.push\(['"]\/import['"]\)/)
  })

  it('SHALL NOT 显示"+ 新建条目"按钮（已收敛到命令面板/空态引导卡）', () => {
    // spec: SHALL NOT 显示"+ 新建条目" / "从亚文化包提取"等次级按钮
    expect(SOURCE).not.toMatch(/新建条目|openCreate/)
  })

  it('SHALL NOT 显示"从亚文化包提取"按钮', () => {
    expect(SOURCE).not.toMatch(/从亚文化包提取|openImportPack/)
  })
})

// ════════════════════════════════════════════════════════════════
// 工作区切换器 (spec scenario "顶栏全局导航剥离")
// ════════════════════════════════════════════════════════════════

describe('SubcultureTopBar — 工作区切换器 (L4-211)', () => {
  it('含工作区切换器（n-dropdown 或类似下拉）', () => {
    // spec: SHALL 收敛为顶栏「工作区切换器」下拉
    expect(SOURCE).toMatch(/工作区|workspace|n-dropdown/)
  })

  it('SHALL NOT 嵌入 ShuXia 全局侧栏（首页/创作流水线/工作台/亚文化包/设置）', () => {
    // spec: 全局 ShuXia 侧栏 SHALL NOT 出现在库主区
    // 顶栏组件本身不应硬编码全局侧栏（由 App.vue isSubcultureRoute 控制）
    expect(SOURCE).not.toMatch(/n-layout-sider/)
  })
})
