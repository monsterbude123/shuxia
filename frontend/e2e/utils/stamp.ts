/**
 * 印记系统 — 模块级 E2E 通过记录
 *
 * stamps.json 记录每个模块最后一次全量通过的快照。
 * 正常通过的模块不需要重复检查，只在用户指出问题时针对性重跑。
 */
import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const STAMP_PATH = path.resolve(__dirname, '..', 'stamps.json')

export interface ModuleStamp {
  total: number
  passed: number
  failed: number
  timestamp: string
  /** 关联的 E2E 截图目录 */
  screenshotsDir: string
}

export type StampMap = Record<string, ModuleStamp>

export function loadStamps(): StampMap {
  if (!existsSync(STAMP_PATH)) return {}
  try {
    return JSON.parse(readFileSync(STAMP_PATH, 'utf-8'))
  } catch {
    return {}
  }
}

export function saveStamp(moduleName: string, stamp: ModuleStamp): void {
  const stamps = loadStamps()
  stamps[moduleName] = stamp
  // screenshotsDir 记录模块子目录路径
  if (!stamp.screenshotsDir.includes(moduleName)) {
    stamp.screenshotsDir = `debug/screenshots/${moduleName}`
  }
  writeFileSync(STAMP_PATH, JSON.stringify(stamps, null, 2), 'utf-8')
}

/** 检查模块是否已验证通过 */
export function isStamped(moduleName: string): boolean {
  const stamps = loadStamps()
  const s = stamps[moduleName]
  if (!s) return false
  return s.failed === 0 && s.total > 0
}

/** 获取已验证模块列表 */
export function stampedModules(): string[] {
  const stamps = loadStamps()
  return Object.entries(stamps)
    .filter(([_, s]) => s.failed === 0 && s.total > 0)
    .map(([name]) => name)
}
