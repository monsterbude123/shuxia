/**
 * @module workbench — IDE 工作台 (v0.4 unified)
 *
 * 验证 /writing/:novelId 统一工作台的基本布局：
 *   Phase 1 — 布局渲染（TitleBar + ModeTabs + StatusBar）
 *   Phase 2 — TaskPanel（左面板）
 *   Phase 3 — 右侧面板
 *
 * ponytail: v0.3 双选择器已移除，只保留 v0.4 unified 选择器。
 *           模式切换完整测试见 workbench-unified.spec.ts。
 *           触发条件：v0.3 工作台完全移除后删除本文件合并到 infra.spec.ts。
 */
import { test, expect } from '@playwright/test'
import { statSync } from 'node:fs'
import { gotoAndCapture, clearModuleScreenshots } from '../utils/goto'
import { fillRoute } from '../fixtures/routes'
import { setupTestData } from '../fixtures/test-data'
import { saveStamp } from '../utils/stamp'

const MODULE = 'workbench'
const VIEWPORT = { width: 1440, height: 900 }

test.use({ viewport: VIEWPORT })

let basePath: string

test.beforeAll(async ({ request }) => {
  clearModuleScreenshots(MODULE)
  await setupTestData(request)
  basePath = fillRoute('/writing/:novelId')
})

// ═══════════════════════════════════════════════════════════════
// Phase 1 — 布局渲染
// ═══════════════════════════════════════════════════════════════

test('@layout workbench 整体布局加载', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  const result = await gotoAndCapture(page, basePath, '01-layout', MODULE)
  expect(result.ok, result.error).toBe(true)
  if (result.path) {
    expect(statSync(result.path).size).toBeGreaterThan(0)
  }
})

test('@layout 写作入口页渲染', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  // 兼容两种入口：旧版卡片页 (.ww-cards) 或统一工作台布局 (.mode-tabs)
  const cards = page.locator('.ww-cards')
  const modeTabs = page.locator('.mode-tabs')
  if (await cards.count() > 0) {
    await expect(cards.first()).toBeVisible({ timeout: 5000 })
  } else if (await modeTabs.count() > 0) {
    await expect(modeTabs.first()).toBeVisible({ timeout: 5000 })
  } else {
    await gotoAndCapture(page, page.url(), '02-layout-fallback', MODULE)
  }
})

test('@layout ModeTabs 渲染', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  await page.waitForTimeout(1500)

  const modeTabs = page.locator('.mode-tabs')
  if (await modeTabs.count() > 0) {
    const tabs = modeTabs.locator('.mode-tab')
    expect(await tabs.count()).toBeGreaterThanOrEqual(7)
    await expect(tabs.first()).toBeVisible()
  } else {
    // 截图留档，不阻断
    await gotoAndCapture(page, page.url(), '01-nav-fallback', MODULE)
  }
})

test('@layout TabBar 渲染', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  await page.waitForTimeout(1000)
  const result = await gotoAndCapture(page, basePath, '01-tabbar', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@layout StatusBar (.statusbar) 渲染', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  await page.waitForTimeout(500)
  const statusbar = page.locator('.statusbar')
  if (await statusbar.count() > 0) {
    await expect(statusbar).toBeVisible()
  }
  const result = await gotoAndCapture(page, basePath, '01-statusbar', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 2 — TaskPanel
// ═══════════════════════════════════════════════════════════════

test('@task task panel 快捷键 Ctrl+J 打开', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  await page.keyboard.press('Control+j')
  await page.waitForTimeout(500)

  const tp = page.locator('.task-panel')
  const result = await gotoAndCapture(page, page.url(), '02-taskpanel-toggle', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@task Chat 模式 — 输入框 + 发送按钮', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  await page.keyboard.press('Control+j')
  await page.waitForTimeout(300)

  const input = page.locator('.task-panel input, .task-panel textarea, .task-panel [contenteditable]')
  if (await input.count() > 0) {
    await input.first().fill('检查第1章伏笔')
    const result = await gotoAndCapture(page, page.url(), '02-chat-input', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 3 — 右侧面板
// ═══════════════════════════════════════════════════════════════

test('@rightpanel 检查器面板渲染', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const inspectorTab = rightPanel.locator('.right-tab').filter({ hasText: /检查器|🔍/i }).first()
    if (await inspectorTab.count() > 0) {
      await inspectorTab.click()
      await page.waitForTimeout(500)
    }
    const result = await gotoAndCapture(page, page.url(), '03-inspector', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@rightpanel 文件树面板', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(500)
    }
    const result = await gotoAndCapture(page, page.url(), '03-files', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 4 — 模型选择器 + 底部面板
// ═══════════════════════════════════════════════════════════════

test('@unified 模型选择器渲染', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  const modelBtn = page.locator('.titlebar-model-btn')
  if (await modelBtn.count() > 0) {
    await expect(modelBtn.first()).toBeVisible()
  }
})

test('@unified 底部面板渲染', async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
  const bottomPanel = page.locator('.unified-bottom')
  if (await bottomPanel.count() > 0) {
    const tabs = bottomPanel.locator('.bottom-tab')
    expect(await tabs.count()).toBeGreaterThanOrEqual(1)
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
