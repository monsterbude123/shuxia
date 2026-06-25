/**
 * 报告生成器 — 将 Playwright JSON 报告转为 HTML/JSON/MD
 *
 * 用法: node e2e/utils/report-generator.mjs [results-dir] [output-dir]
 */
import { readFileSync, writeFileSync, readdirSync, existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = fileURLToPath(new URL('.', import.meta.url))
const ROOT = resolve(__dirname, '..', '..')
const RESULTS_DIR = process.argv[2] || join(ROOT, 'test-results')
const OUTPUT_DIR = process.argv[3] || join(ROOT, 'debug', 'reports')
const SCREENSHOTS_DIR = join(ROOT, 'debug', 'screenshots')

function findJson(dir) {
  if (!existsSync(dir)) return null
  // 优先匹配 Playwright 主报告 results.json
  const preferred = join(dir, 'results.json')
  if (existsSync(preferred)) return preferred
  // 兜底: 取第一个 .json
  for (const f of readdirSync(dir)) {
    if (f.endsWith('.json') && f !== '.last-run.json') return join(dir, f)
  }
  return null
}

function findScreenshot(specTitle) {
  // 截图中可能含 phase 标签
  if (!existsSync(SCREENSHOTS_DIR)) return null
  const files = readdirSync(SCREENSHOTS_DIR)
  // 简化匹配: 直接按 spec title 子串
  const clean = specTitle.replace(/^[^:]+:\s*/, '').replace(/[^\w\u4e00-\u9fa5-]+/g, '-')
  return files.find((f) => f.includes(clean.split('-').slice(0, 2).join('-')))
}

function collectSpecs(suite) {
  const specs = []
  for (const sp of suite.specs || []) specs.push(sp)
  for (const sub of suite.suites || []) specs.push(...collectSpecs(sub))
  return specs
}

function collect(report) {
  const summary = {
    total: 0, passed: 0, failed: 0, skipped: 0, duration: 0,
    phases: /** @type {Record<string, {total:number,passed:number,failed:number,skipped:number}>} */ ({}),
    suites: /** @type {Array<{title:string,total:number,passed:number,failed:number,skipped:number,failures:Array<{spec:string,screenshot:string|null,error:string}>}>} */ ([]),
  }
  for (const suite of report.suites || []) {
    // 收集所有层级的 specs（test.describe 嵌套时，specs 在子 suites 里）
    const allSpecs = collectSpecs(suite)
    if (allSpecs.length === 0) continue
    const sTotal = { total: 0, passed: 0, failed: 0, skipped: 0, failures: [] }
    for (const spec of allSpecs) {
      for (const test of spec.tests || []) {
        for (const r of test.results || []) {
          if (r.status === 'expected' || r.status === 'passed') sTotal.passed++
          else if (r.status === 'skipped') sTotal.skipped++
          else sTotal.failed++
          sTotal.total++
          if (r.status !== 'expected' && r.status !== 'passed' && r.status !== 'skipped') {
            sTotal.failures.push({
              spec: spec.title,
              screenshot: findScreenshot(spec.title),
              error: r.error?.message || r.status,
            })
          }
          // 提取 @phase-N
          const annot = (r.annotations || []).find((a) => a.type === 'phase' || (a.description || '').startsWith('@phase'))
          const phaseKey = annot?.description
            || (spec.title.match(/@phase-\d+/) || [])[0]
            || 'unphased'
          if (!summary.phases[phaseKey]) summary.phases[phaseKey] = { total: 0, passed: 0, failed: 0, skipped: 0 }
          summary.phases[phaseKey].total++
          if (r.status === 'expected' || r.status === 'passed') summary.phases[phaseKey].passed++
          else if (r.status === 'skipped') summary.phases[phaseKey].skipped++
          else summary.phases[phaseKey].failed++
        }
      }
    }
    summary.total += sTotal.total
    summary.passed += sTotal.passed
    summary.failed += sTotal.failed
    summary.skipped += sTotal.skipped
    summary.suites.push({ title: suite.title, ...sTotal })
  }
  summary.duration = report.stats?.duration || 0
  return summary
}

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function generateHtml(summary) {
  const failRate = summary.total ? ((summary.failed / summary.total) * 100).toFixed(1) : '0.0'
  const gate = parseFloat(failRate) > 5 ? '❌ FAIL' : '✅ PASS'
  const gateClass = parseFloat(failRate) > 5 ? 'fail' : 'pass'

  const phaseRows = Object.entries(summary.phases)
    .map(([k, v]) => {
      const rate = v.total ? ((v.failed / v.total) * 100).toFixed(1) : '0.0'
      return `<tr><td><code>${escapeHtml(k)}</code></td><td>${v.total}</td><td class="passed">${v.passed}</td><td class="failed">${v.failed}</td><td>${v.skipped}</td><td>${rate}%</td></tr>`
    })
    .join('')

  const failureCards = summary.suites
    .filter((s) => s.failures && s.failures.length > 0)
    .flatMap((s) => s.failures.map((f) => ({ suite: s.title, ...f })))
    .slice(0, 50) // 上限 50 条
    .map((f) => {
      const ss = f.screenshot
        ? `<a href="../screenshots/${escapeHtml(f.screenshot)}" target="_blank"><img src="../screenshots/${escapeHtml(f.screenshot)}" loading="lazy" style="max-width:300px;border:1px solid #334155;border-radius:4px"/></a>`
        : '<span style="color:#64748b">无截图</span>'
      return `<div class="card">
        <div class="card-head"><code>${escapeHtml(f.suite)}</code> &rarr; ${escapeHtml(f.spec)}</div>
        <div class="card-body"><pre>${escapeHtml(f.error)}</pre></div>
        <div class="card-ss">${ss}</div>
      </div>`
    })
    .join('')

  const suiteRows = summary.suites
    .map((s) => {
      const rate = s.total ? ((s.failed / s.total) * 100).toFixed(1) : '0.0'
      return `<tr>
        <td><a href="#suite-${escapeHtml(s.title.replace(/\W+/g, '-'))}">${escapeHtml(s.title)}</a></td>
        <td>${s.total}</td>
        <td class="passed">${s.passed}</td>
        <td class="failed">${s.failed}</td>
        <td>${s.skipped}</td>
        <td>${rate}%</td>
      </tr>`
    })
    .join('')

  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>ShuXia E2E Report — ${new Date().toISOString()}</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #0b1120; color: #e2e8f0; margin: 0; padding: 24px; }
  h1 { color: #818cf8; margin: 0 0 8px; font-size: 24px; }
  h2 { color: #c7d2fe; margin: 24px 0 12px; font-size: 18px; border-bottom: 1px solid #1e293b; padding-bottom: 6px; }
  .meta { color: #94a3b8; font-size: 13px; }
  .gate { display: inline-block; padding: 4px 12px; border-radius: 6px; font-weight: 600; margin-left: 8px; font-size: 13px; }
  .gate.pass { background: #10b98133; color: #10b981; border: 1px solid #10b98188; }
  .gate.fail { background: #ef444433; color: #ef4444; border: 1px solid #ef444488; }
  .summary { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin: 16px 0; }
  .metric { background: #161D2E; border: 1px solid rgba(148, 163, 184, 0.12); border-radius: 8px; padding: 14px; }
  .metric .v { font-size: 28px; font-weight: 700; color: #818cf8; font-family: 'Fira Code', monospace; }
  .metric .l { font-size: 11px; color: #64748b; margin-top: 6px; text-transform: uppercase; letter-spacing: 0.05em; }
  table { width: 100%; border-collapse: collapse; margin: 12px 0; background: #161D2E; border-radius: 8px; overflow: hidden; }
  th, td { text-align: left; padding: 8px 12px; border-bottom: 1px solid rgba(148, 163, 184, 0.08); font-size: 13px; }
  th { background: #1A2235; font-weight: 600; font-size: 11px; color: #94a3b8; text-transform: uppercase; }
  tr:hover td { background: rgba(99, 102, 241, 0.04); }
  code { background: #0B1120; padding: 2px 6px; border-radius: 3px; font-size: 12px; color: #c7d2fe; font-family: 'Fira Code', monospace; }
  pre { background: #0B1120; padding: 12px; border-radius: 6px; overflow: auto; font-size: 12px; color: #fbbf24; max-height: 200px; }
  .failed { color: #f87171; font-weight: 600; }
  .passed { color: #10b981; }
  .card { background: #161D2E; border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 8px; padding: 12px; margin: 8px 0; }
  .card-head { color: #f87171; font-weight: 600; margin-bottom: 6px; font-size: 13px; }
  .card-body { margin: 6px 0; }
  .card-ss { margin-top: 8px; }
  .card-ss img { max-width: 100%; }
  a { color: #818cf8; text-decoration: none; }
  a:hover { text-decoration: underline; }
  .index-link { display: block; padding: 8px 12px; background: #161D2E; border-radius: 6px; margin: 4px 0; }
</style>
</head>
<body>
<h1>书侠 ShuXia — E2E UI/UX 验收报告</h1>
<p class="meta">生成时间: <code>${new Date().toISOString()}</code> 门禁: <span class="gate ${gateClass}">${gate}</span> (失败率 ${failRate}%, 阈值 5%)</p>

<div class="summary">
  <div class="metric"><div class="v">${summary.total}</div><div class="l">总用例</div></div>
  <div class="metric"><div class="v passed">${summary.passed}</div><div class="l">通过</div></div>
  <div class="metric"><div class="v failed">${summary.failed}</div><div class="l">失败</div></div>
  <div class="metric"><div class="v">${summary.skipped}</div><div class="l">跳过</div></div>
  <div class="metric"><div class="v">${(summary.duration / 1000).toFixed(1)}s</div><div class="l">总耗时</div></div>
</div>

<h2>Phase 分布</h2>
<table>
  <tr><th>Phase</th><th>总数</th><th>通过</th><th>失败</th><th>跳过</th><th>失败率</th></tr>
  ${phaseRows || '<tr><td colspan="6">无 phase 标注</td></tr>'}
</table>

<h2>Suite 明细</h2>
<table>
  <tr><th>Suite</th><th>总数</th><th>通过</th><th>失败</th><th>跳过</th><th>失败率</th></tr>
  ${suiteRows}
</table>

${summary.failed > 0 ? `<h2>失败明细（前 50 条）</h2>${failureCards}` : '<h2>全部通过</h2><p class="meta">本轮无失败用例。</p>'}

<h2>截图目录</h2>
<p class="meta">所有截图位于 <code>debug/screenshots/</code>，按 <code>route-NN-ViewName</code> / <code>interact-NNN-start|after</code> 命名。</p>

</body>
</html>`
}

function generateMd(summary) {
  const failRate = summary.total ? ((summary.failed / summary.total) * 100).toFixed(1) : '0.0'
  const lines = []
  lines.push('# ShuXia E2E UI/UX 验收报告')
  lines.push('')
  lines.push(`- 生成时间: ${new Date().toISOString()}`)
  lines.push(`- 门禁: ${parseFloat(failRate) > 5 ? '❌ FAIL' : '✅ PASS'} (失败率 ${failRate}%, 阈值 5%)`)
  lines.push(`- 总用例: ${summary.total} | 通过: ${summary.passed} | 失败: ${summary.failed} | 跳过: ${summary.skipped}`)
  lines.push(`- 总耗时: ${(summary.duration / 1000).toFixed(1)}s`)
  lines.push('')
  lines.push('## Phase 分布')
  lines.push('')
  lines.push('| Phase | 总数 | 通过 | 失败 | 跳过 | 失败率 |')
  lines.push('|---|---|---|---|---|---|')
  for (const [k, v] of Object.entries(summary.phases)) {
    const rate = v.total ? ((v.failed / v.total) * 100).toFixed(1) : '0.0'
    lines.push(`| \`${k}\` | ${v.total} | ${v.passed} | ${v.failed} | ${v.skipped} | ${rate}% |`)
  }
  lines.push('')
  lines.push('## Suite 明细')
  lines.push('')
  lines.push('| Suite | 总数 | 通过 | 失败 | 跳过 | 失败率 |')
  lines.push('|---|---|---|---|---|---|')
  for (const s of summary.suites) {
    const rate = s.total ? ((s.failed / s.total) * 100).toFixed(1) : '0.0'
    lines.push(`| ${s.title} | ${s.total} | ${s.passed} | ${s.failed} | ${s.skipped} | ${rate}% |`)
  }

  if (summary.failed > 0) {
    lines.push('')
    lines.push('## 失败明细')
    lines.push('')
    for (const s of summary.suites) {
      for (const f of (s.failures || [])) {
        lines.push(`### ${f.spec}`)
        lines.push('')
        lines.push(`- Suite: \`${s.title}\``)
        if (f.screenshot) lines.push(`- 截图: \`debug/screenshots/${f.screenshot}\``)
        lines.push(`- 错误:`)
        lines.push('')
        lines.push('```')
        lines.push(f.error)
        lines.push('```')
        lines.push('')
      }
    }
  }
  return lines.join('\n')
}

const jsonPath = findJson(RESULTS_DIR)
if (!jsonPath) {
  console.error(`❌ No JSON report found in ${RESULTS_DIR}`)
  console.error('   Hint: run `npm run test:e2e` first to generate test-results/')
  process.exit(1)
}

console.log(`📖 Reading: ${jsonPath}`)
const raw = JSON.parse(readFileSync(jsonPath, 'utf-8'))
const summary = collect(raw)

writeFileSync(join(OUTPUT_DIR, 'report.html'), generateHtml(summary), 'utf-8')
writeFileSync(join(OUTPUT_DIR, 'report.md'), generateMd(summary), 'utf-8')
writeFileSync(
  join(OUTPUT_DIR, 'report.json'),
  JSON.stringify({ generatedAt: new Date().toISOString(), summary }, null, 2),
  'utf-8',
)

const failRate = summary.total ? ((summary.failed / summary.total) * 100).toFixed(1) : '0.0'
console.log(`✅ Report written to ${OUTPUT_DIR}`)
console.log(`   - report.html`)
console.log(`   - report.md`)
console.log(`   - report.json`)
console.log(`   Summary: ${summary.passed}/${summary.total} passed (${failRate}% fail)`)
