/**
 * usePackageActions — 亚文化包操作统一入口 composable (D2)
 *
 * 命令面板「操作」组与 PackageDetailView「更多 ⋯」下拉共用此 composable，
 * 保证单一代码路径（spec L4-215 scenario "命令面板触发等价"）。
 *
 * 从 PackageDetailView.vue 行 561-586 提取 reparse/extractToLibrary 等逻辑，
 * 行为不变，仅迁移到 composable 以便复用。
 *
 * 关联 spec: L4-215 "触发重新解析" / "触发删除包" / "重新解析中禁用" / "提取到库已提取"
 * 关联决策: design.md D2
 *
 * @param packageId 响应式包 ID；null 时所有操作 disabled
 */
import { computed, reactive, watch } from 'vue'
import type { Ref } from 'vue'
import { useRouter } from 'vue-router'
import { useMessage } from 'naive-ui'
import api from '../../../api/client'
import { extractFromPackage } from '../../../api/subcultureLibrary'
import { usePackagesStore } from '../../../stores/packages'

type ActionState = 'idle' | 'loading' | 'disabled'

interface PackageActionsState {
  reparse: ActionState
  validate: ActionState
  extract: ActionState
  export: ActionState
  delete: ActionState
  syncNovel: ActionState
  viewGraph: ActionState
  /** 删除二次确认弹窗 open 状态 */
  deleteConfirmOpen: boolean
}

interface DeleteConfirmHandle {
  /** 确认删除 → 调 DELETE API + 跳转 + 关闭弹窗 */
  confirm: () => Promise<void>
  /** 取消删除 → 仅关闭弹窗 */
  cancel: () => void
}

export function usePackageActions(packageId: Ref<string | null>) {
  const router = useRouter()
  const message = useMessage()
  const packagesStore = usePackagesStore()

  const id = computed(() => packageId.value)

  const states = reactive<PackageActionsState>({
    reparse: 'idle',
    validate: 'idle',
    extract: 'idle',
    export: 'idle',
    delete: 'idle',
    syncNovel: 'idle',
    viewGraph: 'idle',
    deleteConfirmOpen: false,
  })

  // packageId 为 null 时所有操作 disabled
  watch(
    id,
    (v) => {
      const next: ActionState = v ? 'idle' : 'disabled'
      states.reparse = states.reparse === 'loading' ? 'loading' : next
      states.validate = states.validate === 'loading' ? 'loading' : next
      states.extract = states.extract === 'loading' ? 'loading' : next
      states.export = states.export === 'loading' ? 'loading' : next
      states.delete = next
      states.syncNovel = states.syncNovel === 'loading' ? 'loading' : next
      states.viewGraph = next
    },
    { immediate: true },
  )

  /** 重新解析（D3 同步事务） */
  async function reparse(): Promise<void> {
    if (!id.value || states.reparse === 'loading') return
    states.reparse = 'loading'
    try {
      const res = await api.post(`/packages/${id.value}/reparse`)
      message.success(`已重新解析 ${res.data.reclassified} 份文档`)
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } }
      message.error(err.response?.data?.detail || '重新解析失败')
    } finally {
      states.reparse = id.value ? 'idle' : 'disabled'
    }
  }

  /** 验证 — 返回 report 供调用方渲染 */
  async function validate(): Promise<unknown> {
    if (!id.value) return null
    states.validate = 'loading'
    try {
      const res = await api.post(`/packages/${id.value}/validate`)
      return res.data.report
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } }
      message.error(err.response?.data?.detail || '验证失败')
      return null
    } finally {
      states.validate = id.value ? 'idle' : 'disabled'
    }
  }

  /** 提取到库（D7 兜底入口，spec import-extract-merge scenario 7-9） */
  async function extractToLibrary(): Promise<void> {
    if (!id.value || states.extract === 'loading') return
    states.extract = 'loading'
    try {
      const res = await extractFromPackage({ package_id: id.value })
      const created = res.data?.count ?? 0
      if (created === 0) {
        message.info('该包条目已存在，未产生新条目')
      } else {
        message.success(`已提取 ${created} 个条目到库`)
      }
      router.push(`/subculture-library?package=${id.value}`)
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } }
      const detail = err.response?.data?.detail || (e as Error)?.message || '未知错误'
      message.error(`提取失败：${detail}`)
    } finally {
      states.extract = id.value ? 'idle' : 'disabled'
    }
  }

  /** 导出包为 ZIP */
  async function exportPackage(): Promise<void> {
    if (!id.value) return
    states.export = 'loading'
    try {
      const res = await api.get(`/packages/${id.value}/export`, { responseType: 'blob' })
      const url = URL.createObjectURL(res.data as Blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `package_${id.value}.zip`
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      // 错误已由拦截器统一上报
    } finally {
      states.export = id.value ? 'idle' : 'disabled'
    }
  }

  /**
   * 删除包 — 内置二次确认 hook。
   *
   * 调用此方法仅打开确认弹窗（states.deleteConfirmOpen = true），
   * 返回 { confirm, cancel } 供弹窗按钮绑定。
   *
   * spec L4-215 scenario "点击删除弹确认框" / "确认删除" / "取消删除"
   */
  function deletePackage(): DeleteConfirmHandle {
    if (!id.value) {
      return {
        confirm: async () => {},
        cancel: () => {},
      }
    }
    states.deleteConfirmOpen = true
    return {
      confirm: async () => {
        try {
          await packagesStore.deletePackage(id.value as string)
          states.deleteConfirmOpen = false
          router.push('/')
        } catch {
          // 错误已由拦截器统一上报
        }
      },
      cancel: () => {
        states.deleteConfirmOpen = false
      },
    }
  }

  /** 同步到 Novel */
  async function syncToNovel(novelId: string): Promise<void> {
    if (!id.value || states.syncNovel === 'loading') return
    states.syncNovel = 'loading'
    try {
      const res = await api.post(`/packages/${id.value}/sync-to-novel/${novelId}`)
      message.success(`已同步 ${res.data.package_name} → Novel`)
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } }
      message.error(err.response?.data?.detail || '同步失败')
    } finally {
      states.syncNovel = id.value ? 'idle' : 'disabled'
    }
  }

  /** 查看依赖图（跳转 GraphView） */
  function viewGraph(): void {
    if (!id.value) return
    router.push(`/packages/${id.value}/graph`)
  }

  return {
    states,
    reparse,
    validate,
    extractToLibrary,
    exportPackage,
    deletePackage,
    syncToNovel,
    viewGraph,
  }
}
