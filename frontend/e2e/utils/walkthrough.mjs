/**
 * 交互式截图 — 模拟人类操作：点一下 → 截一张 → 看一张
 * 用法: node e2e/utils/walkthrough.mjs
 */
import { chromium } from 'playwright'
import { mkdirSync, existsSync } from 'fs'
import { resolve, dirname } from 'path'

const BASE = 'http://127.0.0.1:5173'
const OUT = resolve('debug/screenshots/manual')
mkdirSync(OUT, { recursive: true })

const browser = await chromium.launch({ headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })

// Step 1: 打开工作台
await page.goto(`${BASE}/workbench-unified`, { waitUntil: 'networkidle', timeout: 15000 })
await page.waitForTimeout(500)
await page.screenshot({ path: resolve(OUT, '01-default.png'), fullPage: false })
console.log('OK 01-default.png')

// Step 2: 点智能体
await page.click('button:has-text("智能体")')
await page.waitForTimeout(500)
await page.screenshot({ path: resolve(OUT, '02-agent.png'), fullPage: false })
console.log('OK 02-agent.png')

// Step 3: 点 + 新任务
await page.click('button:has-text("+ 新任务")')
await page.waitForTimeout(500)
await page.screenshot({ path: resolve(OUT, '03-builder-open.png'), fullPage: false })
console.log('OK 03-builder-open.png')

// Step 4: 输入需求 + 点添加任务
await page.fill('input[placeholder*="输入需求"]', '检查第一章伏笔')
await page.waitForTimeout(200)
await page.click('button:has-text("+ 添加任务")')
await page.waitForTimeout(500)
// 填弹窗
await page.fill('input[placeholder="任务名称"]', '检查第一章伏笔')
await page.fill('textarea[placeholder*="描述任务指令"]', '扫描第一章所有已埋伏笔，检查是否有断裂引用')
await page.click('button:has-text("确定")')
await page.waitForTimeout(500)
await page.screenshot({ path: resolve(OUT, '04-task-created.png'), fullPage: false })
console.log('OK 04-task-created.png')

// Step 5: 点编辑器
await page.click('button:has-text("编辑器")')
await page.waitForTimeout(500)
await page.screenshot({ path: resolve(OUT, '05-editor.png'), fullPage: false })
console.log('OK 05-editor.png')

// Step 6: 点代码
await page.click('button:has-text("代码")')
await page.waitForTimeout(500)
await page.screenshot({ path: resolve(OUT, '06-code.png'), fullPage: false })
console.log('OK 06-code.png')

// Step 7: 点终端（底栏）
await page.click('button:has-text("终端")')
await page.waitForTimeout(500)
await page.screenshot({ path: resolve(OUT, '07-terminal.png'), fullPage: false })
console.log('OK 07-terminal.png')

await browser.close()
console.log('\nDONE — 7 screenshots')
