/**
 * 模块测试辅助 — 从 manifest 中按视图名筛选路由和按钮
 */
import { loadManifest } from './goto'

export type ManifestEntry = ReturnType<typeof loadManifest>

/** 按视图名筛选路由 */
export function filterRoutes(manifest: ManifestEntry, views: string[]) {
  return manifest.routes.filter((r) => views.includes(r.view))
}

/** 按视图名筛选按钮（匹配 file 路径中包含的 view 名） */
export function filterButtons(manifest: ManifestEntry, views: string[]) {
  return manifest.buttons.filter((b) => views.some((v) => b.file.includes(v)))
}

/** 生成截图文件名前缀 */
export function ssPrefix(view: string, idx: number): string {
  const num = String(idx + 1).padStart(2, '0')
  return `route-${num}-${view}`
}
