/**
 * ParseDiffPanel.vue 源码级 smoke test (D5 — 可复用解析对比面板)
 *
 * 项目当前未引入 @vue/test-utils（约束：不引入新依赖），
 * 沿用 SubcultureLibrary.test.ts 范式：通过 import.meta.glob('?raw')
 * 读取 .vue 源码字符串，断言模板结构、Props/Emits 契约、空态占位。
 *
 * 关联 spec: parse-diff-view scenario 1-7
 * 关联决策: design.md D5
 */
import { describe, it, expect } from 'vitest'

const sources = import.meta.glob('./ParseDiffPanel.vue', {
  query: '?raw',
  import: 'default',
  eager: true,
})
const SOURCE = sources['./ParseDiffPanel.vue'] as string

describe('ParseDiffPanel — 源码已加载 (D5)', () => {
  it('源码非空', () => {
    expect(SOURCE).toBeTruthy()
    expect(SOURCE.length).toBeGreaterThan(0)
  })
})

describe('ParseDiffPanel — 左右分栏布局 (spec scenario 1)', () => {
  it('使用 grid-template-columns 6fr 6fr 左右分栏 (P5.1 D6/D7 split-view)', () => {
    // P5.1 (06-26-subculture-ux-redesign): 明确 split-view 语义 6fr 6fr
    expect(SOURCE).toMatch(/grid-template-columns:\s*6fr\s+6fr/)
  })

  it('左侧标题为"原文 (Raw Markdown)"', () => {
    expect(SOURCE).toContain('原文 (Raw Markdown)')
  })

  it('右侧标题为"解析后字段"', () => {
    expect(SOURCE).toContain('解析后字段')
  })
})

// ════════════════════════════════════════════════════════════════
// P5.1 (06-26-subculture-ux-redesign) split-view + 窄屏回退 (D6)
// spec L4-211 scenario "选中条目渲染 split-view" / "split-view 窄屏回退"
// ════════════════════════════════════════════════════════════════

describe('ParseDiffPanel — P5.1 split-view 6fr/6fr (D6/D7)', () => {
  it('.parse-diff-panel__grid 明确 grid-template-columns: 6fr 6fr', () => {
    expect(SOURCE).toMatch(/\.parse-diff-panel__grid[\s\S]*?grid-template-columns:\s*6fr\s+6fr/)
  })

  it('.parse-diff-panel__grid 含 gap: 12px', () => {
    expect(SOURCE).toMatch(/\.parse-diff-panel__grid[\s\S]*?gap:\s*12px/)
  })

  it('.parse-diff-panel__grid 含 height: 100%', () => {
    expect(SOURCE).toMatch(/\.parse-diff-panel__grid[\s\S]*?height:\s*100%/)
  })

  it('含 @media (max-width: 1023px) 窄屏回退媒体查询', () => {
    expect(SOURCE).toMatch(/@media\s*\(\s*max-width:\s*1023px\s*\)/)
  })

  it('窄屏回退为 grid-template-columns: 1fr（单列上下堆叠）', () => {
    expect(SOURCE).toMatch(/@media\s*\(\s*max-width:\s*1023px\s*\)[\s\S]*?grid-template-columns:\s*1fr/)
  })

  it('窄屏回退含 grid-template-rows: 1fr 1fr（上下两行）', () => {
    expect(SOURCE).toMatch(/@media\s*\(\s*max-width:\s*1023px\s*\)[\s\S]*?grid-template-rows:\s*1fr\s+1fr/)
  })

  it('中间分隔条视觉强化（1px 紫色边框）', () => {
    // 期望 .parse-diff-panel__col 含 1px border + 紫色 (7c3aed 或 var(--shuxia-accent))
    expect(SOURCE).toMatch(/border[^;]*7c3aed|border[^;]*var\(--shuxia-accent/)
  })
})

describe('ParseDiffPanel — Props 契约 (D5)', () => {
  it('defineProps 含 entryId', () => {
    expect(SOURCE).toMatch(/entryId/)
  })

  it('defineProps 含 sourceFile', () => {
    expect(SOURCE).toMatch(/sourceFile/)
  })

  it('defineProps 含 parsedContent', () => {
    expect(SOURCE).toMatch(/parsedContent/)
  })

  it('defineProps 含 rawContent（原文 markdown）', () => {
    expect(SOURCE).toMatch(/rawContent/)
  })

  it('定义 ParsedContent interface（title/category/description/load_triggers）', () => {
    expect(SOURCE).toMatch(/interface\s+ParsedContent/)
    expect(SOURCE).toMatch(/title/)
    expect(SOURCE).toMatch(/category/)
    expect(SOURCE).toMatch(/description/)
    expect(SOURCE).toMatch(/load_triggers/)
  })
})

describe('ParseDiffPanel — Emits 契约 (D5)', () => {
  it('defineEmits 含 close', () => {
    expect(SOURCE).toMatch(/['"]close['"]/)
  })

  it('defineEmits 含 navigate-to-file', () => {
    expect(SOURCE).toMatch(/navigate-to-file/)
  })

  it('defineEmits 含 reparse-doc（内联重解析）', () => {
    expect(SOURCE).toMatch(/reparse-doc/)
  })
})

describe('ParseDiffPanel — 空态占位 (spec scenario 2-4)', () => {
  it('文档无 content 时显示"该文档无 raw markdown 内容"（spec scenario 2）', () => {
    expect(SOURCE).toContain('该文档无 raw markdown 内容')
  })

  it('解析字段为空时显示"未解析"占位（spec scenario 3-4）', () => {
    expect(SOURCE).toContain('未解析')
  })
})

describe('ParseDiffPanel — 交互触发 (D5 / spec scenario 5-6)', () => {
  it('关闭按钮触发 close emit', () => {
    // 期望存在触发 close 的按钮（含 emit('close') 或 @click 调用 close）
    expect(SOURCE).toMatch(/emit\(['"]close['"]\)|emit\(['"]close['"],\s*\)/)
  })

  it('原文文件链接触发 navigate-to-file emit', () => {
    expect(SOURCE).toMatch(/emit\(['"]navigate-to-file['"]/)
  })

  it('提供"重新解析此文档"按钮触发 reparse-doc emit (spec scenario 6)', () => {
    expect(SOURCE).toContain('重新解析此文档')
    expect(SOURCE).toMatch(/emit\(['"]reparse-doc['"]/)
  })
})

describe('ParseDiffPanel — sourceFile 空态 (D5)', () => {
  it('无 sourceFile 时不渲染原文链接（v-if 守卫）', () => {
    // sourceFile 链接需有 v-if 守卫，避免空值点击
    expect(SOURCE).toMatch(/v-if.*sourceFile|sourceFile.*v-if/)
  })
})

// ════════════════════════════════════════════════════════════════
// P5.1 文档选择器 (spec scenario 1-2)
// 顶部 SHALL 显示文档选择器，默认选中第一份文档；切换文档同步刷新两侧
// ════════════════════════════════════════════════════════════════

describe('ParseDiffPanel — P5.1 文档选择器 (spec scenario 1-2)', () => {
  it('defineProps 含 docs（可选文档列表）', () => {
    expect(SOURCE).toMatch(/docs\??:\s*string\[\]/)
  })

  it('defineProps 含 selectedDoc（当前选中文档，v-model）', () => {
    expect(SOURCE).toMatch(/selectedDoc/)
  })

  it('defineEmits 含 update:selectedDoc（v-model 协议）', () => {
    expect(SOURCE).toMatch(/update:selectedDoc/)
  })

  it('docs 非空时渲染 n-select 文档选择器', () => {
    // 顶部含 n-select 元素 + v-if 守卫（守卫可在 n-select 或其外层容器上）
    expect(SOURCE).toMatch(/<n-select/)
    expect(SOURCE).toMatch(/v-if="docs && docs\.length > 0"|v-if="docs\?\.length"/)
  })

  it('docs 为空时不渲染 n-select', () => {
    // v-if 守卫确保无 docs 时不显示
    expect(SOURCE).toMatch(/v-if="docs && docs\.length > 0"|v-if="docs\?\.length"/)
  })

  it('默认选中第一份文档（docs[0]）当 selectedDoc 未提供时', () => {
    // 初始化逻辑：selectedDoc ?? docs[0]
    expect(SOURCE).toMatch(/docs\[0\]|docs\?.\[0\]/)
  })

  it('n-select 切换时触发 update:selectedDoc emit (spec scenario 2)', () => {
    // n-select @update:value 调用 onSwitchDoc，后者 emit('update:selectedDoc', ...)
    expect(SOURCE).toMatch(/update:selectedDoc/)
  })
})

// ════════════════════════════════════════════════════════════════
// P5.2 解析前原文显示 (spec scenario 2-3)
// 调 GET /api/v1/subculture/entries/{entry_id}/source 获取 raw_markdown
// 空 content 显示"该文档无 raw markdown 内容"占位（P3 已实现，P5 验证 API 调用）
// ════════════════════════════════════════════════════════════════

describe('ParseDiffPanel — P5.2 解析前原文显示 (spec scenario 2-3)', () => {
  it('导入 api client 用于调 source 端点', () => {
    expect(SOURCE).toMatch(/import api from|from ['"].*api\/client['"]/)
  })

  it('当 entryId 非空时调 GET /v1/subculture/entries/{entry_id}/source', () => {
    // 源码中应存在 api.get(`/v1/subculture/entries/${entryId}/source`) 或类似
    expect(SOURCE).toMatch(/\/v1\/subculture\/entries\/\$\{[^}]*\}\/source/)
  })

  it('响应数据中取 content 字段作为 raw markdown', () => {
    // 解构 data.content 或 sourceData.value?.content
    expect(SOURCE).toMatch(/data\.content|data\?\.content|sourceData\.value\?\.content/)
  })

  it('响应数据中取 source_doc_file 字段（用于显示文件链接）', () => {
    expect(SOURCE).toMatch(/source_doc_file|sourceDocFile/)
  })

  it('存在 loading 状态 ref（sourceLoading 或 rawLoading）', () => {
    expect(SOURCE).toMatch(/sourceLoading|rawLoading|loading\.value/)
  })

  it('存在 error 状态 ref（sourceError 或 rawError）', () => {
    expect(SOURCE).toMatch(/sourceError|rawError|error\.value/)
  })

  it('rawContent prop 优先于 API 调用结果（父组件可覆盖）', () => {
    // 优先级：props.rawContent || apiData.content
    expect(SOURCE).toMatch(/props\.rawContent/)
  })

  it('entryId 为 null 时不调 source API（避免无效请求）', () => {
    // 守卫：if (!entryId) return 或 if (entryId) { ... }
    expect(SOURCE).toMatch(/if\s*\(\s*!?props\.entryId\s*\)|if\s*\(\s*!?entryId\.value\s*\)|if\s*\(\s*!?entryId\s*\)/)
  })
})

// ════════════════════════════════════════════════════════════════
// P5.3 解析后结构化数据展示 (spec scenario 3-4 + scenario 5 referenced_count)
// 调 GET /api/v1/subculture/entries/{entry_id}/diff 获取 parsed 字段 + referenced_count
// 空字段显示"未解析"占位（P3 已实现），P5 验证 API 调用与 referenced_count 展示
// ════════════════════════════════════════════════════════════════

describe('ParseDiffPanel — P5.3 解析后字段展示 (spec scenario 3-5)', () => {
  it('当 entryId 非空时调 GET /v1/subculture/entries/{entry_id}/diff', () => {
    expect(SOURCE).toMatch(/\/v1\/subculture\/entries\/\$\{[^}]*\}\/diff/)
  })

  it('响应数据中取 parsed 字段（含 title/category/description/load_triggers）', () => {
    expect(SOURCE).toMatch(/data\.parsed|data\?\.parsed|diffData\.value\?\.parsed/)
  })

  it('响应数据中取 referenced_count 字段（spec scenario 5）', () => {
    expect(SOURCE).toMatch(/referenced_count|referencedCount/)
  })

  it('存在 diffLoading 状态 ref', () => {
    expect(SOURCE).toMatch(/diffLoading/)
  })

  it('存在 diffError 状态 ref', () => {
    expect(SOURCE).toMatch(/diffError/)
  })

  it('parsedContent prop 优先于 API 调用结果（父组件可覆盖）', () => {
    expect(SOURCE).toMatch(/props\.parsedContent/)
  })

  it('referenced_count > 0 时显示"该文档已贡献到 N 个库条目"链接 (spec scenario 5)', () => {
    expect(SOURCE).toMatch(/该文档已贡献到/)
    expect(SOURCE).toMatch(/个库条目/)
  })

  it('贡献链接 v-if 守卫：referenced_count > 0 时才渲染', () => {
    expect(SOURCE).toMatch(/v-if.*referencedCount|v-if.*referenced_count|referencedCount.*v-if|referenced_count.*v-if/)
  })

  it('贡献链接点击触发跳转事件（navigate-to-library 或 router push）', () => {
    // 点击应触发 emit('navigate-to-library', file) 或类似，由父组件处理 router.push
    expect(SOURCE).toMatch(/navigate-to-library|onNavigateToLibrary|onClickContribute/)
  })

  it('空字段显示"未解析"占位使用灰色（统一颜色，spec scenario 3-4）', () => {
    expect(SOURCE).toMatch(/parse-diff-panel__placeholder/)
  })
})

// ════════════════════════════════════════════════════════════════
// P5.4 双向跳转 entry ↔ file (spec scenario 4-5)
// - entry → file: emit navigate-to-file（P3 已实现，P5 验证 effectiveSourceFile 使用）
// - file → entry: 点击贡献链接 emit navigate-to-library，父组件跳转 /subculture-library?source_doc_file={file}
// - N=0 时不显示链接（v-if 守卫已实现，P5 验证 N=0 行为）
// ════════════════════════════════════════════════════════════════

describe('ParseDiffPanel — P5.4 双向跳转 (spec scenario 4-5)', () => {
  it('entry → file: emit navigate-to-file 使用 effectiveSourceFile（非 props.sourceFile）', () => {
    // onNavigateFile 内部使用 effectiveSourceFile.value，而非直接 props.sourceFile
    expect(SOURCE).toMatch(/onNavigateFile[\s\S]*?effectiveSourceFile\.value/)
  })

  it('file → entry: emit navigate-to-library 使用 effectiveSourceFile', () => {
    expect(SOURCE).toMatch(/onNavigateToLibrary[\s\S]*?effectiveSourceFile\.value/)
  })

  it('贡献链接文案含 → 箭头（spec scenario 5 "→"）', () => {
    expect(SOURCE).toMatch(/→/)
  })

  it('贡献链接点击触发 onNavigateToLibrary 处理函数', () => {
    expect(SOURCE).toMatch(/@click="onNavigateToLibrary"/)
  })

  it('defineEmits 含 navigate-to-library', () => {
    expect(SOURCE).toMatch(/['"]navigate-to-library['"]/)
  })

  it('entry → file 链接点击触发 onNavigateFile 处理函数（P3 已建，P5 验证）', () => {
    expect(SOURCE).toMatch(/@click="onNavigateFile"/)
  })

  it('reparse-doc emit 使用 effectiveSourceFile（spec scenario 6 重新解析当前文档）', () => {
    expect(SOURCE).toMatch(/onReparseDoc[\s\S]*?effectiveSourceFile\.value/)
  })

  it('顶部"重新解析此文档"按钮 v-if 守卫使用 effectiveSourceFile 或 sourceFile', () => {
    // 按钮在 sourceFile 或 effectiveSourceFile 非空时显示
    expect(SOURCE).toMatch(/v-if="sourceFile"|v-if="effectiveSourceFile"/)
  })

  it('顶部 n-tag 显示 effectiveSourceFile（而非仅 sourceFile）', () => {
    // 顶部文件名 tag 应显示 effectiveSourceFile，覆盖 API 返回的 source_doc_file
    expect(SOURCE).toMatch(/effectiveSourceFile/)
  })
})

// ════════════════════════════════════════════════════════════════
// P5.5 E2E 全流程测试 (spec scenario 6-7)
// scenario 6: 完整流程 — 选 entry → 看对比 → 点重新解析
// scenario 7: 边界态 — 无 source_doc_file 的 entry 显示占位
// 沿用源码级 smoke test 范式（项目无 @vue/test-utils）
// ════════════════════════════════════════════════════════════════

describe('ParseDiffPanel — P5.5 E2E 全流程 (spec scenario 6-7)', () => {
  it('e2e_panel_mounts_with_entry_id_triggers_api_calls: onMounted 触发 source + diff API 调用', () => {
    // onMounted 中应同时调用 fetchSource 和 fetchDiff
    expect(SOURCE).toMatch(/onMounted\(/)
    expect(SOURCE).toMatch(/fetchSource\(\)/)
    expect(SOURCE).toMatch(/fetchDiff\(\)/)
  })

  it('e2e_panel_displays_raw_and_parsed_after_fetch: 同时显示原文与解析后字段', () => {
    // 左栏：原文标题 + 右栏：解析后字段标题
    expect(SOURCE).toMatch(/原文 \(Raw Markdown\)/)
    expect(SOURCE).toMatch(/解析后字段/)
    // 左栏渲染 pre.raw，右栏渲染 n-descriptions
    expect(SOURCE).toMatch(/parse-diff-panel__raw/)
    expect(SOURCE).toMatch(/<n-descriptions/)
  })

  it('e2e_click_reparse_triggers_reparse_emit: 点"重新解析此文档"按钮触发 reparse-doc emit (spec scenario 6)', () => {
    // 按钮存在 + @click 处理 + emit 调用
    expect(SOURCE).toMatch(/重新解析此文档/)
    expect(SOURCE).toMatch(/@click="onReparseDoc"/)
    expect(SOURCE).toMatch(/emit\(['"]reparse-doc['"]/)
  })

  it('e2e_panel_contribute_link_visible_when_referenced: referenced_count > 0 时显示贡献链接 (spec scenario 5)', () => {
    // v-if 守卫 + 文案 + 点击处理
    expect(SOURCE).toMatch(/v-if="referencedCount > 0"/)
    expect(SOURCE).toMatch(/该文档已贡献到/)
    expect(SOURCE).toMatch(/@click="onNavigateToLibrary"/)
  })

  it('e2e_panel_contribute_link_hidden_when_referenced_zero: referenced_count = 0 时 v-if 守卫隐藏链接', () => {
    // v-if="referencedCount > 0" 守卫确保 N=0 时不渲染
    expect(SOURCE).toMatch(/v-if="referencedCount > 0"/)
  })

  it('e2e_entry_without_source_file_shows_placeholder: 无 sourceFile 时显示"该文档无 raw markdown 内容"占位 (spec scenario 7)', () => {
    // v-else 分支显示空态文案
    expect(SOURCE).toMatch(/该文档无 raw markdown 内容/)
  })

  it('e2e_entry_without_source_file_hides_source_link: 无 effectiveSourceFile 时 v-if 守卫隐藏链接', () => {
    // 原文链接 v-if 守卫
    expect(SOURCE).toMatch(/v-if="effectiveSourceFile"/)
  })

  it('e2e_navigate_to_file_emits_event: 点击原文链接触发 navigate-to-file emit (spec scenario 4)', () => {
    expect(SOURCE).toMatch(/@click="onNavigateFile"/)
    expect(SOURCE).toMatch(/emit\(['"]navigate-to-file['"]/)
  })

  it('e2e_navigate_to_library_emits_event: 点击贡献链接触发 navigate-to-library emit (spec scenario 5)', () => {
    expect(SOURCE).toMatch(/emit\(['"]navigate-to-library['"]/)
  })

  it('e2e_loading_state_shows_spin: 加载中显示 n-spin', () => {
    // P5.2/P5.3 loading 状态用 n-spin
    expect(SOURCE).toMatch(/<n-spin/)
    expect(SOURCE).toMatch(/sourceLoading|diffLoading/)
  })

  it('e2e_error_state_shows_message: 错误状态显示错误消息', () => {
    expect(SOURCE).toMatch(/sourceError|diffError/)
    expect(SOURCE).toMatch(/type="error"/)
  })

  it('e2e_watch_entry_id_reloads: watch entryId 变化重新加载两侧内容 (spec scenario 2 切换文档)', () => {
    expect(SOURCE).toMatch(/watch\(/)
    expect(SOURCE).toMatch(/\(\) => props\.entryId/)
  })

  it('e2e_complete_interaction_chain: 完整交互链路（mount → fetch → display → click → emit）', () => {
    // 链路：onMounted → fetchSource/fetchDiff → effectiveRawContent/effectiveParsedContent → 模板渲染 → @click → emit
    expect(SOURCE).toMatch(/onMounted\(/)
    expect(SOURCE).toMatch(/fetchSource|fetchDiff/)
    expect(SOURCE).toMatch(/effectiveRawContent|effectiveParsedContent/)
    expect(SOURCE).toMatch(/@click=/)
    expect(SOURCE).toMatch(/emit\(/)
  })
})
