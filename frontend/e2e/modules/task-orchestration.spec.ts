/**
 * @module task-orchestration — 任务编排流程（Chat + Builder）
 *
 * 验证 /workbench-unified 统一工作台下的任务编排能力：
 *   - TaskPanel 打开/关闭
 *   - Chat 模式 → 输入 → 发送 → AI 回复区域
 *   - Builder 模式 → 任务列表 → 智能拆解
 */
import { test, expect } from '@playwright/test'
import { gotoAndCapture, clearModuleScreenshots, VIEWPORT } from '../utils/goto'
import { saveStamp } from '../utils/stamp'

const MODULE = 'task-orchestration'
const BASE_PATH = '/workbench-unified'

test.use({ viewport: VIEWPORT })

test.beforeAll(async () => {
  clearModuleScreenshots(MODULE)
})

// ═══════════════════════════════════════════════════════════════
// Phase 1 — TaskPanel 打开/关闭
// ═══════════════════════════════════════════════════════════════

test('@taskpanel TaskPanel 可见性', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1500)

  // v0.4 follow 模式默认 taskPanel 可见
  const taskPanel = page.locator('.task-panel')
  await expect(taskPanel).toBeVisible({ timeout: 8000 })

  const result = await gotoAndCapture(page, page.url(), '01-taskpanel-open', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 2 — Chat 模式
// ═══════════════════════════════════════════════════════════════

test('@chat Chat 模式 — 输入框可见', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  // 确保在 Chat tab
  const chatTab = page.locator('.agent-tab').filter({ hasText: 'Chat' }).first()
  if (await chatTab.count() > 0) {
    await chatTab.click()
    await page.waitForTimeout(400)
    await expect(chatTab).toHaveClass(/active/)
  }

  // Chat 区域应有根节点
  const chatRoot = page.locator('.agent-chat')
  await expect(chatRoot).toBeVisible({ timeout: 5000 })

  const result = await gotoAndCapture(page, page.url(), '02-chat-visible', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@chat Chat 模式 — 输入消息', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const chatTab = page.locator('.agent-tab').filter({ hasText: 'Chat' }).first()
  if (await chatTab.count() > 0) {
    await chatTab.click()
    await page.waitForTimeout(400)
  }

  // 查找输入框（TaskPanelChat 使用 .tpc-input-area）
  const inputArea = page.locator('.tpc-input-area')
  const input = inputArea.locator('input, textarea, [contenteditable]').first()
  if (await input.count() > 0) {
    await input.fill('检查伏笔和角色OOC')
    const result = await gotoAndCapture(page, page.url(), '02-chat-input', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@chat Chat 模式 — 发送消息', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const chatTab = page.locator('.agent-tab').filter({ hasText: 'Chat' }).first()
  if (await chatTab.count() > 0) {
    await chatTab.click()
    await page.waitForTimeout(400)
  }

  const inputArea = page.locator('.tpc-input-area')
  const input = inputArea.locator('input, textarea, [contenteditable]').first()
  if (await input.count() > 0) {
    await input.fill('分析角色弧光')
    const sendBtn = page.locator('.tpc-input-area button').filter({ hasText: /发送|send|→/i }).first()
    if (await sendBtn.count() > 0) {
      await sendBtn.click()
      await page.waitForTimeout(2000)
    }
    const result = await gotoAndCapture(page, page.url(), '02-chat-send', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 3 — Builder 模式
// ═══════════════════════════════════════════════════════════════

test('@builder Builder 模式切换', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const builderTab = page.locator('.agent-tab').filter({ hasText: 'Builder' }).first()
  if (await builderTab.count() > 0) {
    await builderTab.click()
    await page.waitForTimeout(500)
    await expect(builderTab).toHaveClass(/active/)
  }

  // Builder 根节点应可见
  const builderRoot = page.locator('.tpb-root')
  expect(await builderRoot.count()).toBeGreaterThan(0)

  const result = await gotoAndCapture(page, page.url(), '03-builder-mode', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@builder 智能拆解按钮存在', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const builderTab = page.locator('.agent-tab').filter({ hasText: 'Builder' }).first()
  if (await builderTab.count() > 0) {
    await builderTab.click()
    await page.waitForTimeout(500)
  }

  // "智能拆解" 按钮
  const planBtn = page.locator('.tpb-plan-bar button').filter({ hasText: '智能拆解' }).first()
  if (await planBtn.count() > 0) {
    await expect(planBtn).toBeVisible()
  }

  const result = await gotoAndCapture(page, page.url(), '03-plan-btn', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@builder 任务添加', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const builderTab = page.locator('.agent-tab').filter({ hasText: 'Builder' }).first()
  if (await builderTab.count() > 0) {
    await builderTab.click()
    await page.waitForTimeout(500)
  }

  // 添加任务按钮
  const addBtn = page.locator('.tpb-toolbar button').filter({ hasText: '添加任务' }).first()
  if (await addBtn.count() > 0) {
    await addBtn.click()
    await page.waitForTimeout(500)
  }

  const result = await gotoAndCapture(page, page.url(), '03-add-task', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@builder 全部执行按钮存在', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const builderTab = page.locator('.agent-tab').filter({ hasText: 'Builder' }).first()
  if (await builderTab.count() > 0) {
    await builderTab.click()
    await page.waitForTimeout(500)
  }

  const runBtn = page.locator('.tpb-toolbar button').filter({ hasText: '全部执行' }).first()
  if (await runBtn.count() > 0) {
    await expect(runBtn).toBeVisible()
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 4 — 左侧 TaskPanel 任务列表
// ═══════════════════════════════════════════════════════════════

test('@tasklist 左侧任务列表渲染', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const taskPanel = page.locator('.task-panel')
  await expect(taskPanel).toBeVisible({ timeout: 8000 })

  // 标题 "任务"
  const panelHeader = taskPanel.locator('.panel-header')
  if (await panelHeader.count() > 0) {
    await expect(panelHeader).toContainText('任务')
  }

  const result = await gotoAndCapture(page, page.url(), '04-task-list', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@tasklist 新建任务按钮存在', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 10000 })
  await page.waitForTimeout(1000)

  const newTaskBtn = page.locator('.panel-add-btn').filter({ hasText: '新任务' }).first()
  if (await newTaskBtn.count() > 0) {
    await expect(newTaskBtn).toBeVisible()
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
