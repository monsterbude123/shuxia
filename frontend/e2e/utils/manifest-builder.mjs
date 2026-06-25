/**
 * Manifest Builder — 静态扫描 router + views，生成 e2e/fixtures/manifest.json
 *
 * 用法: node e2e/utils/manifest-builder.mjs
 *
 * 输出:
 * - 路由清单（来自 src/router/index.ts）
 * - 按钮清单（来自 src 下 .vue 中 <n-button> / <button>）
 * - 设计令牌（来自 src/style.css 中 --shuxia-* 变量）
 *
 * ponytail: 静态扫描维持简单正则匹配；触发条件: 引入 .vue AST 解析器时升级
 */
import { readFileSync, writeFileSync, readdirSync, statSync } from 'node:fs'
import { join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = fileURLToPath(new URL('.', import.meta.url))
const ROOT = resolve(__dirname, '..', '..')
const FIXTURE_PATH = join(ROOT, 'e2e', 'fixtures', 'manifest.json')

const ROUTER_PATH = join(ROOT, 'src', 'router', 'index.ts')
const STYLE_PATH = join(ROOT, 'src', 'style.css')
const SRC_DIR = join(ROOT, 'src')

// ── 扫描 .vue 文件 ──
function walkVue(dir) {
  const out = []
  for (const entry of readdirSync(dir)) {
    const p = join(dir, entry)
    const s = statSync(p)
    if (s.isDirectory()) {
      if (entry === 'node_modules' || entry.startsWith('.')) continue
      out.push(...walkVue(p))
    } else if (entry.endsWith('.vue')) {
      out.push(p)
    }
  }
  return out
}

// ── 解析路由 ──
function parseRoutes() {
  const src = readFileSync(ROUTER_PATH, 'utf-8')
  const routeRe = /\{\s*path:\s*['"]([^'"]+)['"][^}]*?component:\s*\(\)\s*=>\s*import\(['"]([^'"]+)['"]\)/g
  const routes = []
  let m
  while ((m = routeRe.exec(src)) !== null) {
    const [, path, compPath] = m
    const view = compPath.split('/').pop().replace('.vue', '')
    const preconditions = []
    const paramRe = /:([a-zA-Z]+)/g
    let pm
    while ((pm = paramRe.exec(path)) !== null) {
      preconditions.push(pm[1])
    }
    routes.push({
      path,
      view,
      needsAuth: false,
      preconditions,
    })
  }
  return routes
}

// ── 扫描按钮 ──
function parseButtons() {
  const files = walkVue(SRC_DIR)
  const buttons = []
  for (const file of files) {
    const rel = relative(ROOT, file).replace(/\\/g, '/')
    const content = readFileSync(file, 'utf-8')

    // <n-button ... @click="...">label</n-button>
    const btnRe = /<n-button\b([^>]*)>([\s\S]*?)<\/n-button>/g
    let m
    while ((m = btnRe.exec(content)) !== null) {
      const attrs = m[1]
      const body = m[2]
      const label = (body.match(/^([^<>]+?)(?=<|$)/m) || ['', ''])[1].trim()
        || (attrs.match(/aria-label=['"]([^'"]+)['"]/) || ['', ''])[1].trim()
        || (attrs.match(/title=['"]([^'"]+)['"]/) || ['', ''])[1].trim()
        || ''
      if (!label) continue

      const routeMatch = (attrs.match(/@click="router\.push\(['"]([^'"]+)['"]/) || ['', ''])[1]
        || (body.match(/router\.push\(['"]([^'"]+)['"]/) || ['', ''])[1]
        || (body.match(/to=['"]([^'"]+)['"]/) || ['', ''])[1]
        || ''

      buttons.push({
        file: rel,
        label,
        route: routeMatch || undefined,
      })
    }

    // <button @click="...">label</button>
    const nativeBtnRe = /<button\b([^>]*)>([\s\S]*?)<\/button>/g
    while ((m = nativeBtnRe.exec(content)) !== null) {
      const attrs = m[1]
      const body = m[2]
      const label = (body.match(/^([^<>]+?)(?=<|$)/m) || ['', ''])[1].trim()
        || (attrs.match(/aria-label=['"]([^'"]+)['"]/) || ['', ''])[1].trim()
        || ''
      if (!label) continue
      const routeMatch = (attrs.match(/@click="router\.push\(['"]([^'"]+)['"]/) || ['', ''])[1] || ''
      buttons.push({
        file: rel,
        label,
        route: routeMatch || undefined,
        native: true,
      })
    }
  }
  return buttons
}

// ── 解析设计令牌 ──
function parseTokens() {
  let content = ''
  try {
    content = readFileSync(STYLE_PATH, 'utf-8')
  } catch {
    return { accent: '', bgBase: '', textPrimary: '', fontMono: '' }
  }
  const find = (name) => {
    const re = new RegExp(`--${name}\\s*:\\s*([^;]+);`)
    const m = content.match(re)
    return m ? m[1].trim() : ''
  }
  return {
    accent: find('shuxia-accent'),
    bgBase: find('shuxia-bg-base'),
    textPrimary: find('shuxia-text-primary'),
    fontMono: find('shuxia-font-mono'),
    radiusMd: find('shuxia-radius-md'),
    spaceLg: find('shuxia-space-lg'),
  }
}

// ── 主流程 ──
const manifest = {
  generatedAt: new Date().toISOString(),
  version: '1',
  routes: parseRoutes(),
  buttons: parseButtons(),
  tokens: parseTokens(),
}

writeFileSync(FIXTURE_PATH, JSON.stringify(manifest, null, 2), 'utf-8')
console.log(`✅ Manifest written: ${FIXTURE_PATH}`)
console.log(`   routes: ${manifest.routes.length}`)
console.log(`   buttons: ${manifest.buttons.length}`)
console.log(`   tokens: ${Object.keys(manifest.tokens).filter((k) => manifest.tokens[k]).length}/${Object.keys(manifest.tokens).length}`)
