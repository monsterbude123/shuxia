/**
 * EmptyStateGuide.vue 源码级 smoke test (P7 — spec L4-214)
 *
 * 项目未引入 @vue/test-utils（约束：不引入新依赖），
 * 沿用 import.meta.glob('?raw') 范式读取 .vue 源码字符串断言。
 *
 * 关联 spec: subculture-actionable-empty-state (L4-214)
 *   - variant='unselected'：右栏未选中 → 三段（快速操作 / 最近导入 / 示例包）
 *   - variant='no-result'：中栏筛选/搜索无结果 → 主文案 + 筛选摘要 + 清除/导入
 *   - variant='empty-library'：库全空 → 欢迎文案 + 分步引导 + 主 CTA
 *
 * 关联决策: design.md D5（图标）/ D8（命令面板 inject）
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./EmptyStateGuide.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./EmptyStateGuide.vue'] as string

describe('EmptyStateGuide — 源码已加载 (P7, L4-214)', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

// ════════════════════════════════════════════════════════════════
// Props 契约
// ════════════════════════════════════════════════════════════════

describe('EmptyStateGuide — Props 契约 (L4-214)', () => {
  it('defineProps 含 variant（3 种值）', () => {
    expect(SOURCE).toMatch(/variant/)
    expect(SOURCE).toMatch(/unselected/)
    expect(SOURCE).toMatch(/no-result/)
    expect(SOURCE).toMatch(/empty-library/)
  })

  it('defineProps 含 filterSummary（可选筛选摘要）', () => {
    expect(SOURCE).toMatch(/filterSummary/)
  })
})

// ════════════════════════════════════════════════════════════════
// variant='unselected' — 右栏未选中态引导卡
// spec scenario "未选中条目显示引导卡" / "快速操作段" / "最近导入段" / "示例包段"
// ════════════════════════════════════════════════════════════════

describe('EmptyStateGuide — variant=unselected 三段引导 (L4-214)', () => {
  it('含「快速操作」段标题', () => {
    expect(SOURCE).toMatch(/快速操作/)
  })

  it('含「最近导入」段标题', () => {
    expect(SOURCE).toMatch(/最近导入/)
  })

  it('含「示例包」段标题（v-if 守卫，无示例则隐藏）', () => {
    expect(SOURCE).toMatch(/示例包/)
    // spec scenario "示例包段"：若无内置示例包 SHALL 隐藏该段（不留空白）
    expect(SOURCE).toMatch(/v-if.*example|v-if.*samples|v-if.*hasExample/i)
  })

  it('快速操作含「导入新包」主 CTA（橙色）', () => {
    expect(SOURCE).toMatch(/导入新包/)
  })

  it('快速操作含「新建条目」次按钮', () => {
    expect(SOURCE).toMatch(/新建条目/)
  })

  it('快速操作含「打开命令面板 ⌘K」次按钮', () => {
    expect(SOURCE).toMatch(/命令面板|⌘K|Cmd\+K|Ctrl\+K/)
  })

  it('SHALL NOT 含纯文字"未选择条目"（spec 明确禁止）', () => {
    // spec scenario "未选中条目显示引导卡"：SHALL NOT 显示纯文字"未选择条目"
    expect(SOURCE).not.toMatch(/未选择条目/)
  })
})

// ════════════════════════════════════════════════════════════════
// variant='no-result' — 筛选/搜索无结果引导
// spec scenario "筛选无结果" / "搜索关键词无结果"
// ════════════════════════════════════════════════════════════════

describe('EmptyStateGuide — variant=no-result (L4-214)', () => {
  it('含"当前筛选无匹配条目"或"未找到"主文案', () => {
    // spec scenario "筛选无结果" / "搜索关键词无结果"
    expect(SOURCE).toMatch(/当前筛选无匹配|未找到|无匹配/)
  })

  it('含「清除筛选」/「清除搜索」按钮', () => {
    expect(SOURCE).toMatch(/清除筛选|清除搜索/)
  })

  it('含「导入新包」次按钮', () => {
    expect(SOURCE).toMatch(/导入新包/)
  })

  it('显示筛选摘要（filterSummary 渲染）', () => {
    // spec scenario "筛选无结果"：SHALL 显示当前筛选条件摘要
    expect(SOURCE).toMatch(/filterSummary|filter-summary|filter_summary/)
  })
})

// ════════════════════════════════════════════════════════════════
// variant='empty-library' — 库全空引导
// spec scenario "首次使用空库" / "空库引导卡操作"
// ════════════════════════════════════════════════════════════════

describe('EmptyStateGuide — variant=empty-library (L4-214)', () => {
  it('含欢迎文案"欢迎使用亚文化库"', () => {
    // spec scenario "首次使用空库"：SHALL 显示欢迎文案
    expect(SOURCE).toMatch(/欢迎使用亚文化库/)
  })

  it('含分步引导 1.导入 2.提取 3.对比', () => {
    // spec scenario "首次使用空库"：SHALL 提供分步引导
    expect(SOURCE).toMatch(/导入/)
    expect(SOURCE).toMatch(/提取/)
    expect(SOURCE).toMatch(/对比/)
  })

  it('含主 CTA「导入新包」（橙色大按钮）', () => {
    expect(SOURCE).toMatch(/导入新包/)
  })
})

// ════════════════════════════════════════════════════════════════
// 命令面板联动 (D8)
// spec scenario "从引导卡唤起命令面板" / "引导卡提示快捷键"
// ════════════════════════════════════════════════════════════════

describe('EmptyStateGuide — 命令面板联动 (D8, L4-214)', () => {
  it("使用 inject('openCommandPalette') 唤起命令面板", () => {
    // spec scenario "从引导卡唤起命令面板"：SHALL 唤起命令面板
    expect(SOURCE).toMatch(/inject\(['"]openCommandPalette['"]\)|openCommandPalette/)
  })

  it('按钮文字含 ⌘K 或 Ctrl+K 提示', () => {
    // spec scenario "引导卡提示快捷键"
    expect(SOURCE).toMatch(/⌘K|Cmd\+K|Ctrl\+K/)
  })
})

// ════════════════════════════════════════════════════════════════
// 视觉规范 (spec scenario "视觉风格" / "引导卡响应式")
// ════════════════════════════════════════════════════════════════

describe('EmptyStateGuide — 视觉规范 (L4-214)', () => {
  it('浅紫背景 #FAF5FF 或白底紫描边', () => {
    // spec scenario "视觉风格"：SHALL 使用浅紫背景 #FAF5FF 或白色 + 紫色描边
    expect(SOURCE).toMatch(/#FAF5FF|faf5ff|7C3AED|7c3aed|--shuxia-accent/)
  })

  it('主文案大字号（≥ 18px）+ 加粗', () => {
    // spec scenario "视觉风格"：主文案 SHALL 使用大字号（≥ 18px）+ 加粗
    expect(SOURCE).toMatch(/font-size:\s*1[8-9]px|font-size:\s*2\dpx|font-size:\s*1\.1\drem|font-weight:\s*(bold|600|700)/)
  })

  it('主 CTA 使用橙色 #F97316 或紫色 #7C3AED', () => {
    // spec scenario "视觉风格"：操作按钮 SHALL 使用紫色 #7C3AED 或橙色 #F97316
    expect(SOURCE).toMatch(/#F97316|f97316|#7C3AED|7c3aed/)
  })

  it('SHALL NOT 使用大型插画或 emoji 占位（Data-Dense 风格）', () => {
    // spec scenario "视觉风格"：SHALL NOT 使用大型插画或 emoji 占位
    // 仅允许小尺寸 SVG 图标（lucide-vue-next）
    expect(SOURCE).toMatch(/lucide-vue-next/)
  })

  it('含 @media (max-width: 1023px) 响应式媒体查询', () => {
    // spec scenario "引导卡响应式"：< 1024px 垂直堆叠 + 按钮全宽
    expect(SOURCE).toMatch(/@media\s*\(\s*max-width:\s*1023px\s*\)/)
  })

  it('窄屏按钮全宽（width: 100% 或 flex: 1）', () => {
    expect(SOURCE).toMatch(/width:\s*100%|flex:\s*1/)
  })
})

// ════════════════════════════════════════════════════════════════
// Emits 契约
// ════════════════════════════════════════════════════════════════

describe('EmptyStateGuide — Emits 契约 (L4-214)', () => {
  it('defineEmits 含 navigate-import（跳转导入页）', () => {
    expect(SOURCE).toMatch(/navigate-import|navigateImport/)
  })

  it('defineEmits 含 clear-filter（清除筛选）', () => {
    expect(SOURCE).toMatch(/clear-filter|clearFilter/)
  })

  it('defineEmits 含 new-entry（新建条目）', () => {
    expect(SOURCE).toMatch(/new-entry|newEntry/)
  })
})

// ════════════════════════════════════════════════════════════════
// 最近导入段数据来源 (spec scenario "最近导入段")
// ════════════════════════════════════════════════════════════════

describe('EmptyStateGuide — 最近导入数据来源 (L4-214)', () => {
  it('复用现有包列表 API（listPackages 或 /packages 端点，不新增）', () => {
    // spec scenario "最近导入段"：数据来源 SHALL 复用现有包列表 API，SHALL NOT 新增端点
    // 项目现有 listPackages() 调 GET /packages（api/packages.ts）
    expect(SOURCE).toMatch(/listPackages|\/packages|subculture\/packages/)
  })

  it('按 created_at 倒序取前 3', () => {
    // spec scenario "最近导入段"：按 created_at 倒序取前 3
    expect(SOURCE).toMatch(/created_at|createdAt|sort.*desc|slice\(0,\s*3\)|\.slice\(0,\s*3\)/)
  })

  it('7 天内无导入记录显示提示文案', () => {
    // spec scenario "最近导入段"：若 7 天内无导入记录，SHALL 显示提示
    expect(SOURCE).toMatch(/暂无最近导入|无最近导入|暂无导入/)
  })
})
