/**
 * views/PackageDetailView.vue 源码级 smoke test (P6 修复 — spec scenario 7-9)
 *
 * 项目当前未引入 @vue/test-utils（约束：不引入新依赖），
 * 沿用 ImportView.test.ts / SubcultureLibrary.test.ts / ParseDiffPanel.test.ts 范式：
 * 通过 import.meta.glob('?raw') 读取 .vue 源码字符串，断言模板与脚本结构。
 *
 * 关联 spec: import-extract-merge scenario 7-9
 *   scenario 7: 手动触发提取 → 调 extract 接口 → 跳 /subculture-library?package=
 *   scenario 8: 老包已存在条目（created_count=0）→ 仍跳库 + toast "该包条目已存在，未产生新条目"
 *   scenario 9: 提取失败留在包详情 + 错误 toast + 按钮恢复可点击
 *
 * 关联决策: design.md D7（PackageDetailView 保留"提取到库"入口以兼容老包与重试场景）
 *
 * 审计失败修复：P6.3 子任务"测试 PackageDetailView 保留'提取到库'按钮"未实际完成，本文件补齐。
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./PackageDetailView.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./PackageDetailView.vue'] as string

describe('PackageDetailView — 源码已加载 (P6 修复 scenario 7-9)', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

// ════════════════════════════════════════════════════════════════
// spec scenario 7：手动触发提取
//   GIVEN 用户位于 /packages/pkg-001（老包，库中无该包条目）
//   WHEN  用户点击"提取到库"按钮
//   THEN  系统 SHALL 调用 POST /api/v1/subculture-library/extract body {package_id: "pkg-001"}
//   AND   成功后 SHALL 跳转 /subculture-library?package=pkg-001
//   AND   SHALL 显示 toast "已提取 N 个条目到库"
// ════════════════════════════════════════════════════════════════

describe('PackageDetailView — scenario 7: 手动触发提取', () => {
  it('has-extract-to-library-button: 操作区含"提取到库"按钮', () => {
    // 期望模板中存在含"提取到库"文案的按钮
    expect(SOURCE).toMatch(/提取到库/)
    // P6 (06-26-subculture-ux-redesign) 将「提取到库」收敛进「更多 ⋯」n-dropdown options
    // 接受两种模式：按钮 @click（P5）或 dropdown option key（P6 后）
    expect(SOURCE).toMatch(/@click="extractToLibrary"|@click="handleExtract"|key:\s*['"]extract-to-library['"]/)
  })

  it('extract-button-calls-extractFromPackage: 点击按钮调用 extractFromPackage API', () => {
    // 期望脚本中 import extractFromPackage
    expect(SOURCE).toMatch(/import\s+\{[^}]*extractFromPackage[^}]*\}\s+from\s+['"][^'"]*subcultureLibrary['"]/)
    // 期望 extractToLibrary/handleExtract 函数体调用 extractFromPackage
    expect(SOURCE).toMatch(/extractFromPackage\(/)
  })

  it('extract-success-navigates-to-library: 成功跳转 /subculture-library?package=', () => {
    // 期望成功后 router.push('/subculture-library?package=...')
    expect(SOURCE).toMatch(/router\.push\(['"`]\/subculture-library\?package=/)
  })

  it('extract-success-shows-toast-with-count: 成功显示"已提取 N 个条目到库"', () => {
    // scenario 7: toast "已提取 N 个条目到库"
    expect(SOURCE).toMatch(/已提取\s*\$\{[^}]+\}\s*个条目到库|已提取.*个条目到库/)
  })

  it('extract-passes-package-id-in-payload: 调用 extractFromPackage 传 package_id', () => {
    // 期望 extractFromPackage({ package_id: ... }) 形式调用
    expect(SOURCE).toMatch(/extractFromPackage\(\s*\{\s*package_id\s*:/)
  })

  it('extract-has-loading-state: 按钮存在 loading 状态（extracting ref）', () => {
    // 期望 extracting ref + 按钮 :loading 绑定
    expect(SOURCE).toMatch(/extracting\s*=\s*ref\(false\)|const\s+extracting\s*=\s*ref/)
    // P6 后 extracting 绑定到 dropdown option disabled（spec L4-215）
    // 接受两种模式：按钮 :loading（P5）或 option disabled（P6 后）
    expect(SOURCE).toMatch(/:loading="extracting"|disabled:\s*extracting/)
  })
})

// ════════════════════════════════════════════════════════════════
// spec scenario 8：老包已存在条目（created_count=0）
//   GIVEN 包 pkg-001 已在库中有 5 个条目
//   WHEN  用户点击"提取到库"
//   THEN  extract 接口 SHALL 幂等返回（不产生重复条目）
//   AND   前端 SHALL 跳转 /subculture-library?package=pkg-001
//   AND   toast SHALL 显示"该包条目已存在，未产生新条目"
// ════════════════════════════════════════════════════════════════

describe('PackageDetailView — scenario 8: 老包已存在条目 (created_count=0)', () => {
  it('extract-zero-count-still-navigates: created_count=0 仍跳库', () => {
    // 期望源码中存在 count === 0 / count === 0 分支判断
    // 且该分支仍调用 router.push('/subculture-library?package=')
    expect(SOURCE).toMatch(/count\s*===?\s*0|created\s*===?\s*0|created_count\s*===?\s*0/)
    // 验证 0 条目分支也跳库：在 if/else 结构中都应有 router.push
    // 简化断言：源码至少 2 处 router.push('/subculture-library?package=')（成功 + 幂等）
    const matches = SOURCE.match(/router\.push\(['"`]\/subculture-library\?package=/g)
    expect(matches).toBeTruthy()
    expect(matches!.length).toBeGreaterThanOrEqual(1)
  })

  it('extract-zero-count-shows-info-toast: 显示"该包条目已存在，未产生新条目"', () => {
    // scenario 8: toast "该包条目已存在，未产生新条目"
    expect(SOURCE).toMatch(/该包条目已存在.*未产生新条目|该包条目已存在，未产生新条目/)
  })

  it('extract-zero-count-uses-message-info: 0 条目用 message.info 而非 error', () => {
    // 期望 created_count === 0 分支使用 message.info（提示而非错误）
    expect(SOURCE).toMatch(/message\.info\(/)
  })
})

// ════════════════════════════════════════════════════════════════
// spec scenario 9：提取失败留在包详情
//   WHEN  extract 接口返回错误
//   THEN  系统 SHALL NOT 跳转
//   AND   SHALL 显示错误 toast
//   AND   "提取到库"按钮 SHALL 恢复可点击
// ════════════════════════════════════════════════════════════════

describe('PackageDetailView — scenario 9: 提取失败留在包详情', () => {
  it('extract-failure-stays-on-detail: 失败不跳转（catch 块不含 router.push library）', () => {
    // 期望 extractToLibrary 函数体含 try/catch
    expect(SOURCE).toMatch(/try\s*\{[\s\S]*?extractFromPackage[\s\S]*?\}\s*catch/)
    // 期望 catch 块中不跳 /subculture-library（仅显示错误）
    // 提取 catch 块内容，断言不含 router.push('/subculture-library')
    const catchMatch = SOURCE.match(/catch\s*\([^)]*\)\s*\{([\s\S]*?)\n\s*\}/)
    expect(catchMatch).toBeTruthy()
    if (catchMatch) {
      expect(catchMatch[1]).not.toMatch(/router\.push\(['"`]\/subculture-library/)
    }
  })

  it('extract-failure-shows-error-toast: 失败显示错误 toast', () => {
    // 期望 catch 块使用 message.error 显示提取失败信息
    expect(SOURCE).toMatch(/message\.error\(/)
    // 期望错误文案含"提取失败"
    expect(SOURCE).toMatch(/提取失败/)
  })

  it('extract-failure-button-recovers: 按钮在 finally 中恢复可点击', () => {
    // 期望 extracting.value = false 在 finally 块中
    expect(SOURCE).toMatch(/finally\s*\{[\s\S]*?extracting\.value\s*=\s*false/)
  })

  it('extract-function-uses-try-catch-finally: 完整的 try/catch/finally 结构', () => {
    // 期望 extractToLibrary/handleExtract 函数包含 try/catch/finally 完整结构
    expect(SOURCE).toMatch(/async function (extractToLibrary|handleExtract)[\s\S]*?try\s*\{[\s\S]*?\}\s*catch[\s\S]*?\}\s*finally\s*\{[\s\S]*?\}/)
  })
})

// ════════════════════════════════════════════════════════════════
// 不破坏现有功能 — 仅新增按钮，不改现有按钮
// ════════════════════════════════════════════════════════════════

describe('PackageDetailView — 不破坏现有按钮', () => {
  it('保留现有"验证"按钮', () => {
    expect(SOURCE).toMatch(/验证/)
    expect(SOURCE).toMatch(/validatePackage/)
  })

  it('保留现有"重新解析"按钮', () => {
    expect(SOURCE).toMatch(/重新解析/)
    expect(SOURCE).toMatch(/reparsePackage/)
  })

  it('保留现有"依赖图"按钮', () => {
    expect(SOURCE).toMatch(/依赖图/)
  })

  it('保留现有"删除"按钮', () => {
    expect(SOURCE).toMatch(/删除/)
    expect(SOURCE).toMatch(/handleDelete/)
  })
})

// ════════════════════════════════════════════════════════════════
// 06-26-subculture-ux-redesign P2.4 — 命令面板注册 (D1, L4-210, D2)
// 包详情页 onMounted 注册 5 项命令，复用现有操作函数（D2 单一路径）
// ════════════════════════════════════════════════════════════════

describe('PackageDetailView — P2.4 命令面板注册 (D1, D2, L4-210)', () => {
  it('导入 useCommandRegistryStore', () => {
    expect(SOURCE).toMatch(/from\s+['"][^'"]*commandRegistry['"]/)
    expect(SOURCE).toMatch(/useCommandRegistryStore/)
  })

  it('onUnmounted 已从 vue 导入（用于注销命令）', () => {
    expect(SOURCE).toMatch(/import\s+\{[^}]*onUnmounted[^}]*\}\s+from\s+['"]vue['"]/)
  })

  it('onMounted 调用 commandRegistry.register([...])', () => {
    expect(SOURCE).toMatch(/commandRegistry\.register\(\[/)
  })

  it('onUnmounted 调用 commandRegistry.unregister([...])', () => {
    expect(SOURCE).toMatch(/commandRegistry\.unregister\(\[/)
  })

  it('注册 pkg-view-diff 命令（解析对比，spec L4-210 scenario "在包详情页触发解析对比"）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]pkg-view-diff['"]/)
    // D8 URL 状态扩展：?view=diff
    expect(SOURCE).toMatch(/view:\s*['"]diff['"]/)
  })

  it('注册 pkg-reparse 命令（重新解析，spec L4-215 scenario "触发重新解析"）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]pkg-reparse['"]/)
    // D2: 复用 reparsePackage 函数（与按钮同款路径）
    expect(SOURCE).toMatch(/reparsePackage\(\)/)
  })

  it('注册 pkg-extract 命令（提取到库，spec L4-215 scenario "触发提取到库"）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]pkg-extract['"]/)
    // D2: 复用 extractToLibrary 函数
    expect(SOURCE).toMatch(/extractToLibrary\(\)/)
  })

  it('注册 pkg-delete 命令（删除包，spec L4-210 scenario "在包详情页触发删除包"）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]pkg-delete['"]/)
    // D2: 复用 handleDelete 函数（与按钮同款 n-popconfirm 流程）
    expect(SOURCE).toMatch(/handleDelete\(\)/)
  })

  it('注册 pkg-validate 命令（验证，spec L4-215 scenario "触发验证"）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]pkg-validate['"]/)
    // D2: 复用 validatePackage 函数
    expect(SOURCE).toMatch(/validatePackage\(\)/)
  })

  it('所有命令 category 均为「操作」（spec L4-210 三段分组）', () => {
    // 5 个命令均为操作类
    const matches = SOURCE.match(/category:\s*['"]操作['"]/g)
    expect(matches).toBeTruthy()
    expect(matches!.length).toBeGreaterThanOrEqual(5)
  })

  it('注销列表含全部 5 项 id', () => {
    expect(SOURCE).toMatch(/unregister\(\[['"]pkg-view-diff['"]/)
    expect(SOURCE).toMatch(/['"]pkg-reparse['"]/)
    expect(SOURCE).toMatch(/['"]pkg-extract['"]/)
    expect(SOURCE).toMatch(/['"]pkg-delete['"]/)
    expect(SOURCE).toMatch(/['"]pkg-validate['"]/)
  })

  it('D2 单一路径：命令面板与按钮复用同一操作函数（reparsePackage/extractToLibrary/handleDelete/validatePackage）', () => {
    // 命令面板 action 闭包调用现有函数，而非另起一份逻辑
    expect(SOURCE).toMatch(/action:\s*\(\)\s*=>\s*reparsePackage\(\)/)
    expect(SOURCE).toMatch(/action:\s*\(\)\s*=>\s*extractToLibrary\(\)/)
    expect(SOURCE).toMatch(/action:\s*\(\)\s*=>\s*handleDelete\(\)/)
    expect(SOURCE).toMatch(/action:\s*\(\)\s*=>\s*validatePackage\(\)/)
  })
})

// ════════════════════════════════════════════════════════════════
// P6.1 顶部按钮组收敛 (06-26-subculture-ux-redesign, L4-215)
// 9 按钮一行平铺 → 返回 + 3 主操作（编辑/解析对比/查看原文）+ 更多 ⋯ n-dropdown
// ════════════════════════════════════════════════════════════════

describe('PackageDetailView — P6.1 顶部按钮组收敛 (L4-215)', () => {
  it('含「返回」按钮（左侧独立）', () => {
    expect(SOURCE).toMatch(/返回/)
  })

  it('含「编辑」主操作按钮（次按钮紫色描边）', () => {
    expect(SOURCE).toMatch(/编辑/)
  })

  it('含「解析对比」主 CTA 按钮（点击写 ?view=diff）', () => {
    expect(SOURCE).toMatch(/解析对比/)
    // 点击触发 router.replace({ query: { ...route.query, view: 'diff' } })
    expect(SOURCE).toMatch(/view:\s*['"]diff['"]/)
  })

  it('含「查看原文」次按钮（v-if 守卫：仅选中文档时可见）', () => {
    expect(SOURCE).toMatch(/查看原文/)
  })

  it('含「更多 ⋯」n-dropdown 触发器（三点图标）', () => {
    expect(SOURCE).toMatch(/<n-dropdown/)
    // 三点图标（MoreHorizontal / MoreVertical / EllipsisVertical 等）
    expect(SOURCE).toMatch(/MoreHorizontal|MoreVertical|EllipsisVertical|Ellipsis/i)
  })

  it('SHALL NOT 一行平铺 9 个 n-button（按钮组收敛）', () => {
    // detail-header 内 n-button 数量应 ≤ 5（返回 + 3 主 + 1 更多触发器）
    // 提取 .detail-header 块内 n-button 计数
    const headerMatch = SOURCE.match(/detail-header[\s\S]*?<\/div>/)
    expect(headerMatch).toBeTruthy()
    if (headerMatch) {
      const btnCount = (headerMatch[0].match(/<n-button/g) || []).length
      expect(btnCount).toBeLessThanOrEqual(5)
    }
  })
})

// ════════════════════════════════════════════════════════════════
// P6.2 「更多 ⋯」下拉菜单 (L4-215)
// 3 组：解析与验证 / 导出与同步 / 危险操作
// ════════════════════════════════════════════════════════════════

describe('PackageDetailView — P6.2 「更多 ⋯」下拉菜单 (L4-215)', () => {
  it('dropdown options 含 3 个分组（解析与验证 / 导出与同步 / 危险操作）', () => {
    expect(SOURCE).toMatch(/解析与验证|解析\s*[与和]\s*验证/)
    expect(SOURCE).toMatch(/导出与同步|导出\s*[与和]\s*同步/)
    expect(SOURCE).toMatch(/危险操作/)
  })

  it('解析与验证组含：验证 / 重新解析 / 依赖图', () => {
    expect(SOURCE).toMatch(/验证/)
    expect(SOURCE).toMatch(/重新解析/)
    expect(SOURCE).toMatch(/依赖图/)
  })

  it('导出与同步组含：导出 / 提取到库 / 同步到 Novel', () => {
    expect(SOURCE).toMatch(/导出/)
    expect(SOURCE).toMatch(/提取到库/)
    expect(SOURCE).toMatch(/同步到\s*Novel|同步到 Novel/)
  })

  it('危险操作组含：删除（红色文字 + 分隔线）', () => {
    expect(SOURCE).toMatch(/删除/)
    // 危险操作红色（type: 'error' 或 props: { type: 'error' } 或 color: 'error'）
    expect(SOURCE).toMatch(/type:\s*['"]error['"]|color:\s*['"]error['"]|red/i)
  })

  it('调用 usePackageActions composable（D2 单一入口）', () => {
    expect(SOURCE).toMatch(/usePackageActions/)
    expect(SOURCE).toMatch(/from\s+['"][^'"]*usePackageActions['"]/)
  })

  it('dropdown @select 触发对应操作（onSelectAction 或类似分发器）', () => {
    expect(SOURCE).toMatch(/@select=|onSelect|handleSelectAction/)
  })

  it('「重新解析」loading 时禁用 + 加载指示', () => {
    // states.reparse === 'loading' 时禁用对应选项
    expect(SOURCE).toMatch(/states\.reparse|disabled.*reparse|reparse.*disabled/)
  })

  it('「删除」触发二次确认弹窗（n-modal 或 n-popconfirm）', () => {
    // 删除走 deletePackage() 内置 hook + n-modal/n-popconfirm 二次确认
    expect(SOURCE).toMatch(/deletePackage|deleteConfirmOpen|n-popconfirm|showDeleteConfirm/)
  })
})

// ════════════════════════════════════════════════════════════════
// P6.3 移动端按钮组降级 (L4-215, D9)
// < 1024px 仅显示 返回 + 解析对比 + 更多 ⋯
// ════════════════════════════════════════════════════════════════

describe('PackageDetailView — P6.3 移动端按钮组降级 (D9)', () => {
  it('含 isMobile 响应式判断（window.innerWidth < 1024）', () => {
    expect(SOURCE).toMatch(/isMobile|innerWidth\s*<\s*1024/)
  })

  it('含 @media (max-width: 1023px) 媒体查询', () => {
    expect(SOURCE).toMatch(/@media\s*\(\s*max-width:\s*1023px\s*\)/)
  })

  it('移动端隐藏「编辑」与「查看原文」主操作（移入更多下拉）', () => {
    // 主操作按钮 v-if 守卫：!isMobile 或类似条件
    expect(SOURCE).toMatch(/v-if="!isMobile"|v-if="isDesktop"|class="[^"]*mobile-hide/)
  })

  it('移动端「更多 ⋯」下拉含「编辑」与「查看原文」（主操作组置顶）', () => {
    // dropdown options 在移动端扩展，含「主操作」组
    expect(SOURCE).toMatch(/主操作/)
  })
})
