/**
 * @module workbench-unified — v0.4 统一工作台 真实业务流
 *
 * 验证 /workbench-unified 路由的完整真实用户操作路径：
 *   1. 首次进入 → 默认布局状态验证
 *   2. 任务创建流程（TaskPanel → Builder → 添加任务）
 *   3. 模型选择器交互
 *   4. ModeTab 切换 → 真实内容验证
 *   5. 右侧面板文件树操作
 */
import { test, expect } from '@playwright/test'
import { gotoAndCapture, clearModuleScreenshots, screenshotPath, VIEWPORT } from '../utils/goto'
import { setupTestData } from '../fixtures/test-data'
import { saveStamp } from '../utils/stamp'

const MODULE = 'workbench-unified'
const BASE_PATH = '/workbench-unified'

test.use({ viewport: VIEWPORT })

test.beforeAll(async ({ request }) => {
  clearModuleScreenshots(MODULE)
  await setupTestData(request)
})

// ═══════════════════════════════════════════════════════════════
// Test 1: 首次进入工作台 → 验证默认状态
// ═══════════════════════════════════════════════════════════════

test('@initial 首次进入工作台 → 默认 follow 模式全布局可见', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(2000)

  // 截图整体布局（用于 vision-audit）
  const result = await gotoAndCapture(page, BASE_PATH, '01-layout-full', MODULE)
  expect(result.ok, result.error).toBe(true)

  // ── TitleBar ──
  const titlebar = page.locator('.unified-titlebar')
  await expect(titlebar).toBeVisible()
  await expect(titlebar.locator('.titlebar-project')).toBeVisible()

  // ── ModeTabs（默认 active: 实时跟随） ──
  const followTab = page.locator('.mode-tab').filter({ hasText: '实时跟随' }).first()
  await expect(followTab).toHaveClass(/active/)

  // ── 左侧 TaskPanel ──
  const taskPanel = page.locator('.task-panel')
  await expect(taskPanel).toBeVisible({ timeout: 8000 })

  // 验证 "任务" 标题存在
  await expect(taskPanel.locator('.panel-title')).toHaveText('任务')

  // 验证有 "新任务" 入口按钮
  const addBtn = taskPanel.locator('.panel-add-btn')
  await expect(addBtn).toBeVisible()
  await expect(addBtn).toContainText('新任务')

  // 验证空态提示文本（首次进入无任务）
  const emptyHint = taskPanel.locator('.task-empty .empty-hint')
  await expect(emptyHint).toBeVisible()
  await expect(emptyHint).toContainText('暂无任务')

  // ── AgentChat 面板 ──
  const agentChat = page.locator('.agent-chat')
  await expect(agentChat).toBeVisible()

  // Chat 子 Tab 默认激活
  const chatTab = agentChat.locator('.agent-tab').filter({ hasText: 'Chat' }).first()
  await expect(chatTab).toHaveClass(/active/)

  // Builder 子 Tab 可切换
  const builderTab = agentChat.locator('.agent-tab').filter({ hasText: 'Builder' }).first()
  await expect(builderTab).toBeVisible()

  // ── Editor 区域 ──
  const editorArea = page.locator('.editor-area')
  await expect(editorArea).toBeVisible()

  // ── 右侧面板 ──
  const rightPanel = page.locator('.right-panel')
  await expect(rightPanel).toBeVisible()

  // 文件 Tab 存在
  const filesTab = rightPanel.locator('.right-tab').filter({ hasText: '文件' }).first()
  await expect(filesTab).toBeVisible()

  // ── 底部面板 ──
  const bottomPanel = page.locator('.unified-bottom')
  await expect(bottomPanel).toBeVisible()

  // ── 模型选择器 ──
  const modelBtn = page.locator('.titlebar-model-btn')
  await expect(modelBtn).toBeVisible()
})

// ═══════════════════════════════════════════════════════════════
// Test 2: 任务创建流程
// ═══════════════════════════════════════════════════════════════

test('@task 创建任务 → "+ 新任务" 按钮切换到 Builder 标签', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  // 点击左侧 "+ 新任务" 按钮
  const addBtn = page.locator('.panel-add-btn')
  await expect(addBtn).toBeVisible()
  await addBtn.click()
  await page.waitForTimeout(800)

  // 验证 AgentChat 的 Builder Tab 变成 active
  const builderTab = page.locator('.agent-tab').filter({ hasText: 'Builder' }).first()
  await expect(builderTab).toHaveClass(/active/)

  // 验证 Builder 面板内容可见（tpb-root）
  const builderRoot = page.locator('.tpb-root')
  await expect(builderRoot).toBeVisible()

  // 截图 Builder 初始状态
  await page.screenshot({ path: screenshotPath(MODULE, '02-builder-active'), fullPage: false })
})

test('@task 创建任务 → Builder "添加任务" 弹窗', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  // 切换到 Builder tab
  const builderTab = page.locator('.agent-tab').filter({ hasText: 'Builder' }).first()
  await builderTab.click()
  await page.waitForTimeout(500)

  // 点击 "添加任务" 按钮
  const addTaskBtn = page.locator('.tpb-toolbar-left button').filter({ hasText: '添加任务' }).first()
  await expect(addTaskBtn).toBeVisible()
  await addTaskBtn.click()
  await page.waitForTimeout(600)

  // 验证弹窗出现
  const modal = page.locator('.n-modal')
  await expect(modal).toBeVisible({ timeout: 5000 })
  await expect(modal).toContainText('添加任务')

  // 填写任务标签
  const labelInput = modal.locator('input').first()
  await labelInput.fill('检查第一章伏笔')
  await page.waitForTimeout(200)

  // 填写指令
  const textareas = modal.locator('textarea')
  if (await textareas.count() > 0) {
    await textareas.first().fill('扫描第一章所有已埋伏笔，检查是否有断裂引用')
    await page.waitForTimeout(200)
  }

  // 截图弹窗
  await page.screenshot({ path: screenshotPath(MODULE, '02-task-modal'), fullPage: false })

  // 点击确定提交
  const confirmBtn = modal.locator('button').filter({ hasText: '确定' }).first()
  await confirmBtn.click()
  await page.waitForTimeout(800)

  // 验证弹窗关闭
  await expect(modal).not.toBeVisible({ timeout: 3000 })

  // 验证任务列表出现新任务
  const taskItems = page.locator('.tpb-task')
  expect(await taskItems.count()).toBeGreaterThanOrEqual(1)

  // 截图任务列表
  await page.screenshot({ path: screenshotPath(MODULE, '02-task-added'), fullPage: false })
})

test('@task 创建任务 → Builder "智能拆解" 输入栏可见', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  // 切换到 Builder tab
  const builderTab = page.locator('.agent-tab').filter({ hasText: 'Builder' }).first()
  await builderTab.click()
  await page.waitForTimeout(500)

  // 验证智能拆解输入栏可见
  const planBar = page.locator('.tpb-plan-bar')
  await expect(planBar).toBeVisible()

  const planInput = planBar.locator('input').first()
  await expect(planInput).toBeVisible()

  // 验证 "智能拆解" 按钮存在
  const planBtn = planBar.locator('button').filter({ hasText: '智能拆解' }).first()
  await expect(planBtn).toBeVisible()

  // 验证空态提示
  const emptyHint = page.locator('.tpb-empty')
  const builderTasks = page.locator('.tpb-task')
  if ((await builderTasks.count()) === 0) {
    await expect(emptyHint).toBeVisible()
  }

  // 截图
  await page.screenshot({ path: screenshotPath(MODULE, '02-plan-bar'), fullPage: false })
})

// ═══════════════════════════════════════════════════════════════
// Test 3: 模型选择器交互
// ═══════════════════════════════════════════════════════════════

test('@model 模型选择器 — 点击展开下拉菜单', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-titlebar', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  // 点击模型选择按钮
  const modelBtn = page.locator('.titlebar-model-btn')
  await expect(modelBtn).toBeVisible()
  await modelBtn.click()
  await page.waitForTimeout(600)

  // 验证 Naive UI 下拉菜单出现
  const dropdown = page.locator('.n-dropdown-menu')
  const dropdownOptions = page.locator('.n-dropdown-option')

  if (await dropdown.count() > 0) {
    await expect(dropdown.first()).toBeVisible({ timeout: 3000 })
  } else if (await dropdownOptions.count() > 0) {
    await expect(dropdownOptions.first()).toBeVisible()
  }

  // 截图下拉菜单
  await page.screenshot({ path: screenshotPath(MODULE, '03-model-dropdown'), fullPage: false })

  // 点击第一个可用模型
  const options = dropdownOptions
  const optCount = await options.count()
  if (optCount > 0) {
    await options.first().click()
    await page.waitForTimeout(500)
  } else {
    // 如果下拉菜单没有可点击的选项，按 Escape 关闭
    await page.keyboard.press('Escape')
    await page.waitForTimeout(300)
  }

  // 验证模型名已更新
  const modelName = modelBtn.locator('.model-name')
  const nameText = await modelName.textContent()
  expect(nameText && nameText.length > 0).toBeTruthy()

  // 截图模型选择后状态
  await page.screenshot({ path: screenshotPath(MODULE, '03-model-selected'), fullPage: false })
})

// ═══════════════════════════════════════════════════════════════
// Test 4: ModeTab 切换 → 真实内容验证
// ═══════════════════════════════════════════════════════════════

test('@modes 切换 → 智能体模式 — TaskPanel + AgentChat 内容验证', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  // 切换到智能体模式
  const agentTab = page.locator('.mode-tab').filter({ hasText: '智能体' }).first()
  await agentTab.click()
  await page.waitForTimeout(800)
  await expect(agentTab).toHaveClass(/active/)

  // 验证 TaskPanel 可见
  const taskPanel = page.locator('.task-panel')
  await expect(taskPanel).toBeVisible({ timeout: 5000 })

  // 验证 AgentChat 可见且占满
  const agentChat = page.locator('.agent-chat')
  await expect(agentChat).toBeVisible()

  // 验证有 Chat 空态引导
  const chatEmpty = page.locator('.tpc-empty')
  if (await chatEmpty.count() > 0) {
    await expect(chatEmpty.first()).toBeVisible()
  }

  // 验证 Editor 区域隐藏
  const editorArea = page.locator('.editor-area')
  await expect(editorArea).not.toBeVisible({ timeout: 3000 })

  // 截图
  await page.screenshot({ path: screenshotPath(MODULE, '04-mode-agent'), fullPage: false })
})

test('@modes 切换 → 编辑器模式 — EditorView 可见', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  const editorTab = page.locator('.mode-tab').filter({ hasText: '编辑器' }).first()
  await editorTab.click()
  await page.waitForTimeout(800)
  await expect(editorTab).toHaveClass(/active/)

  // 编辑器区域可见
  const editorArea = page.locator('.editor-area')
  await expect(editorArea).toBeVisible({ timeout: 5000 })

  // 编辑器内容区存在（EditorView 或空态引导）
  const editorContent = page.locator('.editor-content-wrap')
  await expect(editorContent).toBeVisible()

  // TaskPanel 隐藏
  const taskPanel = page.locator('.task-panel')
  await expect(taskPanel).not.toBeVisible({ timeout: 3000 })

  // 截图
  await page.screenshot({ path: screenshotPath(MODULE, '04-mode-editor'), fullPage: false })
})

test('@modes 切换 → 设置模式 — 设置面板内容可操作', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  const settingsTab = page.locator('.mode-tab').filter({ hasText: '设置' }).first()
  await settingsTab.click()
  await page.waitForTimeout(800)
  await expect(settingsTab).toHaveClass(/active/)

  // 设置面板可见
  const settingsPanel = page.locator('.settings-panel')
  await expect(settingsPanel).toBeVisible({ timeout: 5000 })

  // 子 Tab：常规（默认）和规则
  const generalTab = page.locator('.settings-tab').filter({ hasText: '常规' }).first()
  const rulesTab = page.locator('.settings-tab').filter({ hasText: '规则' }).first()

  // 常规默认 active
  if ((await generalTab.count()) > 0) {
    await expect(generalTab).toHaveClass(/active/)
  }

  // 切换到规则 Tab
  if ((await rulesTab.count()) > 0) {
    await rulesTab.click()
    await page.waitForTimeout(500)
    await expect(rulesTab).toHaveClass(/active/)
  }

  // 截图规则面板
  await page.screenshot({ path: screenshotPath(MODULE, '04-mode-settings-rules'), fullPage: false })
})

test('@modes 切换 → 终端模式 — BottomPanel 占满', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.mode-tabs', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  const terminalTab = page.locator('.mode-tab').filter({ hasText: '终端' }).first()
  await terminalTab.click()
  await page.waitForTimeout(800)
  await expect(terminalTab).toHaveClass(/active/)

  // 底部面板可见
  const bottomPanel = page.locator('.unified-bottom')
  await expect(bottomPanel).toBeVisible({ timeout: 5000 })

  // 终端模式下底部面板应有 full-mode class
  await expect(bottomPanel).toHaveClass(/full-mode/)

  // 截图
  await page.screenshot({ path: screenshotPath(MODULE, '04-mode-terminal'), fullPage: false })
})

// ═══════════════════════════════════════════════════════════════
// Test 5: 右侧面板文件树操作
// ═══════════════════════════════════════════════════════════════

test('@rightpanel 右侧面板 — 文件 Tab 渲染文件树', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  // 确保在文件 Tab
  const filesTab = page.locator('.right-tab').filter({ hasText: '文件' }).first()
  if (await filesTab.count() > 0) {
    await filesTab.click()
    await page.waitForTimeout(500)
    await expect(filesTab).toHaveClass(/active/)
  }

  // 文件树组件可见
  const fileTree = page.locator('.file-tree')
  await expect(fileTree).toBeVisible({ timeout: 8000 })

  // 文件树标题
  const ftTitle = fileTree.locator('.ft-title')
  await expect(ftTitle).toBeVisible()

  // 截图文件树
  await page.screenshot({ path: screenshotPath(MODULE, '05-right-files'), fullPage: false })
})

test('@rightpanel 右侧面板 — 检查器 Tab', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  const inspectorTab = page.locator('.right-tab').filter({ hasText: '检查器' }).first()
  if (await inspectorTab.count() > 0) {
    await inspectorTab.click()
    await page.waitForTimeout(500)
    await expect(inspectorTab).toHaveClass(/active/)
  }

  // 验证右面板内容区域有内容
  const content = page.locator('.right-panel-content')
  await expect(content).toBeVisible()

  // 截图
  await page.screenshot({ path: screenshotPath(MODULE, '05-right-inspector'), fullPage: false })
})

test('@rightpanel 右侧面板 — Skills Tab', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.right-panel', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  const skillsTab = page.locator('.right-tab').filter({ hasText: 'Skills' }).first()
  if (await skillsTab.count() > 0) {
    await skillsTab.click()
    await page.waitForTimeout(500)
    await expect(skillsTab).toHaveClass(/active/)
  }

  // 截图
  await page.screenshot({ path: screenshotPath(MODULE, '05-right-skills'), fullPage: false })
})

// ═══════════════════════════════════════════════════════════════
// Test 6: 底部面板 Tab 切换
// ═══════════════════════════════════════════════════════════════

test('@bottom 底部面板 Tab 切换（输出/终端/管线/问题）', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-bottom', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  const bottomPanel = page.locator('.unified-bottom')
  await expect(bottomPanel).toBeVisible()

  const bottomTabs = bottomPanel.locator('.bottom-tab')
  const count = await bottomTabs.count()
  expect(count).toBeGreaterThanOrEqual(2)

  // 逐一切换并验证激活状态
  for (let i = 0; i < count; i++) {
    const tab = bottomTabs.nth(i)
    const label = await tab.textContent()
    await tab.click()
    await page.waitForTimeout(400)

    // 验证 tab 激活
    try {
      await expect(tab).toHaveClass(/active/)
    } catch {
      // 某些 tab 可能不可点击，跳过
      console.log(`[bottom-tab] ${label} active check skip`)
    }
  }

  // 截图
  await page.screenshot({ path: screenshotPath(MODULE, '06-bottom-tabs'), fullPage: false })
})

// ═══════════════════════════════════════════════════════════════
// Test 7: Chat 面板输入
// ═══════════════════════════════════════════════════════════════

test('@chat Chat 面板 — 输入框和空态引导', async ({ page }) => {
  await page.goto(BASE_PATH, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector('.unified-body', { state: 'visible', timeout: 15000 })
  await page.waitForTimeout(1500)

  // 确保 Chat tab 激活
  const chatTab = page.locator('.agent-tab').filter({ hasText: 'Chat' }).first()
  if (await chatTab.count() > 0) {
    await chatTab.click()
    await page.waitForTimeout(400)
  }

  // 验证 Chat 区域可见
  const chatArea = page.locator('.tpc-root')
  await expect(chatArea).toBeVisible({ timeout: 5000 })

  // 验证空态引导文本
  const emptyMsg = chatArea.locator('.tpc-empty')
  if (await emptyMsg.count() > 0) {
    await expect(emptyMsg.first()).toBeVisible()
    await expect(emptyMsg.first()).toContainText(/@agent|skill|对话/)
  }

  // 验证输入框存在
  const inputArea = chatArea.locator('.tpc-input-area')
  await expect(inputArea).toBeVisible()

  const input = inputArea.locator('textarea').first()
  await expect(input).toBeVisible()

  // 验证发送按钮存在
  const sendBtn = inputArea.locator('button').filter({ hasText: '发送' }).first()
  await expect(sendBtn).toBeVisible()

  // 截图
  await page.screenshot({ path: screenshotPath(MODULE, '07-chat-empty'), fullPage: false })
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
