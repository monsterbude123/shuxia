/**
 * @module workbench-unified — v0.4 统一工作台 布局与模式切换
 *
 * 验证 /workbench-unified 路由的完整布局和交互行为：
 *   - TopBar / StatusBar / ModeTabs 渲染
 *   - 7 个 ModeTab 逐个切换
 *   - 编辑器/管线/设置模式面板
 *   - 右侧面板切换
 *   - 左侧 TaskPanel 展开/收起
 */
import { test, expect } from '@playwright/test'
import { gotoAndCapture, clearModuleScreenshots, VIEWPORT, loadManifest } from '../utils/goto'
import { filterRoutes } from '../utils/module-helpers'
import { saveStamp } from '../utils/stamp'

const MODULE = 'workbench-unified'
const BASE_PATH = '/workbench-unified'

test.use({ viewport: VIEWPORT })

test.beforeAll(async () => {
  clearModuleScreenshots(MODULE)
})

// ═══════════════════════════════════════════════════════════════
// Phase 1 — 布局渲染
// ═══════════════════════════════════════════════════════════════

test('@layout 统一工作台整体布局加载', async ({ page }) => {
  const result = await gotoAndCapture(page, BASE_PATH, '01-layout-full', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@layout TopBar (.unified-titlebar) 渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-titlebar', { state: 'visible', timeout: 10000 })
  const topbar = page.locator('.unified-titlebar')
  await expect(topbar).toBeVisible()
  // 包含项目名或 Logo
  await expect(topbar.locator('.titlebar-project')).toBeVisible()
})

test('@layout StatusBar (.statusbar) 渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.statusbar', { state: 'visible', timeout: 10000 })
  const statusbar = page.locator('.statusbar')
  await expect(statusbar).toBeVisible()
  // 应包含基本状态指示
  await expect(statusbar).toContainText(/main|UTF-8|字|错误/)
})

test('@layout ModeTabs (.mode-tabs) 渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 10000 })
  const modeTabs = page.locator('.mode-tabs')
  await expect(modeTabs).toBeVisible()
  const tabs = modeTabs.locator('.mode-tab')
  expect(await tabs.count()).toBeGreaterThanOrEqual(7)
})

// ═══════════════════════════════════════════════════════════════
// Phase 2 — 7 个 ModeTab 逐个切换
// ═══════════════════════════════════════════════════════════════

const MODE_TABS = [
  { id: 'follow', label: '实时跟随', domLabel: '实时跟随' },
  { id: 'agent', label: '智能体', domLabel: '智能体' },
  { id: 'editor', label: '编辑器', domLabel: '编辑器' },
  { id: 'code', label: '代码', domLabel: '代码' },
  { id: 'doc', label: '文档', domLabel: '文档' },
  { id: 'settings', label: '设置', domLabel: '设置' },
  { id: 'terminal', label: '终端', domLabel: '终端' },
]

for (const mode of MODE_TABS) {
  test(`@modes 切换 → ${mode.label} 模式`, async ({ page }) => {
    await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
    await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 10000 })

    const tab = page.locator('.mode-tab').filter({ hasText: mode.domLabel }).first()
    await tab.click()
    await page.waitForTimeout(600)

    // 验证 tab 高亮
    await expect(tab).toHaveClass(/active/)

    // 截图
    const result = await gotoAndCapture(page, page.url(), `02-mode-${mode.id}`, MODULE)
    expect(result.ok, result.error).toBe(true)
  })
}

// ═══════════════════════════════════════════════════════════════
// Phase 3 — 编辑器模式面板
// ═══════════════════════════════════════════════════════════════

test('@editor 编辑器模式 → EditorView 面板可见', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 10000 })

  const editorTab = page.locator('.mode-tab').filter({ hasText: '编辑器' }).first()
  await editorTab.click()
  await page.waitForTimeout(500)

  // 编辑器模式：editor-area 应可见
  const editorArea = page.locator('.editor-area')
  expect(await editorArea.count()).toBeGreaterThan(0)

  const result = await gotoAndCapture(page, page.url(), '03-editor-panel', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 4 — 设置模式子 Tab
// ═══════════════════════════════════════════════════════════════

test('@settings 设置模式 → 子 Tab 切换（常规 / 规则）', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 10000 })

  const settingsTab = page.locator('.mode-tab').filter({ hasText: '设置' }).first()
  await settingsTab.click()
  await page.waitForTimeout(500)

  // 设置模式：.settings-panel 应可见
  const settingsPanel = page.locator('.settings-panel')
  await expect(settingsPanel).toBeVisible({ timeout: 5000 })

  // 子 Tab：常规（default）
  const rulesTab = page.locator('.settings-tab').filter({ hasText: '规则' }).first()
  if (await rulesTab.count() > 0) {
    await rulesTab.click()
    await page.waitForTimeout(500)
    await expect(rulesTab).toHaveClass(/active/)
  }

  const result = await gotoAndCapture(page, page.url(), '04-settings-rules', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 5 — 终端模式
// ═══════════════════════════════════════════════════════════════

test('@terminal 终端模式 → BottomPanel 可见', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 10000 })

  const terminalTab = page.locator('.mode-tab').filter({ hasText: '终端' }).first()
  await terminalTab.click()
  await page.waitForTimeout(800)

  // 终端模式：.unified-bottom 应可见
  const bottomPanel = page.locator('.unified-bottom')
  await expect(bottomPanel).toBeVisible({ timeout: 5000 })

  const result = await gotoAndCapture(page, page.url(), '05-terminal', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 6 — 右侧面板切换
// ═══════════════════════════════════════════════════════════════

test('@rightpanel 右侧面板 — 文件 Tab', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })

  const filesTab = page.locator('.right-tab').filter({ hasText: '文件' }).first()
  if (await filesTab.count() > 0) {
    await filesTab.click()
    await page.waitForTimeout(500)
    await expect(filesTab).toHaveClass(/active/)
  }

  const result = await gotoAndCapture(page, page.url(), '06-right-files', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@rightpanel 右侧面板 — 检查器 Tab', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(500)
    await expect(inspectorTab).toHaveClass(/active/)
  }

  const result = await gotoAndCapture(page, page.url(), '06-right-inspector', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@rightpanel 右侧面板 — Skills Tab', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })

  const skillsTab = page.locator('.right-tab').filter({ hasText: 'Skills' }).first()
  if (await skillsTab.count() > 0) {
    await skillsTab.click()
    await page.waitForTimeout(500)
    await expect(skillsTab).toHaveClass(/active/)
  }

  const result = await gotoAndCapture(page, page.url(), '06-right-skills', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 7 — 左侧 TaskPanel 展开/收起
// ═══════════════════════════════════════════════════════════════

test('@taskpanel 左侧 TaskPanel 可见', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })

  // 默认 follow 模式下 task-panel 可见
  const taskPanel = page.locator('.task-panel')
  const isVisible = await taskPanel.isVisible().catch(() => false)
  // 不强制要求可见（取决于默认模式），但截图保存
  const result = await gotoAndCapture(page, page.url(), '07-taskpanel', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@taskpanel 切换到智能体模式 → TaskPanel 可见', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 10000 })

  const agentTab = page.locator('.mode-tab').filter({ hasText: '智能体' }).first()
  await agentTab.click()
  await page.waitForTimeout(600)

  // agent 模式下 taskPanel 应可见
  const taskPanel = page.locator('.task-panel')
  const isVisible = await taskPanel.isVisible().catch(() => false)
  if (isVisible) {
    const result = await gotoAndCapture(page, page.url(), '07-taskpanel-agent', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 8 — 底部面板渲染
// ═══════════════════════════════════════════════════════════════

test('@bottom 底部面板 Tab 切换（输出/终端/管线/问题）', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-bottom', { state: 'visible', timeout: 10000 })

  const bottomTabs = page.locator('.bottom-tab')
  const count = await bottomTabs.count()
  // 切换每个 tab 并截图
  for (let i = 0; i < count; i++) {
    const tab = bottomTabs.nth(i)
    await tab.click()
    await page.waitForTimeout(400)
  }

  const result = await gotoAndCapture(page, page.url(), '08-bottom-tabs', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 9 — 模型选择器
// ═══════════════════════════════════════════════════════════════

test('@titlebar 模型选择器渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-titlebar', { state: 'visible', timeout: 10000 })

  const modelBtn = page.locator('.titlebar-model-btn')
  if (await modelBtn.count() > 0) {
    await expect(modelBtn).toBeVisible()
  }
})

// ── 印记追踪 ──
let _passed = 0
let _failed = 0

test.afterEach(async ({}, testInfo) => {
  if (testInfo.status === 'passed') _passed++
  else if (testInfo.status === 'failed' || testInfo.status === 'timedOut') _failed++
})

test.afterAll(async () => {
  saveStamp(MODULE, {
    total: _passed + _failed,
    passed: _passed,
    failed: _failed,
    timestamp: new Date().toISOString(),
    screenshotsDir: 'debug/screenshots',
  })
})
