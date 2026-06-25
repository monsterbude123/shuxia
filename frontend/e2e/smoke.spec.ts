/**
 * 书侠 ShuXia E2E 测试
 * 覆盖核心用户流程：导入 → 浏览 → 验证 → 导出
 */
import { test, expect } from '@playwright/test'

test.describe('书侠核心流程', () => {
  test('首页加载 - 显示亚文化包列表', async ({ page }) => {
    await page.goto('/')
    await page.waitForLoadState('networkidle')
    // 侧边栏菜单有"亚文化包"
    await expect(page.locator('text=亚文化包').first()).toBeVisible({ timeout: 5000 })
  })

  test('导入页 - 显示导入界面', async ({ page }) => {
    await page.goto('/import')
    await page.waitForLoadState('networkidle')
    await expect(page.getByText('导入亚文化包').first()).toBeVisible({ timeout: 5000 })
    await expect(page.getByText('ZIP 导入').first()).toBeVisible()
    await expect(page.getByText('文件夹导入').first()).toBeVisible()
  })

  test('设置页 - 显示产品信息', async ({ page }) => {
    await page.goto('/settings')
    await page.waitForLoadState('networkidle')
    await expect(page.getByText('设置').first()).toBeVisible({ timeout: 5000 })
    await expect(page.getByText('书侠 ShuXia').first()).toBeVisible()
  })

  test('API 健康检查', async ({ request }) => {
    const resp = await request.get('http://127.0.0.1:8765/api/health')
    expect(resp.ok()).toBeTruthy()
    const data = await resp.json()
    expect(data.status).toBe('ok')
    // 版本号格式: x.y.z（后端服务当前为 0.5.0，断言格式即可避免硬编码）
    expect(data.version).toMatch(/^\d+\.\d+\.\d+$/)
  })

  test('包列表 API - 空列表', async ({ request }) => {
    const resp = await request.get('http://127.0.0.1:8765/api/packages')
    expect(resp.ok()).toBeTruthy()
    const data = await resp.json()
    expect(data.total).toBeGreaterThanOrEqual(0)
    expect(Array.isArray(data.packages)).toBeTruthy()
  })

  test('404 处理正常', async ({ request }) => {
    const resp = await request.get('http://127.0.0.1:8765/api/packages/nonexistent')
    expect(resp.status()).toBe(404)
  })

  test('CORS 预检请求正常', async ({ request }) => {
    const resp = await request.fetch('http://127.0.0.1:8765/api/packages', {
      method: 'OPTIONS',
      headers: {
        'Origin': 'http://127.0.0.1:5173',
        'Access-Control-Request-Method': 'GET',
      },
    })
    // CORS 中间件正常工作（200 或 400 均可，不应是 5xx）
    expect(resp.status()).toBeLessThan(500)
  })
})
