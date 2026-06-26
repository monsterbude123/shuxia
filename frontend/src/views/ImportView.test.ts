/**
 * views/ImportView.vue 源码级 smoke test (P6 — D7 导入合并串行流程)
 *
 * 项目当前未引入 @vue/test-utils（约束：不引入新依赖），
 * 沿用 SubcultureLibrary.test.ts / ParseDiffPanel.test.ts 范式：
 * 通过 import.meta.glob('?raw') 读取 .vue 源码字符串，断言模板与脚本结构。
 *
 * 关联 spec: import-extract-merge scenario 1-9
 * 关联决策: design.md D7（前端串行：import → extract → router.push）
 *
 * D7 决策：移除 setTimeout 跳包详情，改为
 *   import 成功 → POST /api/v1/subculture-library/extract → router.push('/subculture-library?package=' + pkgId)
 * 失败回退到 /packages/{id}（scenario 4）
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./ImportView.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./ImportView.vue'] as string

describe('ImportView — 源码已加载 (P6 D7)', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

// ════════════════════════════════════════════════════════════════
// 循环 1：P6.1 串行流程 (spec scenario 1-3)
// scenario 1: ZIP 导入成功后自动调 extract
// scenario 2: extract 成功后跳转 /subculture-library?package={pkgId}
// scenario 3: 跳转后库自动选中该包（由 SubcultureLibrary 通过 ?package= query 处理）
// ════════════════════════════════════════════════════════════════

describe('ImportView — P6.1 串行流程 import → extract → 跳库 (scenario 1-3)', () => {
  it('calls-extract-after-import-success: doImport 成功后调用 extract 接口', () => {
    // 期望源码中存在调用 extract 的逻辑：extractFromPackage 或 api.post 含 extract 路径
    expect(SOURCE).toMatch(/extractFromPackage|api\.post\(['"`].*extract['"`]|\/v1\/subculture-library\/extract/)
  })

  it('doImport 中移除 setTimeout 跳包详情逻辑', () => {
    // D7 决策：移除 setTimeout(() => router.push('/packages/'), 1000)
    // 源码中不应再出现 setTimeout 包裹的 router.push('/packages/')
    expect(SOURCE).not.toMatch(/setTimeout\([^)]*router\.push\(['"`]\/packages\//)
  })

  it('doFolderImport 中移除 setTimeout 跳包详情逻辑', () => {
    // 文件夹导入走相同流程（scenario 2），同样不应有 setTimeout 跳 /packages/
    expect(SOURCE).not.toMatch(/setTimeout\([^)]*router\.push\(['"`]\/packages\//)
  })

  it('navigates-to-library-after-extract-success: extract 成功后跳转 /subculture-library', () => {
    // 期望 router.push 跳转到 /subculture-library（带 query）
    expect(SOURCE).toMatch(/router\.push\(['"`]\/subculture-library/)
  })

  it('passes-package-id-in-query-string: URL query 含 package=pkgId', () => {
    // 期望跳转 URL 含 ?package= 查询参数（模板字符串或字符串拼接）
    expect(SOURCE).toMatch(/\/subculture-library\?package=/)
  })

  it('使用 async/await 串行调用 extract', () => {
    // doImport 函数体应包含 await extract 调用
    expect(SOURCE).toMatch(/await\s+(extractFromPackage|api\.post\([^)]*extract)/)
  })

  it('import 成功后 toast 显示"导入成功，已提取 N 个条目"', () => {
    // scenario 1 要求：toast "导入成功，已提取 N 个条目"
    expect(SOURCE).toMatch(/导入成功.*已提取/)
  })

  it('extract 返回 0 条时 toast 显示"库中已有该包的条目" (scenario 5)', () => {
    // scenario 5: created_count=0 → 仍跳库 + toast "导入成功，库中已有该包的条目"
    expect(SOURCE).toMatch(/库中已有该包的条目/)
  })

  it('doFolderImport 也调用 extract 接口（scenario 2 文件夹导入走相同流程）', () => {
    // doFolderImport 函数体应包含 extract 调用
    expect(SOURCE).toMatch(/doFolderImport[\s\S]*?extractFromPackage|doFolderImport[\s\S]*?api\.post\([^)]*extract/)
  })

  it('doFolderImport 也跳转 /subculture-library（与 ZIP 一致）', () => {
    // 期望 doFolderImport 函数体包含 router.push('/subculture-library?package=')
    expect(SOURCE).toMatch(/doFolderImport[\s\S]*?router\.push\(['"`]\/subculture-library/)
  })
})

// ════════════════════════════════════════════════════════════════
// 循环 2：P6.2 失败回退 + 错误提示 (spec scenario 4-6)
// scenario 4: extract 失败 → 跳 /packages/{id} + toast 警告
// scenario 5: extract 返回 0 → 仍跳库（已在 P6.1 测试）
// scenario 6: 网络错误 → 错误提示 + 重试按钮
// ════════════════════════════════════════════════════════════════

describe('ImportView — P6.2 失败回退 + 错误提示 (scenario 4-6)', () => {
  it('stays-on-import-when-import-fails: import 失败时不调 extract', () => {
    // scenario 3: import 失败 → 不调 extract，不跳转
    // 期望 doImport 的 catch 块不包含 extract 调用（错误处理只设置 importResult）
    // 检测：extract 调用在 try 块中且在 import 成功之后
    expect(SOURCE).toMatch(/try\s*\{[\s\S]*?api\.post\(['"`]\/packages\/import\/zip['"`][\s\S]*?extract/)
  })

  it('shows-error-message-on-extract-failure: extract 失败显示错误 toast', () => {
    // scenario 4: extract 失败 → toast "导入成功但提取失败，可手动在包详情页触发"
    expect(SOURCE).toMatch(/导入成功但提取失败|可手动在包详情页触发/)
  })

  it('stays-on-import-when-extract-fails: extract 失败回退到包详情 (scenario 4)', () => {
    // scenario 4: extract 失败 → 跳 /packages/{id}（不跳 /subculture-library）
    // 期望 catch 块中 router.push('/packages/')
    expect(SOURCE).toMatch(/catch[\s\S]*?router\.push\(['"`]\/packages\//)
  })

  it('extract 失败不跳转 /subculture-library', () => {
    // 验证：catch 块中不包含 /subculture-library 跳转
    // 通过反向断言：catch 块中只跳 /packages/
    const catchMatch = SOURCE.match(/catch\s*\([^)]*\)\s*\{([\s\S]*?)\}/)
    expect(catchMatch).toBeTruthy()
    if (catchMatch) {
      // catch 块中不应跳 /subculture-library
      expect(catchMatch[1]).not.toMatch(/router\.push\(['"`]\/subculture-library/)
    }
  })

  it('import 失败保留现有 n-collapse 错误详情 (scenario 3)', () => {
    // 现有 n-collapse 错误列表应保留
    expect(SOURCE).toMatch(/<n-collapse/)
    expect(SOURCE).toMatch(/getApiErrorDetails/)
  })

  it('shows-retry-button-on-failure: 失败时显示重试按钮 (scenario 6)', () => {
    // scenario 6: 网络错误 → 错误提示 + 重试按钮
    expect(SOURCE).toMatch(/重试|retry/i)
  })

  it('extract 调用使用 try/catch 包裹', () => {
    // 期望 extract 调用周围有 try/catch 包裹
    expect(SOURCE).toMatch(/try\s*\{[\s\S]*?extract[\s\S]*?\}\s*catch/)
  })

  it('使用 useMessage 或 useToast 显示提示', () => {
    // 期望使用 naive-ui 的 useMessage 或项目 useToast
    expect(SOURCE).toMatch(/useMessage|useToast/)
  })

  it('importing loading 状态覆盖整个串行流程（extract 期间也 loading）', () => {
    // 期望 importing.value = true 在 try 之前，false 在 finally
    expect(SOURCE).toMatch(/importing\.value\s*=\s*true/)
    expect(SOURCE).toMatch(/finally\s*\{[\s\S]*?importing\.value\s*=\s*false/)
  })
})

// ════════════════════════════════════════════════════════════════
// 循环 3：P6.3 E2E 集成测试 (spec scenario 7-9)
// scenario 7: 完整路径 import → extract → 库显示
// scenario 8: 库接收 ?package= query 并自动选中
// scenario 9: 空包/无文档包的边界态
// ════════════════════════════════════════════════════════════════

describe('ImportView — P6.3 E2E 完整路径集成 (scenario 7-9)', () => {
  it('e2e_full_flow_import_extract_navigate: import → extract → 跳库 完整链路', () => {
    // 1. import 成功 → 2. 调 extract → 3. 跳 /subculture-library?package=
    // 链路断言：doImport 函数体依次包含 api.post('/packages/import/zip') → extract → router.push('/subculture-library')
    expect(SOURCE).toMatch(/api\.post\(['"`]\/packages\/import\/zip['"`]/)
    expect(SOURCE).toMatch(/extractFromPackage|api\.post\(['"`].*extract['"`]/)
    expect(SOURCE).toMatch(/router\.push\(['"`]\/subculture-library\?package=/)
  })

  it('e2e_library_receives_package_query: 跳转 URL 包含 package query 参数', () => {
    // 验证 URL 模板字符串包含 ?package=${pkgId} 或字符串拼接
    expect(SOURCE).toMatch(/\/subculture-library\?package=\$\{|\/subculture-library\?package='\s*\+\s*pkgId|\/subculture-library\?package=/)
  })

  it('e2e_extract_failure_shows_error_no_navigation: extract 失败时不跳库', () => {
    // 失败回退路径：catch → router.push('/packages/')
    expect(SOURCE).toMatch(/catch[\s\S]*?router\.push\(['"`]\/packages\//)
  })

  it('e2e_import_failure_no_extract_no_navigation: import 失败不调 extract 不跳转', () => {
    // doImport 的 try 块中：api.post('/packages/import/zip') 成功后才调 extract
    // 失败时进入 catch，不调 extract
    // 提取 doImport 函数体，验证其 outer catch（含 lastFailedAction 标记）不含 extract 调用
    // 注：core.autocrlf=true 下 Windows 工作树为 CRLF，regex 需兼容 \r?\n
    const doImportMatch = SOURCE.match(/async function doImport\(\)\s*\{([\s\S]*?)\r?\n\}\r?\n/)
    expect(doImportMatch).toBeTruthy()
    if (doImportMatch) {
      const doImportBody = doImportMatch[1]
      // outer catch 块（import 失败）以 lastFailedAction 为标记，验证其不含 extract
      const outerCatchMatch = doImportBody.match(/catch\s*\([^)]*\)\s*\{([\s\S]*?)\}\s*finally/)
      expect(outerCatchMatch).toBeTruthy()
      if (outerCatchMatch) {
        expect(outerCatchMatch[1]).not.toMatch(/extractFromPackage|api\.post\(['"`].*extract['"`]/)
      }
    }
  })

  it('e2e_loading_state_covers_full_flow: loading 状态覆盖整个串行流程', () => {
    // importing.value = true 在 try 之前
    // extracting 期间 importing 仍为 true（或单独 extracting 状态）
    // importing.value = false 在 finally
    expect(SOURCE).toMatch(/importing\.value\s*=\s*true/)
    expect(SOURCE).toMatch(/finally[\s\S]*?importing\.value\s*=\s*false/)
  })

  it('e2e_toast_messages_complete: 三种 toast 文案齐全', () => {
    // 成功：导入成功，已提取 N 个条目
    // 幂等：库中已有该包的条目
    // 失败：导入成功但提取失败
    expect(SOURCE).toMatch(/导入成功.*已提取/)
    expect(SOURCE).toMatch(/库中已有该包的条目/)
    expect(SOURCE).toMatch(/导入成功但提取失败|可手动在包详情页触发/)
  })

  it('e2e_zip_and_folder_share_flow: ZIP 与文件夹导入共享串行流程', () => {
    // doImport 和 doFolderImport 都应包含 extract 调用 + 跳库逻辑
    expect(SOURCE).toMatch(/doImport[\s\S]*?extract/)
    expect(SOURCE).toMatch(/doFolderImport[\s\S]*?extract/)
    expect(SOURCE).toMatch(/doImport[\s\S]*?router\.push\(['"`]\/subculture-library/)
    expect(SOURCE).toMatch(/doFolderImport[\s\S]*?router\.push\(['"`]\/subculture-library/)
  })
})

// ════════════════════════════════════════════════════════════════
// 06-26-subculture-ux-redesign P2.4 — 命令面板注册 (D1, L4-210)
// 导入页 onMounted 注册 1 项命令（选择文件导入），onUnmounted 注销
// D7 串行流程契约保留：命令仅触发文件选择，不自动调 extract
// ════════════════════════════════════════════════════════════════

describe('ImportView — P2.4 命令面板注册 (D1, D7, L4-210)', () => {
  it('导入 useCommandRegistryStore', () => {
    expect(SOURCE).toMatch(/from\s+['"][^'"]*commandRegistry['"]/)
    expect(SOURCE).toMatch(/useCommandRegistryStore/)
  })

  it('onMounted/onUnmounted 已从 vue 导入', () => {
    expect(SOURCE).toMatch(/import\s+\{[^}]*onMounted[^}]*\}\s+from\s+['"]vue['"]/)
    expect(SOURCE).toMatch(/import\s+\{[^}]*onUnmounted[^}]*\}\s+from\s+['"]vue['"]/)
  })

  it('onMounted 调用 commandRegistry.register([...])', () => {
    expect(SOURCE).toMatch(/commandRegistry\.register\(\[/)
  })

  it('onUnmounted 调用 commandRegistry.unregister([...])', () => {
    expect(SOURCE).toMatch(/commandRegistry\.unregister\(\[/)
  })

  it('注册 import-select-file 命令（选择文件导入，spec L4-210 "操作"组）', () => {
    expect(SOURCE).toMatch(/id:\s*['"]import-select-file['"]/)
    expect(SOURCE).toMatch(/category:\s*['"]操作['"]/)
  })

  it('D7 契约保留：命令 action 仅触发文件选择，不调 extract', () => {
    // 提取 import-select-file 命令的 action 函数体，断言不含 extractFromPackage / api.post extract
    const cmdMatch = SOURCE.match(/id:\s*['"]import-select-file['"][\s\S]*?action:\s*\(\)\s*=>\s*\{([\s\S]*?)\},/)
    expect(cmdMatch).toBeTruthy()
    if (cmdMatch) {
      expect(cmdMatch[1]).not.toMatch(/extractFromPackage|api\.post\(['"`].*extract['"`]/)
    }
  })

  it('注销列表含 import-select-file id', () => {
    expect(SOURCE).toMatch(/unregister\(\[['"]import-select-file['"]\]\)/)
  })
})
