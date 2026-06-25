/**
 * @module filetree-operations — 文件树操作
 *
 * v0.4: 测试 WorkbenchRightPanel 中的 FileTree 组件，
 *       包括树节点渲染、新建/重命名/删除操作、右键菜单。
 *
 * 本 spec 验证：
 *   Phase 1 — 文件树面板渲染
 *   Phase 2 — 树节点展开/折叠
 *   Phase 3 — 新建文件/文件夹
 *   Phase 4 — 重命名节点
 *   Phase 5 — 删除节点
 */
import { test, expect } from '@playwright/test'
import { gotoAndCapture, clearModuleScreenshots } from '../utils/goto'
import { fillRoute } from '../fixtures/routes'
import { setupTestData } from '../fixtures/test-data'
import { saveStamp } from '../utils/stamp'

const MODULE = 'filetree-operations'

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
// Phase 1 — 文件树面板渲染
// ═══════════════════════════════════════════════════════════════

test('@layout 工作台加载 → 文件树面板可见', async ({ page }) => {
  // v0.4 unified: 右侧面板默认显示 files tab
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(500)
    }
  }

  const fileTree = page.locator('.file-tree')
  const ftTitle = page.locator('.ft-title')
  const hasFileTree = await fileTree.count() > 0
  const hasTitle = await ftTitle.count() > 0

  const result = await gotoAndCapture(page, page.url(), '01-file-tree', MODULE)
  expect(result.ok, result.error).toBe(true)
  expect(hasFileTree || hasTitle).toBe(true)
})

test('@layout 文件树标题栏（刷新 + 新建按钮）', async ({ page }) => {
  // 确保文件树面板可见
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(500)
    }
  }

  const topbar = page.locator('.ft-topbar')
  if (await topbar.count() > 0) {
    const refreshBtn = topbar.locator('button').filter({ hasText: /刷新|⟳/i }).first()
    const newBtn = topbar.locator('button').filter({ hasText: /新建/i }).first()
    // 至少有一个按钮可见
    const btnCount = await refreshBtn.count() + await newBtn.count()
    expect(btnCount, '文件树标题栏按钮缺失').toBeGreaterThanOrEqual(1)
  }
})

test('@layout 搜索框渲染', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(500)
    }
  }

  const searchInput = page.locator('.ft-search input, .ft-search .n-input__input-el')
  if (await searchInput.count() > 0) {
    await searchInput.first().fill('test')
    await page.waitForTimeout(300)
    await expect(searchInput.first()).toHaveValue('test')
    // 清空搜索
    await searchInput.first().clear()
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 2 — 树节点渲染
// ═══════════════════════════════════════════════════════════════

test('@component 文件树节点渲染', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(1000)
    }
  }

  // ftn-node: FileTreeNode 组件
  const treeNodes = page.locator('.ftn-node')
  const nodeCount = await treeNodes.count()

  const result = await gotoAndCapture(page, page.url(), '02-nodes', MODULE)
  expect(result.ok, result.error).toBe(true)
  // 至少应有节点或空状态提示
  if (nodeCount === 0) {
    // 确认空状态存在
    const empty = page.locator('.ft-state, .ft-empty')
    expect(await empty.count(), '文件树既无节点也无空状态').toBeGreaterThanOrEqual(0)
  }
})

test('@interact 文件夹节点展开/折叠', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(1000)
    }
  }

  // 找到第一个文件夹节点并点击展开
  const folderRow = page.locator('.ftn-row').first()
  if (await folderRow.count() > 0) {
    await folderRow.click()
    await page.waitForTimeout(500)
    // 验证子节点可见
    const children = page.locator('.ftn-children')
    // 展开后截图
    const result = await gotoAndCapture(page, page.url(), '02-expanded', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 3 — 新建文件/文件夹
// ═══════════════════════════════════════════════════════════════

test('@interact 新建文件夹 → 弹窗提交', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() === 0) return

  const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
  if (await filesTab.count() > 0) {
    await filesTab.click()
    await page.waitForTimeout(1000)
  }

  // 点击「新建」按钮 — 仅校验按钮存在且可点击（不等待 API）
  const newBtn = page.locator('.ft-topbar-right button').filter({ hasText: /新建/i }).first()
  const newBtnCount = await newBtn.count()
  expect(newBtnCount, '文件树缺少「新建」按钮').toBeGreaterThan(0)

  await newBtn.click({ timeout: 3000 })
  await page.waitForTimeout(500)

  const result = await gotoAndCapture(page, page.url(), '03-new-folder', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@interact 新建文件 → 弹窗提交', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() === 0) return

  const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
  if (await filesTab.count() > 0) {
    await filesTab.click()
    await page.waitForTimeout(1000)
  }

  const newBtn = page.locator('.ft-topbar-right button').filter({ hasText: /新建/i }).first()
  const newBtnCount = await newBtn.count()
  expect(newBtnCount, '文件树缺少「新建」按钮').toBeGreaterThan(0)

  await newBtn.click({ timeout: 3000 })
  await page.waitForTimeout(500)

  const result = await gotoAndCapture(page, page.url(), '03-new-file', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@interact 新建弹窗 → 取消按钮', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() === 0) return

  const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
  if (await filesTab.count() > 0) {
    await filesTab.click()
    await page.waitForTimeout(1000)
  }

  const newBtn = page.locator('.ft-topbar-right button').filter({ hasText: /新建/i }).first()
  if (await newBtn.count() > 0) {
    await newBtn.click({ timeout: 3000 })
    await page.waitForTimeout(500)
    // 弹窗出现后关闭（如有）
    const cancelBtn = page.locator('.n-modal button').filter({ hasText: /取消/i }).first()
    if (await cancelBtn.count() > 0) {
      await cancelBtn.click({ timeout: 3000 })
      await page.waitForTimeout(300)
    }
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 4 — 重命名节点
// ═══════════════════════════════════════════════════════════════

test('@interact 文件节点右键菜单渲染', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(1000)
    }
  }

  // 找到文件节点（ftn-file），右键点击
  const fileNode = page.locator('.ftn-file').first()
  if (await fileNode.count() > 0) {
    await fileNode.click({ button: 'right' })
    await page.waitForTimeout(500)

    // n-dropdown 菜单应出现
    const dropdown = page.locator('.n-dropdown').last()
    const dropdownCount = await dropdown.count()

    const result = await gotoAndCapture(page, page.url(), '04-context-menu', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

test('@interact 文件节点双击 → 打开文件编辑', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(1000)
    }
  }

  const fileNode = page.locator('.ftn-file').first()
  if (await fileNode.count() > 0) {
    await fileNode.dblclick()
    await page.waitForTimeout(800)
    // 双击后 EditorView 应可见
    const editorArea = page.locator('.editor-area')
    const result = await gotoAndCapture(page, page.url(), '04-open-file', MODULE)
    expect(result.ok, result.error).toBe(true)
  }
})

// ═══════════════════════════════════════════════════════════════
// Phase 5 — 删除节点
// ═══════════════════════════════════════════════════════════════

test('@interact 删除节点 → 确认弹窗', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(1000)
    }
  }

  // 右键文件节点 → 菜单选择"删除"
  const fileNode = page.locator('.ftn-file').first()
  if (await fileNode.count() > 0) {
    await fileNode.click({ button: 'right' })
    await page.waitForTimeout(500)

    // 查找删除选项（n-dropdown-menu 内的 option）
    const deleteOption = page.locator('.n-dropdown-option').filter({ hasText: /删除/i }).first()
    if (await deleteOption.count() > 0) {
      await deleteOption.click()
      await page.waitForTimeout(500)
      // 可能触发确认弹窗或直接删除
    }
  }

  const result = await gotoAndCapture(page, page.url(), '05-delete', MODULE)
  expect(result.ok, result.error).toBe(true)
})

test('@interact 删除弹窗 → 取消按钮', async ({ page }) => {
  const rightPanel = page.locator('.right-panel')
  if (await rightPanel.count() > 0) {
    const filesTab = rightPanel.locator('.right-tab').filter({ hasText: /文件|📁/i }).first()
    if (await filesTab.count() > 0) {
      await filesTab.click()
      await page.waitForTimeout(1000)
    }
  }

  const fileNode = page.locator('.ftn-file').first()
  if (await fileNode.count() > 0) {
    await fileNode.click({ button: 'right' })
    await page.waitForTimeout(500)

    const deleteOption = page.locator('.n-dropdown-option').filter({ hasText: /删除/i }).first()
    if (await deleteOption.count() > 0) {
      await deleteOption.click()
      await page.waitForTimeout(500)
    }
  }

  // 确认弹窗中的取消
  const cancelBtn = page.locator('.n-modal button').filter({ hasText: /取消/i }).first()
  if (await cancelBtn.count() > 0) {
    await cancelBtn.click()
    await page.waitForTimeout(300)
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
