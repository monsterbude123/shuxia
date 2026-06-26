/**
 * views/subculture/components/FilterChips.vue 源码级 smoke test (P3 — 顶部 chip 行)
 *
 * 项目约束：未引入 @vue/test-utils，沿用 import.meta.glob('?raw') 源码级断言范式。
 *
 * 覆盖 spec L4-213 scenario:
 *  - 默认渲染 chip 行（包组 + 类型组）
 *  - 包维度与类型维度视觉区分
 *  - 单选语义
 *  - 包与类型组合筛选
 *  - 类型 chip 配色一致（复用 TypeBadge / typeBadgeConfig）
 *  - chip 计数显示
 *  - 包列表加载
 *  - 包名过长截断
 *  - 反向跳转预筛选（来源文档清除 chip）
 *  - 窄屏换行
 *  - 包数量过多横向滚动
 *
 * 关联决策: design.md D3, D4, D5, D7
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./FilterChips.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./FilterChips.vue'] as string

describe('FilterChips — 源码已加载 (P3.1, L4-213)', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

// ════════════════════════════════════════════════════════════════
// P3.1 默认渲染 chip 行 — spec scenario "默认渲染 chip 行"
// ════════════════════════════════════════════════════════════════

describe('FilterChips — 默认渲染 chip 行 (spec "默认渲染 chip 行")', () => {
  it('渲染根容器 .filter-chips', () => {
    expect(SOURCE).toMatch(/class="filter-chips"|class=['"]filter-chips/)
  })

  it('渲染「包」组（含组标题"包"）', () => {
    expect(SOURCE).toMatch(/filter-chips__group--package|class=['"][^'"]*package[^'"]*['"]/)
  })

  it('渲染「类型」组（含组标题"类型"）', () => {
    expect(SOURCE).toMatch(/filter-chips__group--type|class=['"][^'"]*type[^'"]*['"]/)
  })

  it('「包」组含"全部" chip', () => {
    expect(SOURCE).toMatch(/全部/)
  })

  it('「类型」组含 5 类型 chip 文字（术语/梗/风格/参考/圈层）', () => {
    expect(SOURCE).toMatch(/术语/)
    expect(SOURCE).toMatch(/梗/)
    expect(SOURCE).toMatch(/风格/)
    expect(SOURCE).toMatch(/参考/)
    expect(SOURCE).toMatch(/圈层/)
  })

  it('渲染"手工" chip（包组，筛选 source_package_id=null）', () => {
    expect(SOURCE).toMatch(/手工/)
  })
})

// ════════════════════════════════════════════════════════════════
// P3.1 包维度与类型维度视觉区分 — spec scenario "包维度与类型维度视觉区分"
// ════════════════════════════════════════════════════════════════

describe('FilterChips — 包维度与类型维度视觉区分 (spec "包维度与类型维度视觉区分")', () => {
  it('「包」组使用中性灰色样式（filter-chip--neutral 或类似）', () => {
    expect(SOURCE).toMatch(/filter-chip--neutral|filter-chip--package|chip--neutral/)
  })

  it('「类型」组使用 TypeBadge / typeBadgeConfig 配色（复用 D5）', () => {
    // 期望导入 typeBadgeConfig 或 TypeBadge 组件
    expect(SOURCE).toMatch(/typeBadgeConfig|TypeBadge/)
  })

  it('两组之间有视觉分隔（分隔线或间距）', () => {
    // 期望有分隔 class（如 filter-chips__divider 或 group 间距）
    expect(SOURCE).toMatch(/filter-chips__divider|filter-chips__separator|filter-chips__group/)
  })

  it('每组前显示组标题（小字号灰色）', () => {
    expect(SOURCE).toMatch(/filter-chips__group-title|group-label|chip-group__title/)
  })
})

// ════════════════════════════════════════════════════════════════
// P3.1 单选语义 — spec scenario "单选语义" / "包与类型组合筛选"
// ════════════════════════════════════════════════════════════════

describe('FilterChips — 单选语义 (spec "单选语义" / "包与类型组合筛选")', () => {
  it('使用 useSubcultureLibrary store 的 setPackage / setType', () => {
    expect(SOURCE).toMatch(/useSubcultureLibrary/)
    expect(SOURCE).toMatch(/setPackage/)
    expect(SOURCE).toMatch(/setType/)
  })

  it('使用 selectedPackageId / selectedType 判定当前选中态', () => {
    expect(SOURCE).toMatch(/selectedPackageId/)
    expect(SOURCE).toMatch(/selectedType/)
  })

  it('点击 chip 触发 setPackage 或 setType（写回 URL，D3/D4）', () => {
    // @click 调用 setPackage / setType
    expect(SOURCE).toMatch(/@click.*setPackage|@click.*setType|onSelectPackage|onSelectType/)
  })

  it('点击「全部」chip 调 setPackage(null) / setType(null)', () => {
    // 全部 chip 应触发 setPackage(null) 清除筛选
    expect(SOURCE).toMatch(/setPackage\(null\)|onSelectPackage\(null\)/)
  })
})

// ════════════════════════════════════════════════════════════════
// P3.1 类型 chip 配色一致 — spec scenario "类型 chip 配色一致"
// ════════════════════════════════════════════════════════════════

describe('FilterChips — 类型 chip 配色一致 (spec "类型 chip 配色一致")', () => {
  it('类型 chip 选中态使用 TYPE_BADGE_CONFIG 配色', () => {
    // 期望引用 TYPE_BADGE_CONFIG 或通过 getBadgeConfig 获取配色
    expect(SOURCE).toMatch(/TYPE_BADGE_CONFIG|getBadgeConfig/)
  })

  it('类型 chip 选中态含图标 + 文字（色盲可达性）', () => {
    // 期望渲染 n-icon 或 TypeBadge
    expect(SOURCE).toMatch(/<n-icon|TypeBadge/)
  })

  it('未选中态使用中性灰色', () => {
    // 期望有未选中态样式（默认色 + 选中态配色）
    expect(SOURCE).toMatch(/filter-chip--active|filter-chip--selected|chip--active|isSelected/)
  })
})

// ════════════════════════════════════════════════════════════════
// P3.1 chip 计数显示 — spec scenario "chip 计数显示"
// ════════════════════════════════════════════════════════════════

describe('FilterChips — chip 计数显示 (spec "chip 计数显示")', () => {
  it('类型 chip 显示计数（如"术语 · 32"）', () => {
    // 期望渲染 count + 分隔符
    expect(SOURCE).toMatch(/count|计数|·/)
  })

  it('计数为 0 的 chip 灰色不可点击（disabled 态）', () => {
    // 期望有 disabled class 或 :disabled 绑定
    expect(SOURCE).toMatch(/filter-chip--disabled|chip--disabled|:disabled|isDisabled/)
  })

  it('SHALL NOT 隐藏计数为 0 的 chip（保持 5 类型结构完整）', () => {
    // 不应有 v-if 守卫隐藏 count===0 的 chip
    // 简单断言：5 类型文字都常驻渲染
    expect(SOURCE).toMatch(/术语/)
    expect(SOURCE).toMatch(/梗/)
    expect(SOURCE).toMatch(/风格/)
    expect(SOURCE).toMatch(/参考/)
    expect(SOURCE).toMatch(/圈层/)
  })
})

// ════════════════════════════════════════════════════════════════
// P3.1 包列表加载 — spec scenario "包列表加载"
// ════════════════════════════════════════════════════════════════

describe('FilterChips — 包列表加载 (spec "包列表加载")', () => {
  it('调用 listPackages API 获取包列表', () => {
    expect(SOURCE).toMatch(/listPackages|from ['"][^'"]*api\/packages['"]/)
  })

  it('包列表 onMounted 加载', () => {
    expect(SOURCE).toMatch(/onMounted/)
  })

  it('每个包渲染为一个 chip', () => {
    // 期望 v-for 遍历 packages
    expect(SOURCE).toMatch(/v-for.*pkg.*in.*packages|v-for.*p.*in.*packages/)
  })
})

// ════════════════════════════════════════════════════════════════
// P3.1 包名过长截断 — spec scenario "包名过长截断"
// ════════════════════════════════════════════════════════════════

describe('FilterChips — 包名过长截断 (spec "包名过长截断")', () => {
  it('chip 文字截断样式（text-overflow: ellipsis）', () => {
    expect(SOURCE).toMatch(/text-overflow:\s*ellipsis|ellipsis/)
  })

  it('chip 文字 max-width 限制（避免破坏布局）', () => {
    expect(SOURCE).toMatch(/max-width/)
  })

  it('鼠标悬浮显示完整包名 tooltip（n-tooltip 或 title 属性）', () => {
    expect(SOURCE).toMatch(/<n-tooltip|title=/)
  })
})

// ════════════════════════════════════════════════════════════════
// P3.2 来源文档清除 chip — spec scenario "反向跳转预筛选"
// ════════════════════════════════════════════════════════════════

describe('FilterChips — P3.2 来源文档清除 chip (spec "反向跳转预筛选")', () => {
  it('使用 sourceDocFileFilter 从 store 读取 ?source_doc_file', () => {
    expect(SOURCE).toMatch(/sourceDocFileFilter/)
  })

  it('当 sourceDocFileFilter 非空时渲染清除 chip', () => {
    // v-if 守卫
    expect(SOURCE).toMatch(/v-if.*sourceDocFileFilter|v-if="sourceDocFileFilter['"]?\.value/)
  })

  it('清除 chip 文案含"来源文档"文字', () => {
    expect(SOURCE).toMatch(/来源文档/)
  })

  it('清除 chip 含 × 关闭按钮', () => {
    expect(SOURCE).toMatch(/×|✕|X\d?|close/)
  })

  it('点击 × 调 setSourceDocFile(null)', () => {
    expect(SOURCE).toMatch(/setSourceDocFile\(null\)|setSourceDocFile\(\s*null\s*\)/)
  })

  it('清除 chip 独立于两组之外（顶部或单独区域）', () => {
    // 期望有独立的容器 class
    expect(SOURCE).toMatch(/filter-chips__source|source-chip|filter-chips__clear/)
  })
})

// ════════════════════════════════════════════════════════════════
// P3.3 chip 行响应式 — spec scenario "窄屏换行" / "包数量过多横向滚动"
// ════════════════════════════════════════════════════════════════

describe('FilterChips — P3.3 chip 行响应式 (spec "窄屏换行" / "包数量过多横向滚动")', () => {
  it('< 1024px 自动换行（flex-wrap: wrap）', () => {
    expect(SOURCE).toMatch(/flex-wrap:\s*wrap|@media[^}]*max-width:\s*1023px/)
  })

  it('≥ 1024px 包数量 > 10 时横向滚动（overflow-x: auto）', () => {
    expect(SOURCE).toMatch(/overflow-x:\s*auto|overflow-x:\s*scroll/)
  })

  it('「类型」组固定右侧不随「包」组滚动', () => {
    // 期望类型组有固定定位样式或 flex-shrink: 0
    expect(SOURCE).toMatch(/flex-shrink:\s*0|position:\s*sticky|margin-left:\s*auto/)
  })

  it('含横向滚动指示箭头（左右箭头）', () => {
    // 期望有箭头按钮或图标（ChevronLeft / ChevronRight）
    expect(SOURCE).toMatch(/ChevronLeft|ChevronRight|ArrowLeft|ArrowRight|scroll-arrow/)
  })
})
