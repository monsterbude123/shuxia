/**
 * 通用截图工具 — 独立于 E2E 测试框架，直接截图
 * 用法: node e2e/utils/take-screenshot.mjs [url] [output-path]
 * 默认: node e2e/utils/take-screenshot.mjs /workbench-unified debug/screenshots/manual/screenshot.png
 */
import { chromium } from 'playwright'
import { mkdirSync } from 'fs'
import { dirname, resolve, join } from 'path'

const BASE_URL = 'http://127.0.0.1:5173'
const url = process.argv[2] || '/workbench-unified'
const output = process.argv[3] || 'debug/screenshots/manual/latest.png'

const fullUrl = url.startsWith('http') ? url : `${BASE_URL}${url}`
const outPath = resolve(output)

mkdirSync(dirname(outPath), { recursive: true })

const browser = await chromium.launch({ headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })

await page.goto(fullUrl, { waitUntil: 'networkidle', timeout: 15000 })
await page.screenshot({ path: outPath, fullPage: true })
console.log(`OK ${outPath}`)

await browser.close()
