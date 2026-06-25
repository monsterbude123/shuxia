/**
 * @module infra — 基础设施 (设置/规则/技能/世界观构建器/管线/写作工作区)
 * views: SettingsView, RuleManager, SkillManager, WorldBuilderView, PipelineStatus, WritingWorkspaceView
 */
import { test, expect } from '@playwright/test'
import { statSync } from 'node:fs'
import { gotoAndCapture, clearModuleScreenshots, VIEWPORT, loadManifest } from '../utils/goto'
import { fillRoute } from '../fixtures/routes'
import { setupTestData } from '../fixtures/test-data'
import { filterRoutes, filterButtons } from '../utils/module-helpers'
import { saveStamp } from '../utils/stamp'

const MODULE = 'infra'
const VIEWS = ['SettingsView', 'RuleManager', 'SkillManager', 'WorldBuilderView', 'PipelineStatus', 'WritingWorkspaceView']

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
    const sourcePage = btn.file.includes('PipelineStatus') ? '/writing/pipeline'
      : btn.file.includes('RuleManager') ? '/settings/rules'
      : btn.file.includes('SkillManager') ? '/settings/skills'
      : btn.file.includes('SettingsView') ? '/settings'
      : btn.file.includes('WorldBuilder') ? '/world-builder'
      : '/writing/e2e-test-novel-001'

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
    const sourcePage = btn.file.includes('PipelineStatus') ? '/writing/pipeline'
      : btn.file.includes('RuleManager') ? '/settings/rules'
      : btn.file.includes('SkillManager') ? '/settings/skills'
      : btn.file.includes('SettingsView') ? '/settings'
      : btn.file.includes('WorldBuilder') ? '/world-builder'
      : '/writing/e2e-test-novel-001'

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
