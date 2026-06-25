/**
 * E2E 测试数据种子
 *
 * 在 beforeAll 中调用后端 API 创建真实的 Novel + Package 数据，
 * 不再使用不存在的硬编码 ID（test-novel-001 等）。
 *
 * 流程: 构建 ZIP → POST /api/packages/import/zip → POST /api/writing/novels → 写章
 */
import type { APIRequestContext } from '@playwright/test'

// ── 构造内存 ZIP（store 模式，无压缩，无需外部依赖） ──

const MANIFEST = `meta:
  name: 玄黄界基础设定
  version: 1.0.0
  author: E2E测试
  description: 用于E2E自动化测试的仙侠世界
  compatible_genres:
    - 修仙
    - 异世界
  created_at: "2025-01-01"

docs:
  categories:
    - key: physics
      label: 核心物理法则
    - key: geography
      label: 地理生态
    - key: faction
      label: 势力与宗门
    - key: culture
      label: 文化与历史
  entries:
    - file: docs/physics_decl.md
      title: 灵气衰减定律
      category: physics
      description: 描述灵气的不可逆散逸
      load_triggers:
        - 灵气
        - 灵压
    - file: docs/geography_decl.md
      title: 玄黄界大陆概述
      category: geography
      description: 玄黄界地理构造
      load_triggers:
        - 玄黄界
        - 大陆
    - file: docs/faction_vientiane.md
      title: 万象宗势力分析
      category: faction
      description: 万象宗的组织架构
      load_triggers:
        - 万象宗
    - file: docs/culture_history.md
      title: 修真文明简史
      category: culture
      description: 从上古到当代的演变
      load_triggers:
        - 历史
  query_chains:
    - question: 灵石的本质是什么
      chain:
        - docs/physics_decl.md
        - docs/culture_history.md
`

const DOCS: Record<string, string> = {
  'docs/physics_decl.md': '# 灵气衰减定律\n\n灵气总量守恒，不可再生。灵压持续降低，修真者需不断突破境界以延缓衰退。\n',
  'docs/geography_decl.md': '# 玄黄界大陆概述\n\n玄黄界分为九大洲，以灵脉网络连接。每洲拥有独特灵力属性。\n参考 [灵气](physics_decl.md) 定律。\n',
  'docs/faction_vientiane.md': '# 万象宗势力分析\n\n万象宗分为剑阁、丹堂、符院三脉，正面临内部裂变。\n',
  'docs/culture_history.md': '# 修真文明简史\n\n上古时代灵力充沛，诞生诸神。中古灵气衰减，宗门崛起。当代灵脉枯竭，变革在即。\n',
}

/** 构建 store-mode ZIP（不依赖外部库） */
function buildZip(files: Record<string, string>): Uint8Array {
  const encoder = new TextEncoder()
  const localHeaders: Uint8Array[] = []
  const centralEntries: Uint8Array[] = []
  let offset = 0

  for (const [name, content] of Object.entries(files)) {
    const nameBytes = encoder.encode(name)
    const dataBytes = encoder.encode(content)
    const crc = crc32(dataBytes)

    // local file header
    const lh = new Uint8Array(30 + nameBytes.length)
    const lv = new DataView(lh.buffer)
    lv.setUint32(0, 0x04034b50, true)  // signature
    lv.setUint16(4, 20, true)           // version needed
    lv.setUint16(6, 0, true)            // flags
    lv.setUint16(8, 0, true)            // compression (store)
    lv.setUint16(10, 0, true)           // mod time
    lv.setUint16(12, 0, true)           // mod date
    lv.setUint32(14, crc, true)         // crc32
    lv.setUint32(18, dataBytes.length, true)  // compressed size
    lv.setUint32(22, dataBytes.length, true)  // uncompressed size
    lv.setUint16(26, nameBytes.length, true)  // filename length
    lv.setUint16(28, 0, true)           // extra field length
    lh.set(nameBytes, 30)

    localHeaders.push(lh, dataBytes)

    // central directory entry
    const ce = new Uint8Array(46 + nameBytes.length)
    const cv = new DataView(ce.buffer)
    cv.setUint32(0, 0x02014b50, true)   // signature
    cv.setUint16(4, 20, true)            // version made by
    cv.setUint16(6, 20, true)            // version needed
    cv.setUint16(8, 0, true)             // flags
    cv.setUint16(10, 0, true)            // compression
    cv.setUint16(12, 0, true)            // mod time
    cv.setUint16(14, 0, true)            // mod date
    cv.setUint32(16, crc, true)          // crc32
    cv.setUint32(20, dataBytes.length, true)  // compressed size
    cv.setUint32(24, dataBytes.length, true)  // uncompressed size
    cv.setUint16(28, nameBytes.length, true)  // filename length
    cv.setUint16(30, 0, true)            // extra field length
    cv.setUint16(32, 0, true)            // comment length
    cv.setUint16(34, 0, true)            // disk start
    cv.setUint16(36, 0, true)            // internal attrs
    cv.setUint32(38, 0, true)            // external attrs
    cv.setUint32(42, offset, true)       // relative offset
    ce.set(nameBytes, 46)

    centralEntries.push(ce)
    offset += 30 + nameBytes.length + dataBytes.length
  }

  // end of central directory
  const cdOffset = offset
  let cdSize = 0
  for (const ce of centralEntries) cdSize += ce.length

  const eocd = new Uint8Array(22)
  const ev = new DataView(eocd.buffer)
  ev.setUint32(0, 0x06054b50, true)      // signature
  ev.setUint16(4, 0, true)               // disk number
  ev.setUint16(6, 0, true)               // disk with CD
  ev.setUint16(8, filesCount(files), true)   // entries on disk
  ev.setUint16(10, filesCount(files), true)   // total entries
  ev.setUint32(12, cdSize, true)          // CD size
  ev.setUint32(16, cdOffset, true)        // CD offset
  ev.setUint16(20, 0, true)              // comment length

  // concat all
  const all: Uint8Array[] = [...localHeaders, ...centralEntries, eocd]
  const total = all.reduce((s, a) => s + a.length, 0)
  const result = new Uint8Array(total)
  let pos = 0
  for (const a of all) {
    result.set(a, pos)
    pos += a.length
  }
  return result
}

function filesCount(files: Record<string, string>): number {
  return Object.keys(files).length
}

/** CRC32 计算 */
function crc32(data: Uint8Array): number {
  let crc = 0xffffffff
  for (const byte of data) {
    crc ^= byte
    for (let i = 0; i < 8; i++) {
      crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0)
    }
  }
  return (crc ^ 0xffffffff) >>> 0
}

// ── 缓存 ──

export interface E2ETestData {
  novelId: string
  packageId: string
  chapterNum: string
  volumeNum: string
  docId: string
  arcId: string
  foreshadowIds: string[]
}

const API_BASE = 'http://127.0.0.1:8765/api'

let _cached: E2ETestData | null = null

/** 获取测试数据（有缓存则直接返回） */
export function getTestData(): E2ETestData {
  if (_cached) return _cached
  // 缓存未命中时返回占位值（beforeAll 应该已经执行过 setup）
  return {
    novelId: '__uninitialized__',
    packageId: '__uninitialized__',
    chapterNum: '1',
    volumeNum: '1',
    docId: '__uninitialized__',
    arcId: '__uninitialized__',
    foreshadowIds: [],
  }
}

/** 调用后端 API 创建测试数据，返回真实 ID */
export async function setupTestData(request: APIRequestContext): Promise<E2ETestData> {
  if (_cached) return _cached

  // 1. 构建 ZIP
  const files: Record<string, string> = { 'manifest.yaml': MANIFEST, ...DOCS }
  const zipBytes = buildZip(files)

  // 2. 获取 Package（先查已有，再导入）
  let packageId: string
  const listResp = await request.get(`${API_BASE}/packages`)
  if (listResp.ok()) {
    const list = await listResp.json()
    const packages: Array<{ id: string; name: string }> = list.packages || []
    const existing = packages.find((p) => p.name.includes('玄黄界') || p.name === '玄黄界基础设定')
    if (existing) {
      packageId = existing.id
      console.log('[test-data] reusing existing package:', existing.name, packageId)
    }
  }

  if (!packageId) {
    const importResp = await request.post(`${API_BASE}/packages/import/zip`, {
      multipart: {
        file: {
          name: 'sample.zip',
          mimeType: 'application/zip',
          buffer: Buffer.from(zipBytes),
        },
      },
    })
    if (importResp.ok()) {
      const importJson = await importResp.json()
      packageId = importJson.package?.id || importJson.package_id
    } else {
      const body = await importResp.text()
      console.warn('[test-data] package import failed:', importResp.status(), body)
      throw new Error(`Package import failed: ${importResp.status()} ${body}`)
    }
  }
  if (!packageId) throw new Error('No package_id obtained')

  // 3. 创建 Novel（幂等：已存在则直接使用已有 Novel ID）
  let novelId = ''
  const existingNovelResp = await request.get(`${API_BASE}/writing/novels`)
  if (existingNovelResp.ok()) {
    const list = await existingNovelResp.json()
    const novels: Array<{ id: string; novel_id?: string }> = list.novels || []
    const existing = novels.find((n) => (n.novel_id || n.id) === 'e2e-test-novel-001')
    if (existing) {
      novelId = existing.novel_id || existing.id
      console.log('[test-data] reusing existing novel:', novelId)
    }
  }

  if (!novelId) {
    const novelResp = await request.post(`${API_BASE}/writing/novels`, {
      data: { title: 'E2E测试·仙武纪元', package_id: packageId, novel_id: 'e2e-test-novel-001' },
    })
    if (!novelResp.ok()) {
      const body = await novelResp.text()
      console.warn('[test-data] novel creation failed:', novelResp.status(), body)
    } else {
      const novelJson = await novelResp.json()
      novelId = novelJson.novel_id || novelJson.novel?.id || novelJson.id
    }
  }
  if (!novelId) throw new Error('Failed to obtain novel_id')
  // 4. 写第一章（幂等：已有章节则跳过，避免 LLM 阻塞 beforeAll）
  let hasExistingChapter = false
  try {
    const checkChResp = await request.get(`${API_BASE}/writing/${novelId}/chapters`, { timeout: 10000 })
    if (checkChResp.ok()) {
      const chapters = await checkChResp.json()
      const list = chapters?.chapters || chapters || []
      hasExistingChapter = Array.isArray(list) && list.length > 0
    }
  } catch { /* ignore */ }

  if (hasExistingChapter) {
    console.log("[test-data] chapter already exists, skipping write")
  } else {
    const chResp = await request.post(`${API_BASE}/writing/chapters`, {
      timeout: 90000,
      data: {
        novel_id: novelId,
        chapter_number: 1,
        chapter_title: '第一章 废灵根觉醒',
        scene_description: '叶凡在废弃炼丹室中意外吸入远古丹气，体内废灵根产生异变',
        characters_in_scene: ['叶凡', '墨渊'],
      },
    })

    if (!chResp.ok()) {
      const body = await chResp.text()
      console.warn("[test-data] chapter write failed (non-fatal):", chResp.status(), body)
    }
  }
  // 5. 创建测试伏笔（2 条 — 不走 LLM，纯 DB INSERT）
  let foreshadowIds: string[] = []
  for (const fs of [
    { description: '叶凡的废灵根实为远古圣脉封印', planted_chapter: 1, trigger_chapter: 3, status: 'planted' },
    { description: '墨渊暗中监视叶凡的一举一动', planted_chapter: 1, trigger_chapter: 2, status: 'planted' },
  ]) {
    const fsResp = await request.post(`${API_BASE}/writing/foreshadows/${novelId}`, { data: fs })
    if (fsResp.ok()) {
      const fsJson = await fsResp.json()
      foreshadowIds.push(fsJson.id)
    } else {
      console.warn('[test-data] foreshadow create failed:', fsResp.status(), await fsResp.text())
    }
  }
  // 6. 创建测试角色弧光（幂等：已存在则复用）
  let arcId = ""
  try {
    const listArcResp = await request.get(`${API_BASE}/writing/${novelId}/arcs`, { timeout: 10000 })
    if (listArcResp.ok()) {
      const arcs = await listArcResp.json()
      const arcList = arcs?.arcs || []
      const existing = arcList.find((a: { id: string }) => a.id === "e2e-test-arc-001")
      if (existing) {
        arcId = existing.id
        console.log("[test-data] arc already exists, reusing:", arcId)
      }
    }
  } catch { /* ignore */ }

  if (!arcId) {
    const arcResp = await request.post(`${API_BASE}/writing/${novelId}/arcs`, {
      data: {
        id: "e2e-test-arc-001",
        character_name: "叶凡",
        volume: 1,
        start_state: "废灵根少年，受人欺凌",
        end_state: "觉醒圣脉，初露锋芒",
        key_events: [
          { chapter: 1, event: "废灵根觉醒" },
          { chapter: 2, event: "首次修炼成功" },
        ],
        arc_type: "成长型",
      },
    })
    if (arcResp.ok()) {
      const arcJson = await arcResp.json()
      arcId = arcJson.id
    } else {
      console.warn("[test-data] arc create failed:", arcResp.status(), await arcResp.text())
    }
  }

  _cached = {
    novelId,
    packageId,
    chapterNum: '1',
    volumeNum: '1',
    docId: 'docs/physics_decl.md',
    arcId,
    foreshadowIds,
  }

  console.log('[test-data] setup complete:', _cached)
  return _cached
}