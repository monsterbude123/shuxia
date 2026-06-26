/**
 * useEntryList — 亚文化条目列表过滤 composable (P4.1, D4)
 *
 * 4 维过滤：packageId / type / q / sourceDocFile
 *  - packageId: 筛 source_package_id；'__manual__' 哨兵值表示 source_package_id=null
 *  - type: 筛 type 字段
 *  - q: 在 name / tags / content.entries key/value 中匹配（大小写不敏感）
 *  - sourceDocFile: 筛 source_doc_file 字段
 *
 * 调用 GET /api/v1/subculture-library 一次性拉全量，前端 filter（避免每次 filter 变化都打 API）。
 * refresh() 重新拉取数据。
 *
 * 关联 spec: L4-212 scenario "搜索后虚拟滚动重置"
 * 关联决策: design.md D4
 */
import { computed, ref } from 'vue'
import type { ComputedRef, Ref } from 'vue'
import {
  listSubcultureItems,
  type SubcultureLibraryItem,
} from '../../../api/subcultureLibrary'

/** 手工条目包 ID 哨兵值（与 FilterChips.vue MANUAL_PACKAGE_ID 一致） */
export const MANUAL_PACKAGE_ID = '__manual__'

export interface EntryListFilter {
  packageId: string | null
  type: string | null
  q: string | null
  sourceDocFile: string | null
}

export function useEntryList(filter: ComputedRef<EntryListFilter> | Ref<EntryListFilter>) {
  const allItems = ref<SubcultureLibraryItem[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  /** 调 API 拉取全量条目 */
  async function refresh(): Promise<void> {
    loading.value = true
    error.value = null
    try {
      const { data } = await listSubcultureItems()
      allItems.value = data.items || []
    } catch (e: unknown) {
      const err = e as Error
      error.value = err.message || '加载条目失败'
      allItems.value = []
    } finally {
      loading.value = false
    }
  }

  /** 4 维过滤：基于 filter computed 派生 */
  const entries = computed<SubcultureLibraryItem[]>(() => {
    const f = filter.value
    let list = allItems.value

    // packageId 维度
    if (f.packageId) {
      if (f.packageId === MANUAL_PACKAGE_ID) {
        list = list.filter((i) => i.source_package_id === null)
      } else {
        list = list.filter((i) => i.source_package_id === f.packageId)
      }
    }

    // type 维度
    if (f.type) {
      list = list.filter((i) => i.type === f.type)
    }

    // q 维度：name / tags / content.entries key/value 大小写不敏感
    if (f.q) {
      const term = f.q.trim().toLowerCase()
      if (term) {
        list = list.filter((i) => {
          if ((i.name || '').toLowerCase().includes(term)) return true
          if (i.tags && i.tags.some((t) => t.toLowerCase().includes(term))) return true
          const entriesArr = i.content?.entries || []
          return entriesArr.some(
            (e) =>
              (e.key || '').toLowerCase().includes(term) ||
              (e.value || '').toLowerCase().includes(term),
          )
        })
      }
    }

    // sourceDocFile 维度
    if (f.sourceDocFile) {
      list = list.filter((i) => i.source_doc_file === f.sourceDocFile)
    }

    return list
  })

  return {
    entries,
    loading,
    error,
    refresh,
  }
}
