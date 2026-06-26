/**
 * 亚文化条目类型徽章配色映射 (D5 — 类型徽章常量)
 *
 * 单一来源：5 类型（terminology/meme/style/reference/preference）的配色 + 图标 + 文字。
 * 被 TypeBadge.vue / FilterChips.vue / EntryKpiCard.vue / 右栏详情头复用，
 * 保证配色一致性（spec L4-212 scenario "5 类型徽章配色映射" / L4-213 scenario "类型 chip 配色一致"）。
 *
 * 关联 spec: L4-212 "5 类型徽章配色映射" / "未知类型回退" / "色盲可达性"
 * 关联决策: design.md D5
 */

import type { Component } from 'vue'
import { Tag, Zap, Palette, Bookmark, Users, HelpCircle } from 'lucide-vue-next'

/** 亚文化条目 5 种类型（与 subculture_library.type CHECK 约束一致） */
export type EntryType = 'terminology' | 'meme' | 'style' | 'reference' | 'preference'

/** 徽章配置：颜色 + 图标 + 文字（色盲可达性三重冗余，spec L4-212 "色盲可达性"） */
export interface TypeBadgeConfig {
  /** 主色（HEX，用于文字 + 边框 + 背景透明度衍生） */
  color: string
  /** lucide-vue-next 图标组件 */
  icon: Component
  /** 中文标签 */
  label: string
}

/** 5 类型 → 配置映射 */
export const TYPE_BADGE_CONFIG: Record<EntryType, TypeBadgeConfig> = {
  terminology: { color: '#3B82F6', icon: Tag, label: '术语' },
  meme: { color: '#F97316', icon: Zap, label: '梗' },
  style: { color: '#7C3AED', icon: Palette, label: '风格' },
  reference: { color: '#10B981', icon: Bookmark, label: '参考' },
  preference: { color: '#EAB308', icon: Users, label: '圈层' },
}

/** 未知类型回退配置（灰色 + HelpCircle + "未知"） */
export const UNKNOWN_BADGE_CONFIG: TypeBadgeConfig = {
  color: '#9CA3AF',
  icon: HelpCircle,
  label: '未知',
}

/**
 * 根据 type 字符串获取徽章配置。
 *
 * - 已知 EntryType → 返回 TYPE_BADGE_CONFIG[type]
 * - 未知 / null / undefined → 返回 UNKNOWN_BADGE_CONFIG 并 console.warn
 *
 * spec L4-212 scenario "未知类型回退"
 */
export function getBadgeConfig(type: string | null | undefined): TypeBadgeConfig {
  if (type && type in TYPE_BADGE_CONFIG) {
    return TYPE_BADGE_CONFIG[type as EntryType]
  }
  console.warn(`[typeBadge] unknown type: ${type}`)
  return UNKNOWN_BADGE_CONFIG
}
