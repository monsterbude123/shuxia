/**
 * 路由导航 + 截图 helper
 *
 * 截图按模块子目录组织：debug/screenshots/{module}/{fileName}.png
 * 方便 vision-audit 逐模块检查 UI。
 */
import type { Page } from '@playwright/test'
import path from 'node:path'
import { readFileSync, existsSync, mkdirSync, rmSync, readdirSync, unlinkSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const SCREENSHOT_BASE = path.resolve(__dirname, '..', '..', 'debug', 'screenshots')

export const VIEWPORT = { width: 1440, height: 900 }

/** 确保目录存在（幂等） */
function ensureDir(dir: string) {
  if (!existsSync(dir)) {
    mkdirSync(dir, { recursive: true })
  }
}

/** 构建截图保存路径（确保目录存在） */
export function screenshotPath(module: string | undefined, fileName: string): string {
  const dir = module ? path.join(SCREENSHOT_BASE, module) : SCREENSHOT_BASE
  ensureDir(dir)
  return path.join(dir, `${fileName}.png`)
}

/** 清理模块截图目录（每次 E2E 前调用，避免截图越积越多） */
export function clearModuleScreenshots(module: string): void {
  const dir = path.join(SCREENSHOT_BASE, module)
  if (!existsSync(dir)) return
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.isFile() && entry.name.endsWith('.png')) {
      unlinkSync(path.join(dir, entry.name))
    }
  }
}

/** 导航到路由 + 等待加载 + 截图 + 错误兜底 */
export async function gotoAndCapture(
  page: Page,
  route: string,
  fileName: string,
  module?: string,
): Promise<{ ok: boolean; error?: string; path?: string }> {
  try {
    await page.goto(route, { waitUntil: 'domcontentloaded', timeout: 15000 })
    // 等待 Naive UI n-config-provider 注入或主内容可见
    await page.waitForSelector('body', { state: 'visible', timeout: 5000 })
    // 给网络空闲 + 动画时间
    await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => {})
    await page.waitForTimeout(800)
    const ssPath = screenshotPath(module, fileName)
    await page.screenshot({ path: ssPath, fullPage: false })
    return { ok: true, path: ssPath }
  } catch (e: any) {
    // 截图即使失败也保留
    try {
      const ssPath = screenshotPath(module, fileName)
      await page.screenshot({ path: ssPath, fullPage: false })
    } catch { /* ignore */ }
    return { ok: false, error: e?.message || String(e) }
  }
}

/** 解析 manifest 路径 */
export function loadManifest(): {
  generatedAt: string
  routes: Array<{ path: string; view: string; preconditions: string[] }>
  buttons: Array<{ file: string; label: string; route?: string; native?: boolean }>
  tokens: Record<string, string>
} {
  const manifestPath = path.resolve(__dirname, '..', 'fixtures', 'manifest.json')
  return JSON.parse(readFileSync(manifestPath, 'utf-8'))
}
