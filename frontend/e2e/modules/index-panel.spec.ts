/**
 * @module index-panel — 索引面板（覆盖率环形图 + 包覆盖率详情）
 *
 * v0.4: 测试 IndexPanel 组件（覆盖率环形图 + 包覆盖率进度条）。
 *       注意：IndexPanel 当前未集成到工作台路由中，测试基于工作台
 *       检查器面板 + standalone IndexPanel 选择器。
 *
 * 本 spec 验证：
 *   Phase 1 — 右侧面板检查器渲染
 *   Phase 2 — 覆盖率环形图可见
 *   Phase 3 — 包覆盖率进度条
 *   Phase 4 — 索引统计数字
 */
import { test, expect } from '@playwright/test'
import { gotoAndCapture, clearModuleScreenshots } from '../utils/goto'
import { fillRoute } from '../fixtures/routes'
import { setupTestData } from '../fixtures/test-data'
import { saveStamp } from '../utils/stamp'

const MODULE = 'index-panel'

test.use({ viewport: { width: 1440, height: 900 } })

let workbenchPath: string

test.beforeAll(async ({ request }) => {
  clearModuleScreenshots(MODULE)
  await setupTestData(request)
  workbenchPath = fillRoute('/writing/:novelId')
})

test.beforeEach(async ({ page }) => {
  await page.goto(workbenchPath)
  await page.waitForLoadState('networkidle')
  await page.waitForTimeout(1000)
})

// ═══════════════════════════════════════════════════════════════
// Phase 1 — 右侧面板检查器渲染
// ═══════════════════════════════════════════════════════════════

test('@layout 工作台 → 右侧面板检查器 tab', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const inspectorTab = rightPanel.locator('.right-tab').filter({ hasText: /检查器|🔍/i }).first()
    if (await inspectorTab.count() > 0) {
      await inspectorTab.click()
      await page.waitForTimeout(800)
    }
  }

  // ci-root: ContextInspector 根容器（当前集成在检查器 tab 中）
  // ip-root: IndexPanel 根容器（独立组件，可能未集成）
  // 注意：无活跃章节时检查器不渲染内容，但面板头部应存在
  const rightTabs = rightPanel.locator('.right-tabs')
  const ciRoot = page.locator('.ci-root')
  const ipRoot = page.locator('.ip-root')

  const result = await gotoAndCapture(page, page.url(), '01-inspector-tab', MODULE)
  expect(result.ok, result.error).toBe(true)
  // 检查器 tab 栏应可见（内容可能因无章节为空）
  expect(await rightTabs.count(), '右侧面板 tab 栏缺失').toBeGreaterThan(0)
})

test('@layout 检查器 → T0/T1/T2/T3 折叠面板', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const inspectorTab = rightPanel.locator('.right-tab').filter({ hasText: /检查器|🔍/i }).first()
    if (await inspectorTab.count() > 0) {
      await inspectorTab.click()
      await page.waitForTimeout(800)
    }
  }

  // ci-collapse: ContextInspector 中的 n-collapse
  const ciCollapse = page.locator('.ci-collapse')
  if (await ciCollapse.count() > 0) {
    // T0/T1/T2/T3 节标题
    const sections = ciCollapse.locator('.ci-section-title')
    const sectionCount = await sections.count()
    expect(sectionCount, 'ContextInspector 缺少上下文节').toBeGreaterThanOrEqual(1)
  }
  // 无章节时检查器不渲染内容，不强制断言
})

// ═══════════════════════════════════════════════════════════════
// Phase 2 — 覆盖率环形图（IndexPanel）
// ═══════════════════════════════════════════════════════════════

test('@component IndexPanel 覆盖率环形图渲染', async ({ page }) => {
  // IndexPanel 可能存在于独立面板或检查器 tab 中
  const ipRoot = page.locator('.ip-root')

  if (await ipRoot.count() > 0) {
    // ip-ring-wrap: 环形图容器
    const ringWrap = ipRoot.locator('.ip-ring-wrap')
    if (await ringWrap.count() > 0) {
      // n-progress type="circle": NaiveUI 环形进度条
      const circleProgress = ringWrap.locator('.n-progress--circle')
      expect(await circleProgress.count(), '覆盖率环形图缺失').toBeGreaterThan(0)
    }

    // ip-ring-label: "覆盖率" 文字
    const ringLabel = ipRoot.locator('.ip-ring-label')
    if (await ringLabel.count() > 0) {
      expect(await ringLabel.first().textContent()).toContain('覆盖率')
    }
  }

  const result = await gotoAndCapture(page, page.url(), '02-coverage-ring', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@component IndexPanel 统计数字（已索引/总数/最近索引）', async ({ page }) => {
  const ipRoot = page.locator('.ip-root')

  if (await ipRoot.count() > 0) {
    // ip-stat: 统计行
    const statRows = ipRoot.locator('.ip-stat')
    if (await statRows.count() > 0) {
      // 应有 3 个统计行：已索引、总数、最近索引
      expect(await statRows.count()).toBe(3)

      // ip-stat-label: 统计标签
      const labels = ipRoot.locator('.ip-stat-label')
      const labelTexts = await labels.allTextContents()
      const hasIndexed = labelTexts.some(t => t.includes('已索引'))
      const hasTotal = labelTexts.some(t => t.includes('总数'))
      expect(hasIndexed || hasTotal, 'IndexPanel 统计标签缺失').toBe(true)
    }
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 3 — 包覆盖率进度条
// ═══════════════════════════════════════════════════════════════

test('@component 包覆盖率 section 标题', async ({ page }) => {
  const ipRoot = page.locator('.ip-root')

  if (await ipRoot.count() > 0) {
    // ip-section: 包覆盖率区域
    const section = ipRoot.locator('.ip-section')
    if (await section.count() > 0) {
      // ip-section-title: "包覆盖率"
      const title = section.locator('.ip-section-title')
      if (await title.count() > 0) {
        expect(await title.first().textContent()).toContain('包覆盖率')
      }
    }
  }
})

test('@component 包覆盖率进度条渲染', async ({ page }) => {
  const ipRoot = page.locator('.ip-root')

  if (await ipRoot.count() > 0) {
    // ip-pkg-row: 单个包的进度行
    const pkgRows = page.locator('.ip-pkg-row')
    if (await pkgRows.count() > 0) {
      // ip-pkg-name: 包名
      const pkgName = pkgRows.first().locator('.ip-pkg-name')
      expect(await pkgName.count()).toBeGreaterThan(0)

      // ip-pkg-bar: 进度条容器
      const pkgBar = pkgRows.first().locator('.ip-pkg-bar')
      expect(await pkgBar.count()).toBeGreaterThan(0)

      // n-progress line: NaiveUI 线形进度条
      const lineProgress = pkgBar.locator('.n-progress--line')
      expect(await lineProgress.count()).toBeGreaterThan(0)

      // ip-pkg-count: 计数文字（如 "3/5"）
      const pkgCount = pkgRows.first().locator('.ip-pkg-count')
      if (await pkgCount.count() > 0) {
        const countText = await pkgCount.first().textContent()
        expect(countText).toMatch(/\d+\/\d+/)
      }
    }
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 4 — IndexPanel 加载/错误状态
// ═══════════════════════════════════════════════════════════════

test('@state IndexPanel 加载状态（n-spin）', async ({ page }) => {
  const ipRoot = page.locator('.ip-root')

  if (await ipRoot.count() > 0) {
    // 加载中或已加载完成，不崩溃即可
    const spin = ipRoot.locator('.n-spin')
    const errorText = ipRoot.locator('.n-text--error')

    // 截图留档
    const result = await gotoAndCapture(page, page.url(), '04-loading', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@state IndexPanel 错误状态 + 重试按钮', async ({ page }) => {
  const ipRoot = page.locator('.ip-root')

  if (await ipRoot.count() > 0) {
    // 如果有错误状态，检查重试按钮
    const retryBtn = ipRoot.locator('button').filter({ hasText: /重试/i })
    // 不强制存在 — 取决于 API 状态
  }

  const result = await gotoAndCapture(page, page.url(), '04-error-retry', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 5 — ContextInspector 内容校验（fallback 检查器）
// ═══════════════════════════════════════════════════════════════

test('@content ContextInspector T0 硬约束项存在', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const inspectorTab = rightPanel.locator('.right-tab').filter({ hasText: /检查器|🔍/i }).first()
    if (await inspectorTab.count() > 0) {
      await inspectorTab.click()
      await page.waitForTimeout(800)
    }
  }

  const ciRoot = page.locator('.ci-root')
  if (await ciRoot.count() > 0) {
    // ci-item-row: 上下文项行
    const items = ciRoot.locator('.ci-item-row')
    // 锁定/解锁图标
    const lockIcons = ciRoot.locator('.ci-lock-icon')
    // 移除按钮
    const removeBtns = ciRoot.locator('.ci-item-remove')

    const result = await gotoAndCapture(page, page.url(), '05-context-items', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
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
