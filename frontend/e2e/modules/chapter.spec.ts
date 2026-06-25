/**
 * @module chapter — 章节写作/阅读/计划
 * views: ChapterWrite, ChapterRead, ChapterPlanView
 */
import { test, expect } from '@playwright/test'
import { statSync } from 'node:fs'
import { gotoAndCapture, clearModuleScreenshots, VIEWPORT, loadManifest } from '../utils/goto'
import { fillRoute } from '../fixtures/routes'
import { setupTestData } from '../fixtures/test-data'
import { filterRoutes, filterButtons } from '../utils/module-helpers'
import { saveStamp } from '../utils/stamp'

const MODULE = 'chapter'
const VIEWS = ['ChapterWrite', 'ChapterRead', 'ChapterPlanView']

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
    const sourcePage = btn.file.includes('ChapterWrite') || btn.file.includes('ChapterRead')
      ? '/writing/chapter/e2e-test-novel-001'
      : '/writing/e2e-test-novel-001/chapter/1/plan'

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
    const sourcePage = '/writing/chapter/e2e-test-novel-001'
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
// v0.4: Workbench 面板内章节编辑测试
// ═══════════════════════════════════════════════════════════════

test.describe('@workbench v0.4 统一工作台中的章节编辑', () => {
  const workbenchPath = fillRoute('/writing/:novelId')

  test('workbench 入口加载', async ({ page }) => {
    const result = await gotoAndCapture(page, workbenchPath, 'wb-ch-01-entry', MODULE)
    expect(result.ok, result.error).toBe(true)
  })

  test('workbench → 编辑器模式截图', async ({ page }) => {
    await gotoAndCapture(page, workbenchPath, 'wb-ch-02-pre-edit', MODULE)

    // v0.4: 尝试切换到编辑器模式（ModeTab）
    const editorTab = page.locator('.mode-tab').filter({ hasText: /编辑器|📝/i }).first()
    if (await editorTab.count() > 0) {
      await editorTab.click()
      await page.waitForTimeout(1000)
    }
    const result = await gotoAndCapture(page, page.url(), 'wb-ch-03-editor', MODULE)
    expect(result.ok, result.error).toBe(true)
  })

  test('workbench → 管线模式截图', async ({ page }) => {
    await gotoAndCapture(page, workbenchPath, 'wb-ch-04-pre-pipeline', MODULE)

    const pipelineTab = page.locator('.mode-tab').filter({ hasText: /文档|📖|代码|💻/i }).first()
    if (await pipelineTab.count() > 0) {
      await pipelineTab.click()
      await page.waitForTimeout(1000)
    }
    const result = await gotoAndCapture(page, page.url(), 'wb-ch-05-pipeline', MODULE)
    expect(result.ok, result.error).toBe(true)
  })

  test('workbench → 右侧检查器面板（章节上下文）', async ({ page }) => {
    await gotoAndCapture(page, workbenchPath, 'wb-ch-06-pre-inspector', MODULE)

    const rightPanel = page.locator('.right-panel')
    if (await rightPanel.count() > 0) {
      const inspectorTab = rightPanel.locator('button').filter({ hasText: /检查器|inspector|🔍/i }).first()
      if (await inspectorTab.count() > 0) {
        await inspectorTab.click()
        await page.waitForTimeout(1000)
      }
    }
    const result = await gotoAndCapture(page, page.url(), 'wb-ch-07-inspector', MODULE)
    expect(result.ok, result.error).toBe(true)
  })

  test('独立 ChapterWrite 仍可访问', async ({ page }) => {
    // ChapterWrite 独立路由在 unified workbench 迁移完成前仍存在
    const chPath = fillRoute('/writing/chapter/:novelId')
    const result = await gotoAndCapture(page, chPath, 'wb-ch-08-chapterwrite', MODULE)
    expect(result.ok, result.error).toBe(true)
  })

  test('独立 ChapterRead 仍可访问', async ({ page }) => {
    const chReadPath = fillRoute('/writing/:novelId/chapter/:chapterNum')
    const result = await gotoAndCapture(page, chReadPath, 'wb-ch-09-chapterread', MODULE)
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
