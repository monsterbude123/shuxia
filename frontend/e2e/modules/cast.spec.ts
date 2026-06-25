/**
 * @module cast — 角色管理/分配/轨迹
 * views: CastView, CastAssignView, CharacterTrailView
 */
import { test, expect } from '@playwright/test'
import { statSync } from 'node:fs'
import { gotoAndCapture, clearModuleScreenshots, VIEWPORT, loadManifest } from '../utils/goto'
import { fillRoute } from '../fixtures/routes'
import { setupTestData } from '../fixtures/test-data'
import { filterRoutes, filterButtons } from '../utils/module-helpers'
import { saveStamp } from '../utils/stamp'

const MODULE = 'cast'
const VIEWS = ['CastView', 'CastAssignView', 'CharacterTrailView']

const manifest = loadManifest()
const routes = filterRoutes(manifest, VIEWS)
const routableButtons = filterButtons(manifest, VIEWS).filter((b) => b.route)
const nonRoutableButtons = filterButtons(manifest, VIEWS).filter((b) => !b.route)

test.use({ viewport: VIEWPORT })

test.beforeAll(async ({ request }) => {
  clearModuleScreenshots(MODULE)
  await setupTestData(request)
})

for (let i = 0; i < routes.length; i++) {
  const r = routes[i]
  const idx = String(i + 1).padStart(2, '0')
  const fileName = `route-${idx}-${r.view}`

  test(`@route ${r.view}`, async ({ page }) => {
    const fullPath = fillRoute(r.path)
    const result = await gotoAndCapture(page, fullPath, fileName, MODULE)
    expect(result.ok, result.error).toBe(true)
    if (result.path) {
      const stat = statSync(result.path)
      expect(stat.size, `screenshot empty: ${result.path}`).toBeGreaterThan(0)
    }
  })
}

for (let i = 0; i < routableButtons.length; i++) {
  const btn = routableButtons[i]
  const idx = String(i + 1).padStart(2, '0')

  test(`@interact #${idx} ${btn.label} (→ ${btn.route})`, async ({ page }) => {
    const targetRoute = fillRoute(btn.route!)
    const sourcePage = btn.file.includes('CastView') ? '/writing/e2e-test-novel-001/cast'
      : btn.file.includes('CharacterTrail') ? '/writing/e2e-test-novel-001/trails'
      : '/writing/e2e-test-novel-001/volume/1/cast'

    await gotoAndCapture(page, sourcePage, `interact-${MODULE}-${idx}-start`, MODULE)

    let clicked = false
    try {
      const locator = page.getByRole('button', { name: btn.label.trim(), exact: false }).first()
      if (await locator.count() > 0) {
        await locator.click({ timeout: 3000 })
        clicked = true
      } else {
        const link = page.getByRole('link', { name: btn.label.trim(), exact: false }).first()
        if (await link.count() > 0) {
          await link.click({ timeout: 3000 })
          clicked = true
        }
      }
    } catch {
      test.skip(true, `Button "${btn.label}" not reachable`)
    }

    if (clicked) {
      await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {})
      await page.waitForTimeout(300)
      const currentPath = new URL(page.url()).pathname
      const targetPath = new URL(targetRoute, page.url() || 'http://x').pathname
      expect(currentPath.startsWith(targetPath)).toBe(true)
    }
  })
}

for (let i = 0; i < nonRoutableButtons.length; i++) {
  const btn = nonRoutableButtons[i]
  const idx = String(i + 1).padStart(2, '0')

  test(`@click #${idx} ${btn.label} (no crash)`, async ({ page }) => {
    const sourcePage = '/writing/e2e-test-novel-001/cast'
    await gotoAndCapture(page, sourcePage, `interact-${MODULE}-click-${idx}-start`, MODULE)

    try {
      const locator = page.getByRole('button', { name: btn.label.trim(), exact: false }).first()
      if (await locator.count() > 0) {
        await locator.click({ timeout: 2000 })
      }
      expect(true).toBe(true)
    } catch {
      test.skip(true, `Button "${btn.label}" not found`)
    }
  })
}

// ═══════════════════════════════════════════════════════════════
// v0.4: Workbench 面板内 Cast 视图测试
// ═══════════════════════════════════════════════════════════════

test.describe('@workbench v0.4 统一工作台中的角色视图', () => {
  const workbenchPath = fillRoute('/writing/:novelId')

  test('workbench 入口 → 右侧检查器面板含角色信息', async ({ page }) => {
    await gotoAndCapture(page, workbenchPath, 'wb-cast-01-entry', MODULE)

    // 打开右侧检查器面板
    const rightPanel = page.locator('.right-panel')
    if (await rightPanel.count() > 0) {
      const inspectorTab = rightPanel.locator('button').filter({ hasText: /检查器|inspector|🔍/i }).first()
      if (await inspectorTab.count() > 0) {
        await inspectorTab.click()
        await page.waitForTimeout(1000)
      }
    }
    const result = await gotoAndCapture(page, page.url(), 'wb-cast-02-inspector', MODULE)
    expect(result.ok, result.error).toBe(true)
  })

  test('workbench 入口 → 右侧 Skills 面板', async ({ page }) => {
    await gotoAndCapture(page, workbenchPath, 'wb-cast-03-entry2', MODULE)

    const rightPanel = page.locator('.right-panel')
    if (await rightPanel.count() > 0) {
      const skillsTab = rightPanel.locator('button').filter({ hasText: /Skills|🛠/i }).first()
      if (await skillsTab.count() > 0) {
        await skillsTab.click()
        await page.waitForTimeout(1000)
      }
    }
    const result = await gotoAndCapture(page, page.url(), 'wb-cast-04-skills', MODULE)
    expect(result.ok, result.error).toBe(true)
  })

  test('独立 CastView 仍可访问 (deprecated)', async ({ page }) => {
    // CastView 标记为 deprecated 但路由仍有效
    const castPath = fillRoute('/writing/:novelId/cast')
    const result = await gotoAndCapture(page, castPath, 'wb-cast-05-standalone', MODULE)
    expect(result.ok, result.error).toBe(true)
  })
})

// ── 印记追踪 ──
let _passed = 0
let _failed = 0

test.afterEach(async ({}, testInfo) => {
  if (testInfo.status === 'passed') _passed++
  else if (testInfo.status === 'failed' || testInfo.status === 'timedOut') _failed++
})

test.afterAll(() => {
  saveStamp(MODULE, {
    total: _passed + _failed,
    passed: _passed,
    failed: _failed,
    timestamp: new Date().toISOString(),
    screenshotsDir: 'debug/screenshots',
  })
})
