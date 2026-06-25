// v0.4: 使用 playwright baseURL，移除废弃的 ?workbench=1 参数
//       选择器适配 WorkbenchLayoutUnified（ModeTabs 替代 ActivityBar）
import { test } from "@playwright/test"
import path from "path"
import fs from "fs"
import { fillRoute } from "../fixtures/routes"

const SCREENSHOT_DIR = path.resolve("e2e/screenshots/workbench")

// v0.4: 使用统一 workbench 入口 /writing/:novelId
const WORKBENCH_PATH = fillRoute('/writing/:novelId')

test.describe.configure({ mode: "serial" })

test.describe("@screenshots 工作台截图", () => {
  test.afterAll(() => {
    console.log(`截图保存在: ${SCREENSHOT_DIR}`)
  })

  test("01-整体布局", async ({ page }) => {
    await page.goto(WORKBENCH_PATH)
    await page.waitForTimeout(3000)
    await fs.promises.mkdir(SCREENSHOT_DIR, { recursive: true })
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "01-layout.png"), fullPage: true })
  })

  test("02-ModeTabs/ActivityBar区域", async ({ page }) => {
    await page.goto(WORKBENCH_PATH)
    await page.waitForTimeout(3000)

    // v0.4: 优先 ModeTabs（unified），fallback ActivityBar（v0.3）
    const modeTabs = page.locator(".mode-tabs")
    const activitybar = page.locator(".activitybar")
    if (await modeTabs.count() > 0) {
      await modeTabs.screenshot({ path: path.join(SCREENSHOT_DIR, "02-mode-tabs.png") })
    } else if (await activitybar.count() > 0) {
      await activitybar.screenshot({ path: path.join(SCREENSHOT_DIR, "02-activitybar.png") })
    } else {
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, "02-activitybar.png"), fullPage: true })
    }
  })

  test("03-点击智能体模式后", async ({ page }) => {
    await page.goto(WORKBENCH_PATH)
    await page.waitForTimeout(3000)

    // v0.4: 点击 ModeTab "智能体"；v0.3: 点击 ActivityBar "Agent Builder"
    const agentTab = page.locator('.mode-tab').filter({ hasText: /智能体|🤖/i }).first()
    const agBtn = page.locator(".activitybar-btn[title*='Agent Builder']")

    if (await agentTab.count() > 0) {
      await agentTab.click({ force: true })
    } else if (await agBtn.count() > 0) {
      await agBtn.click({ force: true })
    }
    await page.waitForTimeout(500)
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "03-agent-clicked.png"), fullPage: true })
  })

  test("04-点击设置后", async ({ page }) => {
    await page.goto(WORKBENCH_PATH)
    await page.waitForTimeout(3000)

    // v0.4: 点击 ModeTab "设置"；v0.3: 点击 ActivityBar "设置"
    const settingsTab = page.locator('.mode-tab').filter({ hasText: /设置|⚙/i }).first()
    const setBtn = page.locator(".activitybar-btn[title='设置']")

    if (await settingsTab.count() > 0) {
      await settingsTab.click({ force: true })
    } else if (await setBtn.count() > 0) {
      await setBtn.click({ force: true })
    }
    await page.waitForTimeout(500)
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "04-settings-clicked.png"), fullPage: true })
  })

  test("05-TaskPanel展开", async ({ page }) => {
    await page.goto(WORKBENCH_PATH)
    await page.waitForTimeout(3000)
    const taskPanel = page.locator(".task-panel")
    if (await taskPanel.count() > 0) {
      await taskPanel.screenshot({ path: path.join(SCREENSHOT_DIR, "05-taskpanel.png") })
    } else {
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, "05-taskpanel.png"), fullPage: true })
    }
  })
})
