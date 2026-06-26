/**
 * views/subculture/constants/typeBadgeConfig.ts 单元测试 (D5 — 类型徽章配色映射)
 *
 * 验证：
 *  - 5 类型（terminology/meme/style/reference/preference）配色 + 图标 + 文字映射
 *  - unknown 类型回退到 UNKNOWN_BADGE_CONFIG
 *  - getBadgeConfig 对未知类型触发 console.warn
 *  - null / undefined 回退
 *
 * 关联 spec: L4-212 scenario "5 类型徽章配色映射" / "未知类型回退"
 * 关联决策: design.md D5
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { Tag, Zap, Palette, Bookmark, Users, HelpCircle } from 'lucide-vue-next'
import {
  TYPE_BADGE_CONFIG,
  UNKNOWN_BADGE_CONFIG,
  getBadgeConfig,
  type EntryType,
  type TypeBadgeConfig,
} from './typeBadgeConfig'

describe('typeBadgeConfig — 5 类型配色映射 (D5, L4-212)', () => {
  it('TYPE_BADGE_CONFIG 含 5 个类型键', () => {
    const keys = Object.keys(TYPE_BADGE_CONFIG).sort()
    expect(keys).toEqual(['meme', 'preference', 'reference', 'style', 'terminology'])
  })

  it('terminology: 蓝色 #3B82F6 + Tag 图标 + "术语"', () => {
    const cfg = TYPE_BADGE_CONFIG.terminology
    expect(cfg.color).toBe('#3B82F6')
    expect(cfg.icon).toBe(Tag)
    expect(cfg.label).toBe('术语')
  })

  it('meme: 橙色 #F97316 + Zap 图标 + "梗"', () => {
    const cfg = TYPE_BADGE_CONFIG.meme
    expect(cfg.color).toBe('#F97316')
    expect(cfg.icon).toBe(Zap)
    expect(cfg.label).toBe('梗')
  })

  it('style: 紫色 #7C3AED + Palette 图标 + "风格"', () => {
    const cfg = TYPE_BADGE_CONFIG.style
    expect(cfg.color).toBe('#7C3AED')
    expect(cfg.icon).toBe(Palette)
    expect(cfg.label).toBe('风格')
  })

  it('reference: 绿色 #10B981 + Bookmark 图标 + "参考"', () => {
    const cfg = TYPE_BADGE_CONFIG.reference
    expect(cfg.color).toBe('#10B981')
    expect(cfg.icon).toBe(Bookmark)
    expect(cfg.label).toBe('参考')
  })

  it('preference: 黄色 #EAB308 + Users 图标 + "圈层"', () => {
    const cfg = TYPE_BADGE_CONFIG.preference
    expect(cfg.color).toBe('#EAB308')
    expect(cfg.icon).toBe(Users)
    expect(cfg.label).toBe('圈层')
  })

  it('每个配置项结构完整 (color/icon/label)', () => {
    const types: EntryType[] = ['terminology', 'meme', 'style', 'reference', 'preference']
    for (const t of types) {
      const cfg: TypeBadgeConfig = TYPE_BADGE_CONFIG[t]
      expect(cfg).toBeDefined()
      expect(typeof cfg.color).toBe('string')
      expect(cfg.color).toMatch(/^#[0-9A-Fa-f]{6}$/)
      expect(cfg.icon).toBeTruthy()
      expect(typeof cfg.label).toBe('string')
      expect(cfg.label.length).toBeGreaterThan(0)
    }
  })
})

describe('typeBadgeConfig — unknown 回退 (D5, L4-212 "未知类型回退")', () => {
  beforeEach(() => {
    vi.spyOn(console, 'warn').mockImplementation(() => {}).mockClear()
  })

  it('UNKNOWN_BADGE_CONFIG: 灰色 #9CA3AF + HelpCircle 图标 + "未知"', () => {
    expect(UNKNOWN_BADGE_CONFIG.color).toBe('#9CA3AF')
    expect(UNKNOWN_BADGE_CONFIG.icon).toBe(HelpCircle)
    expect(UNKNOWN_BADGE_CONFIG.label).toBe('未知')
  })

  it('getBadgeConfig(未知字符串) 返回 UNKNOWN_BADGE_CONFIG 并 console.warn', () => {
    const cfg = getBadgeConfig('not-a-real-type')
    expect(cfg).toBe(UNKNOWN_BADGE_CONFIG)
    expect(console.warn).toHaveBeenCalledTimes(1)
    expect((console.warn as ReturnType<typeof vi.fn>).mock.calls[0][0]).toContain('not-a-real-type')
  })

  it('getBadgeConfig(null) 返回 UNKNOWN_BADGE_CONFIG 并 console.warn', () => {
    const cfg = getBadgeConfig(null)
    expect(cfg).toBe(UNKNOWN_BADGE_CONFIG)
    expect(console.warn).toHaveBeenCalled()
  })

  it('getBadgeConfig(undefined) 返回 UNKNOWN_BADGE_CONFIG 并 console.warn', () => {
    const cfg = getBadgeConfig(undefined)
    expect(cfg).toBe(UNKNOWN_BADGE_CONFIG)
    expect(console.warn).toHaveBeenCalled()
  })

  it('getBadgeConfig(已知类型) 返回对应配置且不 warn', () => {
    const cfg = getBadgeConfig('meme')
    expect(cfg).toBe(TYPE_BADGE_CONFIG.meme)
    expect(console.warn).not.toHaveBeenCalled()
  })
})
