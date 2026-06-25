// 诊断脚本：检测按钮交互和控制台错误
import { test } from "@playwright/test"

test.describe("@diagnose 按钮交互诊断", () => {
  test("抓取控制台错误 + 测试按钮点击", async ({ page }) => {
    const errors: string[] = []
    const warns: string[] = []

    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`[ERROR] ${msg.text()}`)
      if (msg.type() === "warning") warns.push(`[WARN] ${msg.text()}`)
    })

    page.on("pageerror", (err) => {
      errors.push(`[PAGE_ERROR] ${err.message}`)
    })

    // 导航到工作台
    await page.goto("http://127.0.0.1:5173/writing/design/e2e-test-novel-001?workbench=1")
    await page.waitForTimeout(3000)

    // 检查页面是否正常渲染
    const topbar = page.locator(".workbench-topbar")
    const activitybar = page.locator(".activitybar")
    const bodyVisible = await page.locator("body").isVisible()

    console.log(`--- 页面状态 ---`)
    console.log(`TopBar 存在: ${await topbar.isVisible()}`)
    console.log(`ActivityBar 存在: ${await activitybar.isVisible()}`)
    console.log(`Body 可见: ${bodyVisible}`)

    // 尝试点击 ActivityBar 中的按钮
    const abBtns = page.locator(".activitybar .activitybar-btn")
    const abBtnCount = await abBtns.count()
    console.log(`ActivityBar 按钮数量: ${abBtnCount}`)

    for (let i = 0; i < abBtnCount; i++) {
      const btn = abBtns.nth(i)
      const text = await btn.getAttribute("title") || await btn.textContent() || `btn-${i}`
      try {
        await btn.click({ timeout: 1000 })
        console.log(`  ✅ 点击成功: ${text}`)
        await page.waitForTimeout(300)
      } catch (e) {
        console.log(`  ❌ 点击失败: ${text} — ${e}`)
      }
    }

    // 检查 TaskPanel 按钮
    const tpToggle = page.locator(".activitybar-btn[title*='task'], .activitybar-btn[title*='Task'], .activitybar-btn[title*='面板']")
    const tpToggleCount = await tpToggle.count()
    console.log(`Task Panel 切换按钮: ${tpToggleCount}`)

    // 尝试打开 Task Panel
    try {
      // 尝试找所有可能的 Task 面板触发按钮
      const taskBtn = page.locator(".activitybar .activitybar-btn").filter({ hasText: "" }).last()
      // 或者按快捷键 Ctrl+J
      await page.keyboard.press("Control+j")
      await page.waitForTimeout(500)
      const taskPanel = page.locator(".task-panel, [class*='task-panel']")
      console.log(`Ctrl+J 后 Task Panel 可见: ${await taskPanel.isVisible()}`)
    } catch (e) {
      console.log(`Task Panel 激活失败: ${e}`)
    }

    // 检查覆盖层 (overlay blocking clicks)
    const overlays = page.locator("[style*='z-index'], .n-modal-mask, .n-drawer-mask, .overlay")
    const overlayCount = await overlays.count()
    console.log(`覆盖层数量: ${overlayCount}`)
    for (let i = 0; i < overlayCount; i++) {
      const el = overlays.nth(i)
      const tag = await el.evaluate((e) => e.tagName + "." + e.className)
      const zIndex = await el.evaluate((e) => getComputedStyle(e).zIndex)
      console.log(`  覆盖层 ${i}: ${tag} | z-index: ${zIndex}`)
    }

    // 截图
    await page.screenshot({ path: "debug/screenshots/workbench/diagnose-overview.png", fullPage: true })

    // 输出错误汇总
    console.log(`\n--- 控制台错误 (${errors.length} 条) ---`)
    for (const e of errors) console.log(e)
    console.log(`\n--- 控制台警告 (${warns.length} 条) ---`)
    for (const w of warns.slice(0, 10)) console.log(w)
  })
})
