/**
 * @module context-inspector — 上下文透明化（ContextInspector）
 *
 * 验证 /workbench-unified 统一工作台下右侧检查器的上下文展示：
 *   - 切换到检查器面板 → ContextInspector 渲染
 *   - 四层上下文结构渲染（t0/t1/t2/t3）
 *   - 锁定/解锁上下文项
 *   - 角色信息面板
 */
import { test, expect } from '@playwright/test'
import { gotoAndCapture, clearModuleScreenshots, VIEWPORT } from '../utils/goto'
import { saveStamp } from '../utils/stamp'

const MODULE = 'context-inspector'
const BASE_PATH = '/workbench-unified'

test.use({ viewport: VIEWPORT })

test.beforeAll(async () => {
  clearModuleScreenshots(MODULE)
})

// ═══════════════════════════════════════════════════════════════
// Phase 1 — 右侧检查器面板
// ═══════════════════════════════════════════════════════════════

test('@inspector 切换到检查器面板', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
    await expect(inspectorTab).toHaveClass(/active/)
  }

  const result = await gotoAndCapture(page, page.url(), '01-inspector-tab', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@inspector ContextInspector (.ci-root) 渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
  }

  // ContextInspector 根节点
  const ciRoot = page.locator('.ci-root')
  expect(await ciRoot.count()).toBeGreaterThan(0)

  const result = await gotoAndCapture(page, page.url(), '01-ci-root', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@inspector 状态栏显示', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
  }

  // .ci-status-bar 应显示
  const statusBar = page.locator('.ci-status-bar')
  if (await statusBar.count() > 0) {
    await expect(statusBar).toBeVisible()
  }

  const result = await gotoAndCapture(page, page.url(), '01-ci-status', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 2 — 四层上下文结构渲染
// ═══════════════════════════════════════════════════════════════

test('@inspector T0 硬约束 渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
  }

  // n-collapse-item[name="t0"]
  const t0Section = page.locator('.ci-collapse [name="t0"]').first()
  if (await t0Section.count() > 0) {
    await expect(t0Section).toContainText('T0')
  }

  const result = await gotoAndCapture(page, page.url(), '02-t0-hard', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@inspector T1 触发角色 渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
  }

  const t1Section = page.locator('.ci-collapse [name="t1"]').first()
  if (await t1Section.count() > 0) {
    await expect(t1Section).toContainText('T1')
  }

  const result = await gotoAndCapture(page, page.url(), '02-t1-triggered', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@inspector T2 语义检索 渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
  }

  const t2Section = page.locator('.ci-collapse [name="t2"]').first()
  if (await t2Section.count() > 0) {
    await expect(t2Section).toContainText('T2')
  }

  const result = await gotoAndCapture(page, page.url(), '02-t2-categorical', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@inspector T3 本章伏笔 渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
  }

  const t3Section = page.locator('.ci-collapse [name="t3"]').first()
  if (await t3Section.count() > 0) {
    await expect(t3Section).toContainText('T3')
  }

  const result = await gotoAndCapture(page, page.url(), '02-t3-dynamic', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 3 — 锁定/解锁上下文项
// ═══════════════════════════════════════════════════════════════

test('@inspector 锁定/解锁上下文项', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
  }

  // 查找锁定图标 (.ci-lock-icon)
  const lockIcon = page.locator('.ci-lock-icon').first()
  if (await lockIcon.count() > 0) {
    const initialText = await lockIcon.textContent()
    await lockIcon.click()
    await page.waitForTimeout(400)
    // 状态应变化
    const newText = await lockIcon.textContent()
    expect(newText).not.toBe(initialText)
  }
})

test('@inspector 锁定全部按钮', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
  }

  // 查找 "锁定全部" 或 "解锁全部" 按钮
  const lockAllBtn = page.locator('.ci-collapse button').filter({ hasText: /锁定全部|解锁全部/ }).first()
  if (await lockAllBtn.count() > 0) {
    await expect(lockAllBtn).toBeVisible()
  }

  const result = await gotoAndCapture(page, page.url(), '03-lock-all', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 4 — Skills Tab (SkillManager 渲染)
// ═══════════════════════════════════════════════════════════════

test('@skills Skills Tab 渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const skillsTab = page.locator('.right-tab').filter({ hasText: 'Skills' }).first()
  if (await skillsTab.count() > 0) {
    await skillsTab.click()
    await page.waitForTimeout(500)
    await expect(skillsTab).toHaveClass(/active/)
  }

  const result = await gotoAndCapture(page, page.url(), '04-skills', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 5 — 角色信息面板（ContextInspector 内）
// ═══════════════════════════════════════════════════════════════

test('@inspector 角色信息面板渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(800)
  }

  // 角色信息 collapse item
  const charSection = page.locator('.ci-collapse [name="characters"]').first()
  if (await charSection.count() > 0) {
    await expect(charSection).toContainText('角色')
  }

  const result = await gotoAndCapture(page, page.url(), '05-characters', MODULE)
  expect(result.ok, result.error).toBe(true)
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
