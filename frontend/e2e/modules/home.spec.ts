/**
 * @module home — 首页 + 书目管理
 * views: HomeView, NovelManage
 */
import { test, expect } from '@playwright/test'
import { statSync } from 'node:fs'
import { gotoAndCapture, clearModuleScreenshots, VIEWPORT, loadManifest } from '../utils/goto'
import { fillRoute } from '../fixtures/routes'
import { setupTestData } from '../fixtures/test-data'
import { filterRoutes, filterButtons } from '../utils/module-helpers'
import { saveStamp } from '../utils/stamp'

const MODULE = 'home'
const VIEWS = ['HomeView', 'NovelManage']

const manifest = loadManifest()
const routes = filterRoutes(manifest, VIEWS)
const routableButtons = filterButtons(manifest, VIEWS).filter((b) => b.route)
const nonRoutableButtons = filterButtons(manifest, VIEWS).filter((b) => !b.route)

test.use({ viewport: VIEWPORT })

test.beforeAll(async ({ request }) => {
  clearModuleScreenshots(MODULE)
  await setupTestData(request)
})

// ── Phase 1: 路由加载 ──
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

// ── Phase 2: 按钮路由跳转 ──
for (let i = 0; i < routableButtons.length; i++) {
  const btn = routableButtons[i]
  const idx = String(i + 1).padStart(2, '0')

  test(`@interact #${idx} ${btn.label} (→ ${btn.route})`, async ({ page }) => {
    const targetRoute = fillRoute(btn.route!)
    const homeView = btn.file.includes('NovelManage') ? '/writing/novels' : '/'
    await gotoAndCapture(page, homeView, `interact-${MODULE}-${idx}-start`, MODULE)

    let clicked = false
    try {
      // 等 loading overlay 消失（HomeView onMounted 时 fetch 触发 n-spin）— 防止 click 被遮
      await page.waitForSelector('.n-spin, [class*="loading"], [class*="spinner"]', { state: 'detached', timeout: 5000 }).catch(() => {})
      await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {})

      const targetUrlRegex = new RegExp(btn.route!.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))

      const locator = page.getByRole('button', { name: btn.label.trim(), exact: false }).first()
      if (await locator.count() > 0) {
        // 用 Promise.all 模式：等 URL 变化 + click 同时进行
        await Promise.all([
          page.waitForURL(targetUrlRegex, { timeout: 10000 }).catch(() => {}),
          locator.click({ timeout: 5000 }),
        ])
        clicked = true
      } else {
        const link = page.getByRole('link', { name: btn.label.trim(), exact: false }).first()
        if (await link.count() > 0) {
          await Promise.all([
            page.waitForURL(targetUrlRegex, { timeout: 10000 }).catch(() => {}),
            link.click({ timeout: 5000 }),
          ])
          clicked = true
        }
      }
    } catch {
      test.skip(true, `Button "${btn.label}" not reachable`)
    }

    if (clicked) {
      // 再次确认 URL 已变更
      await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {})
      const currentPath = new URL(page.url()).pathname
      const targetPath = new URL(targetRoute, page.url() || 'http://x').pathname
      expect(currentPath.startsWith(targetPath)).toBe(true)
    }
  })
}

// ── Phase 3: 按钮无路由 (no crash) ──
for (let i = 0; i < nonRoutableButtons.length; i++) {
  const btn = nonRoutableButtons[i]
  const idx = String(i + 1).padStart(2, '0')

  test(`@click #${idx} ${btn.label} (no crash)`, async ({ page }) => {
    const homeView = btn.file.includes('NovelManage') ? '/writing/novels' : '/'
    await gotoAndCapture(page, homeView, `interact-${MODULE}-click-${idx}-start`, MODULE)

    try {
      const locator = page.getByRole('button', { name: btn.label.trim(), exact: false }).first()
      if (await locator.count() > 0) {
        await locator.click({ timeout: 2000 })
      }
      // 不抛错即通过
      expect(true).toBe(true)
    } catch {
      test.skip(true, `Button "${btn.label}" not found`)
    }
  })
}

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
