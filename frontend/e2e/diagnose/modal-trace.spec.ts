// 诊断脚本：追踪 n-modal-mask 来源
import { test } from "@playwright/test"

test.describe("@diagnose 模态追踪", () => {
  test("追踪 n-modal-container 内容和父元素", async ({ page }) => {
    await page.goto("http://127.0.0.1:5173/writing/design/e2e-test-novel-001?workbench=1")
    await page.waitForTimeout(3000)

    // 检查 n-modal-container 内容
    const modalContainer = page.locator(".n-modal-container")
    const modalCount = await modalContainer.count()
    console.log(`n-modal-container 数量: ${modalCount}`)

    if (modalCount > 0) {
      const html = await modalContainer.first().evaluate((el) => el.outerHTML.substring(0, 2000))
      console.log(`容器内容: ${html}`)

      // 检查父元素
      const parent = await modalContainer.first().evaluate((el) => {
        const p = el.parentElement
        return p ? `${p.tagName}.${p.className} | id=${p.id}` : "no parent"
      })
      console.log(`父元素: ${parent}`)

      // 检查 v-model show 状态
      const showAttr = await modalContainer.first().getAttribute("style")
      console.log(`style: ${showAttr}`)

      // 尝试关闭它
      const mask = page.locator(".n-modal-mask")
      console.log(`mask 数量: ${await mask.count()}`)
    }

    await page.screenshot({ path: "debug/screenshots/workbench/modal-trace.png", fullPage: true })
  })
})
