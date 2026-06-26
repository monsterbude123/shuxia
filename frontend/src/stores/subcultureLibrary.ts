/**
 * 亚文化库 URL query 状态同步 (D8 — URL 状态管理)
 *
 * 纯 query string URL 状态：?package=&entry=&tab=&source_doc_file=
 * 用 useRoute + useRouter 双向同步，router.replace 避免污染 history。
 *
 * 关联 spec: subculture-library-browse scenario 11（URL 状态可分享）
 * 关联决策: design.md D8
 *
 * 使用：
 *   const { selectedPackageId, selectedEntryId, selectedTab, sourceDocFileFilter,
 *           setPackage, setEntry, setTab, setSourceDocFile } = useSubcultureLibrary()
 */
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

export function useSubcultureLibrary() {
  const route = useRoute()
  const router = useRouter()

  // ── 从 URL query 派生（只读 computed） ──

  /** 当前选中的包 ID（?package=pkg-001），无则为 null */
  const selectedPackageId = computed<string | null>(
    () => (route.query.package as string | null) ?? null,
  )

  /** 当前选中的条目 ID（?entry=item-abc），无则为 null */
  const selectedEntryId = computed<string | null>(
    () => (route.query.entry as string | null) ?? null,
  )

  /** 当前选中的 Tab（?tab=list|diff），默认 "list" */
  const selectedTab = computed<string>(() => (route.query.tab as string) || 'list')

  /** 原文文件筛选器（?source_doc_file=glossary.md），无则为 null */
  const sourceDocFileFilter = computed<string | null>(
    () => (route.query.source_doc_file as string | null) ?? null,
  )

  // ── P1.3 扩展（06-26-subculture-ux-redesign, D3/D4） ──

  /** 类型筛选（?type=meme），无则为 null — spec L4-213 "类型筛选写入 URL" */
  const selectedType = computed<string | null>(
    () => (route.query.type as string | null) ?? null,
  )

  /** split-view 模式（?view=diff），无则为 null — spec L4-211 "视图状态写入 URL" */
  const viewMode = computed<string | null>(
    () => (route.query.view as string | null) ?? null,
  )

  /** 条目搜索关键词（?q=edgerunner），无则为 null — spec L4-210 "搜索亚文化条目带关键词跳转" */
  const entryQuery = computed<string | null>(
    () => (route.query.q as string | null) ?? null,
  )

  /** 包搜索关键词（?package_q=玄黄），无则为 null — spec L4-210 "搜索亚文化包带关键词跳转" */
  const packageQuery = computed<string | null>(
    () => (route.query.package_q as string | null) ?? null,
  )

  // ── 设置器（写回 URL query，用 replace 不污染 history） ──

  function setPackage(pkgId: string | null) {
    router.replace({ query: { ...route.query, package: pkgId ?? undefined } })
  }

  function setEntry(entryId: string | null) {
    router.replace({ query: { ...route.query, entry: entryId ?? undefined } })
  }

  function setTab(tab: string) {
    router.replace({ query: { ...route.query, tab } })
  }

  function setSourceDocFile(file: string | null) {
    router.replace({ query: { ...route.query, source_doc_file: file ?? undefined } })
  }

  function setType(type: string | null) {
    router.replace({ query: { ...route.query, type: type ?? undefined } })
  }

  function setView(view: string | null) {
    router.replace({ query: { ...route.query, view: view ?? undefined } })
  }

  function setEntryQuery(q: string | null) {
    router.replace({ query: { ...route.query, q: q ?? undefined } })
  }

  function setPackageQuery(q: string | null) {
    router.replace({ query: { ...route.query, package_q: q ?? undefined } })
  }

  return {
    // D8 既有（保留契约）
    selectedPackageId,
    selectedEntryId,
    selectedTab,
    sourceDocFileFilter,
    setPackage,
    setEntry,
    setTab,
    setSourceDocFile,
    // P1.3 新增（D3/D4）
    selectedType,
    viewMode,
    entryQuery,
    packageQuery,
    setType,
    setView,
    setEntryQuery,
    setPackageQuery,
  }
}
