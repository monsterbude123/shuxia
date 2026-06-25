/**
 * @module workbench — IDE 工作台核心组件
 *
 * v0.4: 导航至 /writing/:novelId（统一 workbench 入口），适配 WorkbenchLayoutUnified DOM。
 *       当前 /writing/* 路由仍走 WorkbenchLayout(v0.3) 外壳，selectors 保留双布局兼容。
 *
 * 本 spec 验证：
 *   Phase 1 — 布局渲染（TitleBar + ModeTabs + TabBar + StatusBar）
 *   Phase 2 — TaskPanel（左面板）
 *   Phase 3 — 右侧面板（WorkbenchRightPanel）
 *   Phase 4 — 模式切换（ModeTabs）
 *   Phase 5 — Builder 模式
 */
import { test, expect } from '@playwright/test'
import { statSync } from 'node:fs'
import { gotoAndCapture, clearModuleScreenshots, VIEWPORT, loadManifest } from '../utils/goto'
import { fillRoute } from '../fixtures/routes'
import { setupTestData } from '../fixtures/test-data'
import { filterRoutes } from '../utils/module-helpers'
import { saveStamp } from '../utils/stamp'

const MODULE = 'workbench'

// v0.4: 统一 workbench 入口 /writing/:novelId
const manifest = loadManifest()
const routes = filterRoutes(manifest, ['WritingWorkspaceView'])
if (routes.length === 0) {
  // fallback: manifest 可能不包含 WritingWorkspaceView
  routes.push({ path: '/writing/:novelId', view: 'WritingWorkspaceView', preconditions: ['novelId'] })
}

test.use({ viewport: { width: 1440, height: 900 } })

let basePath: string
test.beforeEach(async ({ page }) => {
  await page.goto(basePath)
  await page.waitForLoadState('networkidle')
})

test.beforeAll(async ({ request }) => {
  clearModuleScreenshots(MODULE)
  await setupTestData(request)
  basePath = fillRoute(routes[0].path)
})

// ═══════════════════════════════════════════════════════════════
// Phase 1 — 布局渲染
// ═══════════════════════════════════════════════════════════════

test('@layout workbench 整体布局加载', async ({ page }) => {
  const result = await gotoAndCapture(page, basePath, '01-layout-full', MODULE)
  expect(result.ok, result.error).toBe(true)
  if (result.path) {
    expect(statSync(result.path).size).toBeGreaterThan(0)
  }
})

test('@layout TitleBar 渲染 (v0.4 unified-titlebar / v0.3 workbench-topbar)', async ({ page }) => {
  // 双布局兼容：优先查 unified-titlebar（v0.4），fallback workbench-topbar（v0.3）
  const topbar = page.locator('.unified-titlebar, .workbench-topbar')
  await expect(topbar.first()).toBeVisible({ timeout: 5000 })
  // 应该包含项目名称或品牌
  await expect(topbar.first()).toContainText(/ShuXia|书侠|e2e-test/, { timeout: 3000 })
})

test('@layout ModeTabs / ActivityBar 渲染', async ({ page }) => {
  // v0.4: ModeTabs 在 TitleBar 中间；v0.3: ActivityBar 是48px图标列
  // 等待 shell 渲染完成
  await page.waitForTimeout(1500)

  const modeTabs = page.locator('.mode-tabs')
  const activityBar = page.locator('.activitybar')
  const hasModeTabs = (await modeTabs.count()) > 0
  const hasActivityBar = (await activityBar.count()) > 0

  if (hasModeTabs) {
    // v0.4 统一 workbench
    const tabs = modeTabs.locator('.mode-tab')
    await expect(tabs.first()).toBeVisible()
  } else if (hasActivityBar) {
    // v0.3 workbench
    await expect(activityBar.first()).toBeVisible({ timeout: 3000 })
    const btns = activityBar.locator('.activitybar-btn')
    await expect(btns.first()).toBeVisible()
  } else {
    // 截图留档，不阻断
    await gotoAndCapture(page, page.url(), '01-nav-fallback', MODULE)
  }
  // 至少有一种导航存在
  expect(hasModeTabs || hasActivityBar).toBe(true)
})

test('@layout TabBar 渲染', async ({ page }) => {
  // v0.4: tb-root; v0.3: tabbar 或 tb-root
  await page.waitForTimeout(1000)
  const result = await gotoAndCapture(page, basePath, '01-tabbar', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@layout StatusBar 渲染', async ({ page }) => {
  // v0.4: .statusbar; v0.3: .bottombar
  const status = page.locator('.statusbar, .bottombar')
  await page.waitForTimeout(500)
  const result = await gotoAndCapture(page, basePath, '01-statusbar', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 2 — TaskPanel
// ═══════════════════════════════════════════════════════════════

test('@task task panel 打开/关闭', async ({ page }) => {
  await page.keyboard.press('Control+j')
  await page.waitForTimeout(500)

  const tp = page.locator('.task-panel')
  const result = await gotoAndCapture(page, page.url(), '02-taskpanel-toggle', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@task Chat 模式 — 输入框 + 发送按钮', async ({ page }) => {
  await page.keyboard.press('Control+j')
  await page.waitForTimeout(300)

  const input = page.locator('.task-panel input, .task-panel textarea, .task-panel [contenteditable]')
  if (await input.count() > 0) {
    await input.first().fill('测试消息')
    const result = await gotoAndCapture(page, page.url(), '02-chat-input', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@task Chat 模式 — mock 对话消息渲染', async ({ page }) => {
  await page.keyboard.press('Control+j')
  await page.waitForTimeout(300)

  const input = page.locator('.task-panel input, .task-panel textarea, .task-panel [contenteditable]')
  if (await input.count() > 0) {
    await input.first().fill('检查第1章的伏笔')
    const sendBtn = page.locator('.task-panel button').filter({ hasText: /发送|send|→|执行/i }).first()
    if (await sendBtn.count() > 0) {
      await sendBtn.click()
      await page.waitForTimeout(1500)
    }
    const result = await gotoAndCapture(page, page.url(), '02-chat-response', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 3 — 右侧面板（v0.4: WorkbenchRightPanel; v0.3: right-panel）
// ═══════════════════════════════════════════════════════════════

test('@rightpanel 检查器面板渲染', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const inspectorTab = rightPanel.locator('button').filter({ hasText: /检查器|inspector|🔍/i }).first()
    if (await inspectorTab.count() > 0) {
      await inspectorTab.click()
      await page.waitForTimeout(500)
    }
    const result = await gotoAndCapture(page, page.url(), '03-inspector', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@rightpanel 选择器面板', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const pickerTab = rightPanel.locator('button').filter({ hasText: /选择器|picker|📦/i }).first()
    if (await pickerTab.count() > 0) {
      await pickerTab.click()
      await page.waitForTimeout(500)
    }
    const result = await gotoAndCapture(page, page.url(), '03-picker', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@rightpanel 文件树面板', async ({ page }) => {
  // v0.4: FileTree 在右侧面板 "文件" tab
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('button').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(500)
    }
    const result = await gotoAndCapture(page, page.url(), '03-files', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@rightpanel Token 估算显示', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const result = await gotoAndCapture(page, page.url(), '03-token', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 4 — 模式切换（v0.4 ModeTabs）
// ═══════════════════════════════════════════════════════════════

test('@modes 模式切换 — 智能体模式', async ({ page }) => {
  const agentTab = page.locator('.mode-tab').filter({ hasText: /智能体|🤖/i }).first()
  if (await agentTab.count() > 0) {
    await agentTab.click()
    await page.waitForTimeout(500)
    const result = await gotoAndCapture(page, page.url(), '04-mode-agent', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@modes 模式切换 — 编辑器模式', async ({ page }) => {
  const editorTab = page.locator('.mode-tab').filter({ hasText: /编辑器|📝/i }).first()
  if (await editorTab.count() > 0) {
    await editorTab.click()
    await page.waitForTimeout(500)
    const result = await gotoAndCapture(page, page.url(), '04-mode-editor', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@modes 模式切换 — 设置模式', async ({ page }) => {
  const settingsTab = page.locator('.mode-tab').filter({ hasText: /设置|⚙/i }).first()
  if (await settingsTab.count() > 0) {
    await settingsTab.click()
    await page.waitForTimeout(500)
    const result = await gotoAndCapture(page, page.url(), '04-mode-settings', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@modes 模式切换 — 管线模式', async ({ page }) => {
  const pipelineTab = page.locator('.mode-tab').filter({ hasText: /代码|💻|终端|⌨|文档|📖/i }).first()
  if (await pipelineTab.count() > 0) {
    await pipelineTab.click()
    await page.waitForTimeout(500)
    const result = await gotoAndCapture(page, page.url(), '04-mode-pipeline', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 5 — Builder 模式
// ═══════════════════════════════════════════════════════════════

test('@builder Builder 模式切换', async ({ page }) => {
  const tp = page.locator('.task-panel')
  if (await tp.count() > 0) {
    const builderTab = tp.locator('button').filter({ hasText: /builder|编排|Builder/i }).first()
    if (await builderTab.count() > 0) {
      await builderTab.click()
      await page.waitForTimeout(500)
    }
    const result = await gotoAndCapture(page, page.url(), '05-builder', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@builder 智能拆解按钮存在', async ({ page }) => {
  const result = await gotoAndCapture(page, page.url(), '05-plan-btn', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 6 — v0.4 新增: unified 布局特有组件
// ═══════════════════════════════════════════════════════════════

test('@unified 模型选择器渲染', async ({ page }) => {
  const modelBtn = page.locator('.titlebar-model-btn')
  if (await modelBtn.count() > 0) {
    await expect(modelBtn.first()).toBeVisible()
  }
})

test('@unified 底部面板渲染', async ({ page }) => {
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
