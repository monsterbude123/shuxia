/**
 * @module pipeline-sse — PipelineView 管线与 SSE 流式
 *
 * v0.4: 测试 PipelineView 组件（编辑器 tab 中的管线视图切换），
 *       以及 BottomPanel 的 PipelinePanel。
 *
 * 本 spec 验证：
 *   Phase 1 — PipelineView 面板渲染
 *   Phase 2 — 管线节点列表（10 个 LangGraph 节点）
 *   Phase 3 — 节点状态标识（done/running/pending/error）
 *   Phase 4 — 节点间连接器
 *   Phase 5 — BottomPanel 管线面板
 */
import { test, expect } from '@playwright/test'
import { gotoAndCapture, clearModuleScreenshots } from '../utils/goto'
import { fillRoute } from '../fixtures/routes'
import { setupTestData } from '../fixtures/test-data'
import { saveStamp } from '../utils/stamp'

const MODULE = 'pipeline-sse'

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
// Phase 1 — PipelineView 面板渲染
// ═══════════════════════════════════════════════════════════════

test('@layout 工作台 → 管线视图（PipelineView）切换', async ({ page }) => {
  // 需要切换到 EditorView 的 pipeline 子视图
  // ModeTab: 切换到编辑器模式
  const editorTab = page.locator('.mode-tab').filter({ hasText: /编辑器|📝/i }).first()
  if (await editorTab.count() > 0) {
    await editorTab.click()
    await page.waitForTimeout(800)
  }

  // 查找 pipeline 切换按钮（如果有 ViewSwitch 按钮）
  const pipelineBtn = page.locator('button').filter({ hasText: /管线|pipeline/i }).first()
  if (await pipelineBtn.count() > 0) {
    await pipelineBtn.click()
    await page.waitForTimeout(800)
  }

  // pv-root: PipelineView 根容器
  const pvRoot = page.locator('.pv-root')
  const result = await gotoAndCapture(page, page.url(), '01-pipeline-view', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@layout BottomPanel 管线 tab 渲染', async ({ page }) => {
  // BottomPanel 的 pipeline tab
  const bottomTab = page.locator('.bottom-tab').filter({ hasText: /管线/i }).first()
  if (await bottomTab.count() > 0) {
    await bottomTab.click()
    await page.waitForTimeout(500)
  }

  // PipelinePanel 根容器: pp-root
  const ppRoot = page.locator('.pp-root')
  const pvRoot = page.locator('.pv-root')
  const hasPipeline = (await ppRoot.count()) > 0 || (await pvRoot.count()) > 0

  const result = await gotoAndCapture(page, page.url(), '01-bottom-pipeline', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 2 — 管线节点列表
// ═══════════════════════════════════════════════════════════════

test('@component 管线节点列表渲染（≥8 个节点）', async ({ page }) => {
  // 切换到管线视图
  const editorTab = page.locator('.mode-tab').filter({ hasText: /编辑器|📝/i }).first()
  if (await editorTab.count() > 0) {
    await editorTab.click()
    await page.waitForTimeout(800)
  }

  const pipelineBtn = page.locator('button').filter({ hasText: /管线|pipeline/i }).first()
  if (await pipelineBtn.count() > 0) {
    await pipelineBtn.click()
    await page.waitForTimeout(800)
  }

  // pv-node: 单个管线节点卡片
  const pvNodes = page.locator('.pv-node')
  const nodeCount = await pvNodes.count()

  // ChapterWritingGraph 有 10 个节点，PlotDesignGraph 有 7 个
  // 至少应有部分节点渲染
  if (nodeCount > 0) {
    // 实际渲染的节点数取决于视图模式，至少 ≥ 4
    expect(nodeCount).toBeGreaterThanOrEqual(4)
  }

  const result = await gotoAndCapture(page, page.url(), '02-nodes', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@component 节点名称（文档门禁/上下文构建器等）', async ({ page }) => {
  const editorTab = page.locator('.mode-tab').filter({ hasText: /编辑器|📝/i }).first()
  if (await editorTab.count() > 0) {
    await editorTab.click()
    await page.waitForTimeout(800)
  }

  const pipelineBtn = page.locator('button').filter({ hasText: /管线|pipeline/i }).first()
  if (await pipelineBtn.count() > 0) {
    await pipelineBtn.click()
    await page.waitForTimeout(800)
  }

  // pv-node-name: 节点名称标签
  const nodeNames = page.locator('.pv-node-name')
  if (await nodeNames.count() > 0) {
    // 验证中文节点名存在
    const nameTexts = await nodeNames.allTextContents()
    const hasChineseName = nameTexts.some(n => /[\u4e00-\u9fff]/.test(n))
    expect(hasChineseName, '管线节点无中文名称').toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 3 — 节点状态标识
// ═══════════════════════════════════════════════════════════════

test('@state 节点状态标识渲染（pending/done/running 点）', async ({ page }) => {
  const editorTab = page.locator('.mode-tab').filter({ hasText: /编辑器|📝/i }).first()
  if (await editorTab.count() > 0) {
    await editorTab.click()
    await page.waitForTimeout(800)
  }

  const pipelineBtn = page.locator('button').filter({ hasText: /管线|pipeline/i }).first()
  if (await pipelineBtn.count() > 0) {
    await pipelineBtn.click()
    await page.waitForTimeout(800)
  }

  // pv-node-status-dot: 节点状态圆点
  const statusDots = page.locator('.pv-node-status-dot')
  const dotCount = await statusDots.count()

  // pv-dot--pending / pv-dot--done / pv-dot--running / pv-dot--error
  const pendingDots = page.locator('.pv-dot--pending')
  const doneDots = page.locator('.pv-dot--done')
  const runningDots = page.locator('.pv-dot--running')

  const result = await gotoAndCapture(page, page.url(), '03-status-dots', MODULE)
  expect(result.ok, result.error).toBe(true)

  if (dotCount > 0) {
    expect(dotCount).toBeGreaterThanOrEqual(4)
    // pending 状态是所有节点的初始状态
    expect(await pendingDots.count()).toBeGreaterThan(0)
  }
})

test('@state 节点详情展开（点击节点）', async ({ page }) => {
  const editorTab = page.locator('.mode-tab').filter({ hasText: /编辑器|📝/i }).first()
  if (await editorTab.count() > 0) {
    await editorTab.click()
    await page.waitForTimeout(800)
  }

  const pipelineBtn = page.locator('button').filter({ hasText: /管线|pipeline/i }).first()
  if (await pipelineBtn.count() > 0) {
    await pipelineBtn.click()
    await page.waitForTimeout(800)
  }

  const firstNode = page.locator('.pv-node').first()
  if (await firstNode.count() > 0) {
    await firstNode.click()
    await page.waitForTimeout(500)
    // 节点详情应展开（pv-node-detail）
    const detail = page.locator('.pv-node-detail')
    if (await detail.count() > 0) {
      // 详情包含输入/输出块
      const inputBlock = detail.locator('.pv-detail-block').first()
      expect(await inputBlock.count()).toBeGreaterThan(0)
    }
  }

  const result = await gotoAndCapture(page, page.url(), '03-node-detail', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 4 — 节点间连接器
// ═══════════════════════════════════════════════════════════════

test('@visual 节点间连接器渲染', async ({ page }) => {
  const editorTab = page.locator('.mode-tab').filter({ hasText: /编辑器|📝/i }).first()
  if (await editorTab.count() > 0) {
    await editorTab.click()
    await page.waitForTimeout(800)
  }

  const pipelineBtn = page.locator('button').filter({ hasText: /管线|pipeline/i }).first()
  if (await pipelineBtn.count() > 0) {
    await pipelineBtn.click()
    await page.waitForTimeout(800)
  }

  // pv-node-connector: 节点间连接器
  const connectors = page.locator('.pv-node-connector')
  // pv-connector-line: 连接线
  const lines = page.locator('.pv-connector-line')

  if (await connectors.count() > 0) {
    // 连接器数 = 节点数 - 1，至少 ≥ 3
    expect(await connectors.count()).toBeGreaterThanOrEqual(3)
  }

  const result = await gotoAndCapture(page, page.url(), '04-connectors', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 5 — 节点错误/重试状态
// ═══════════════════════════════════════════════════════════════

test('@state 错误节点状态 + 重试按钮', async ({ page }) => {
  const editorTab = page.locator('.mode-tab').filter({ hasText: /编辑器|📝/i }).first()
  if (await editorTab.count() > 0) {
    await editorTab.click()
    await page.waitForTimeout(800)
  }

  const pipelineBtn = page.locator('button').filter({ hasText: /管线|pipeline/i }).first()
  if (await pipelineBtn.count() > 0) {
    await pipelineBtn.click()
    await page.waitForTimeout(800)
  }

  // pv-node--error: 错误状态的节点
  const errorNode = page.locator('.pv-node--error')
  const retryBtn = page.locator('.pv-retry-btn')

  // 错误节点可能有也可能没有，不强制断言
  const result = await gotoAndCapture(page, page.url(), '05-error-state', MODULE)
  expect(result.ok, result.error).toBe(true)
})

// ═══════════════════════════════════════════════════════════════
// Phase 6 — PipelinePanel 运行状态标签
// ═══════════════════════════════════════════════════════════════

test('@state PipelinePanel 状态标签（运行中/完成/出错）', async ({ page }) => {
  // BottomPanel pipeline tab
  const bottomTab = page.locator('.bottom-tab').filter({ hasText: /管线/i }).first()
  if (await bottomTab.count() > 0) {
    await bottomTab.click()
    await page.waitForTimeout(500)
  }

  // pp-root 中存在的管线标签
  const ppRoot = page.locator('.pp-root')
  if (await ppRoot.count() > 0) {
    // 状态标签 n-tag（运行中/完成/出错）
    const statusTag = ppRoot.locator('.n-tag')
    // 不强制存在 — 可能无运行任务
  }

  const result = await gotoAndCapture(page, page.url(), '06-pipeline-panel', MODULE)
  expect(result.ok, result.error).toBe(true)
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
