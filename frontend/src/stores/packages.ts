import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '../api/client'

export interface StoredPackage {
  id: string
  name: string
  version: string
  author: string
  description: string
  compatible_genres: string[]
  entries_count: number
  import_time: string
}

export const usePackagesStore = defineStore('packages', () => {
  const packages = ref<StoredPackage[]>([])
  const loading = ref(false)
  const error = ref('')
  const sortBy = ref('import_time')
  const searchQuery = ref('')

  const filteredPackages = computed(() => {
    let result = [...packages.value]
    if (searchQuery.value) {
      const q = searchQuery.value.toLowerCase()
      result = result.filter(p =>
        p.name.toLowerCase().includes(q) ||
        p.description.toLowerCase().includes(q)
      )
    }
    if (sortBy.value === 'name') {
      result.sort((a, b) => a.name.localeCompare(b.name))
    } else if (sortBy.value === 'version') {
      result.sort((a, b) => b.version.localeCompare(a.version))
    }
    return result
  })

  async function fetchPackages() {
    loading.value = true
    error.value = ''
    try {
      const res = await api.get('/packages', {
        params: { sort: sortBy.value, search: searchQuery.value }
      })
      packages.value = res.data.packages || []
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : '加载失败'
    } finally {
      loading.value = false
    }
  }

  async function deletePackage(id: string) {
    await api.delete(`/packages/${id}`)
    packages.value = packages.value.filter(p => p.id !== id)
  }

  return { packages, loading, error, sortBy, searchQuery, filteredPackages, fetchPackages, deletePackage }
})
