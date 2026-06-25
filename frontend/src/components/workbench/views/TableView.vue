<template>
  <div class="tv-root">
    <!-- 工具栏：搜索 + 刷新 + 状态 -->
    <div class="tv-toolbar">
      <n-input
        v-model:value="searchQuery"
        placeholder="搜索角色名..."
        size="tiny"
        clearable
        style="width: 180px"
      >
        <template #prefix>
          <n-icon><Search /></n-icon>
        </template>
      </n-input>
      <n-tag size="tiny" :bordered="false" type="info">
        {{ filteredData.length }} / {{ tableData.length }} 角色
      </n-tag>
      <n-button size="tiny" quaternary @click="loadData" :loading="loading" title="刷新">
        <template #icon><n-icon><RefreshCw /></n-icon></template>
      </n-button>
    </div>

    <div v-if="loading && tableData.length === 0" class="tv-state">
      <n-spin size="medium" />
      <n-text depth="3" style="margin-top: 8px">正在加载角色数据...</n-text>
    </div>

    <div v-else-if="error" class="tv-state">
      <n-result status="error" :title="error" size="small">
        <template #footer>
          <n-button size="tiny" @click="loadData">重试</n-button>
        </template>
      </n-result>
    </div>

    <div v-else-if="tableData.length === 0" class="tv-state">
      <n-empty description="暂无角色数据" size="small">
        <template #extra>
          <n-text depth="3">请先运行剧情设计以生成角色</n-text>
        </template>
      </n-empty>
    </div>

    <n-data-table
      v-else
      :columns="columns"
      :data="filteredData"
      :bordered="false"
      :single-line="false"
      size="small"
      :row-key="(row: CharacterRow) => row.id"
      :max-height="tableMaxHeight"
      virtual-scroll
    />
  </div>
</template>

<script setup lang="ts">
import { h, ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { NDataTable, NTag, NInput, NButton, NIcon, NSpin, NResult, NEmpty, NText, useMessage } from 'naive-ui'
import type { DataTableColumns } from 'naive-ui'
import { Search, RefreshCw, Check, X, Edit3 } from 'lucide-vue-next'
import { getCharacters, patchCastRelation } from '../../../api/writing'

const route = useRoute()
const message = useMessage()
const novelId = computed(() => (route.params.novelId as string) || '')

interface CharacterRelation {
  target: string
  type: string
  description?: string
}

interface CastRelation {
  id: string
  novel_id: string
  character_name: string
  relations: string
  created_at?: string
  updated_at?: string
}

interface ImportedCharacter {
  name: string
  role?: string
  traits?: string[] | string
  description?: string
  source?: string
}

interface CharacterRow {
  id: string
  name: string
  role: string
  traits: string[]
  relations: CharacterRelation[]
  relationCount: number
  source: string
}

const loading = ref(false)
const error = ref('')
const searchQuery = ref('')
const tableData = ref<CharacterRow[]>([])
const tableMaxHeight = ref(600)

// 内联编辑状态
const editingId = ref<string | null>(null)
const editingValue = ref('')
const saving = ref(false)

function parseRelations(raw: string): CharacterRelation[] {
  try {
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function parseTraits(raw: string[] | string | undefined): string[] {
  if (!raw) return []
  if (Array.isArray(raw)) return raw
  if (typeof raw === 'string') return raw.split(',').map(s => s.trim()).filter(Boolean)
  return []
}

function relTagType(type: string): 'success' | 'error' | 'warning' | 'info' | 'default' {
  const map: Record<string, 'success' | 'error' | 'warning' | 'info' | 'default'> = {
    '盟友': 'success',
    '敌人': 'error',
    '师徒': 'warning',
    '合作': 'info',
    '对抗': 'error',
    '竞争': 'warning',
    '压制': 'error',
    '中立': 'default',
    '利用': 'default',
  }
  return map[type] || 'default'
}

const columns = computed<DataTableColumns<CharacterRow>>(() => [
  {
    title: '角色名',
    key: 'name',
    sorter: (a, b) => a.name.localeCompare(b.name),
    width: 140,
    render: (row) => {
      if (editingId.value === row.id) {
        return h('div', { class: 'tv-edit-cell' }, [
          h(NInput, {
            value: editingValue.value,
            'onUpdate:value': (v: string) => { editingValue.value = v },
            size: 'tiny',
            autofocus: true,
            style: 'width: 100px',
            onKeydown: (e: KeyboardEvent) => {
              if (e.key === 'Enter') saveEdit(row)
              if (e.key === 'Escape') cancelEdit()
            },
          }),
          h(NButton, {
            size: 'tiny',
            quaternary: true,
            type: 'success',
            loading: saving.value,
            onClick: () => saveEdit(row),
          }, { icon: () => h(NIcon, null, { default: () => h(Check) }) }),
          h(NButton, {
            size: 'tiny',
            quaternary: true,
            onClick: cancelEdit,
          }, { icon: () => h(NIcon, null, { default: () => h(X) }) }),
        ])
      }
      return h('div', { class: 'tv-name-cell' }, [
        h('span', { class: 'tv-name-text' }, row.name),
        h(NButton, {
          size: 'tiny',
          quaternary: true,
          text: true,
          onClick: () => startEdit(row),
        }, { icon: () => h(NIcon, { size: 12 }, { default: () => h(Edit3) }) }),
      ])
    },
  },
  {
    title: '分类',
    key: 'role',
    sorter: (a, b) => a.role.localeCompare(b.role),
    width: 90,
    render: (row) => {
      const typeMap: Record<string, 'success' | 'error' | 'warning' | 'info' | 'default'> = {
        '主角': 'success',
        '女主': 'error',
        '反派': 'error',
        '配角': 'warning',
        '中立': 'info',
      }
      const type = typeMap[row.role] || 'default'
      return h(NTag, { size: 'tiny', type, bordered: false, round: true }, { default: () => row.role })
    },
  },
  {
    title: '关系数',
    key: 'relationCount',
    sorter: (a, b) => a.relationCount - b.relationCount,
    width: 80,
    render: (row) => h('span', { class: 'tv-num' }, String(row.relationCount)),
  },
  {
    title: '关系详情',
    key: 'relations',
    width: 280,
    render: (row) => {
      if (row.relations.length === 0) {
        return h(NText, { depth: 3, style: 'font-size: 12px' }, { default: () => '暂无关系' })
      }
      return h('div', { class: 'tv-rels' },
        row.relations.slice(0, 4).map((rel, i) =>
          h('div', { class: 'tv-rel-item', key: i }, [
            h('span', { class: 'tv-rel-arrow' }, '→'),
            h('span', { class: 'tv-rel-target' }, rel.target),
            h(NTag, { size: 'tiny', type: relTagType(rel.type), bordered: false, round: true }, { default: () => rel.type }),
          ]),
        ),
      )
    },
  },
  {
    title: '特质',
    key: 'traits',
    width: 200,
    render: (row) => {
      if (row.traits.length === 0) {
        return h(NText, { depth: 3, style: 'font-size: 12px' }, { default: () => '-' })
      }
      return h('div', { class: 'tv-traits' },
        row.traits.slice(0, 5).map((t) =>
          h(NTag, { size: 'tiny', bordered: false, type: 'warning', round: true, key: t }, { default: () => t }),
        ),
      )
    },
  },
])

const filteredData = computed(() => {
  if (!searchQuery.value.trim()) return tableData.value
  const q = searchQuery.value.toLowerCase()
  return tableData.value.filter(r =>
    r.name.toLowerCase().includes(q) ||
    r.role.toLowerCase().includes(q) ||
    r.relations.some(rel => rel.target.toLowerCase().includes(q) || rel.type.toLowerCase().includes(q)),
  )
})

function startEdit(row: CharacterRow) {
  editingId.value = row.id
  editingValue.value = row.name
}

function cancelEdit() {
  editingId.value = null
  editingValue.value = ''
}

async function saveEdit(row: CharacterRow) {
  const newName = editingValue.value.trim()
  if (!newName || newName === row.name) {
    cancelEdit()
    return
  }
  if (!novelId.value) {
    message.error('缺少 novelId')
    return
  }
  saving.value = true
  try {
    await patchCastRelation(novelId.value, row.id, { character_name: newName })
    row.name = newName
    message.success('角色名已更新')
    cancelEdit()
  } catch (e: unknown) {
    const err = e as { message?: string }
    message.error(err.message || '更新失败')
  } finally {
    saving.value = false
  }
}

async function loadData() {
  if (!novelId.value) {
    error.value = '缺少 novelId'
    return
  }
  loading.value = true
  error.value = ''
  try {
    const res = await getCharacters(novelId.value)
    // ponytail: writing.ts 中 characters 类型定义为 CastRelation[]，但后端实际返回 ImportedCharacter[] 结构 | 触发条件: 修正 writing.ts 类型定义后可移除 unknown cast | 添加日期: 2026-06-25
    const imported = (res.data.characters || []) as unknown as ImportedCharacter[]
    const relations = (res.data.cast_relations || []) as CastRelation[]

    const charMap = new Map<string, ImportedCharacter>()
    for (const c of imported) charMap.set(c.name, c)

    const rows: CharacterRow[] = relations.map((rel) => {
      const importedChar = charMap.get(rel.character_name)
      const rels = parseRelations(rel.relations)
      return {
        id: rel.id,
        name: rel.character_name,
        role: importedChar?.role || '未分类',
        traits: parseTraits(importedChar?.traits),
        relations: rels,
        relationCount: rels.length,
        source: importedChar?.source || '剧情设计',
      }
    })

    // 补充导入但无 cast_relation 的角色
    for (const c of imported) {
      if (!relations.some(r => r.character_name === c.name)) {
        rows.push({
          id: c.name, // 用 name 作为临时 id（无 cast_relation 记录无法编辑）
          name: c.name,
          role: c.role || '未分类',
          traits: parseTraits(c.traits),
          relations: [],
          relationCount: 0,
          source: c.source || '亚文化包',
        })
      }
    }

    tableData.value = rows
  } catch (e: unknown) {
    const err = e as { message?: string }
    error.value = err.message || '加载角色数据失败'
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.tv-root {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
}

.tv-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-bottom: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-surface);
}

.tv-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 0;
}

.tv-name-cell {
  display: flex;
  align-items: center;
  gap: 4px;
}

.tv-name-text {
  font-weight: 500;
}

.tv-edit-cell {
  display: flex;
  align-items: center;
  gap: 2px;
}

.tv-num {
  font-variant-numeric: tabular-nums;
  font-weight: 600;
  color: var(--shuxia-accent);
}

.tv-rels {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.tv-rel-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.tv-rel-arrow {
  color: var(--shuxia-text-muted);
  flex-shrink: 0;
}

.tv-rel-target {
  font-weight: 500;
  min-width: 48px;
}

.tv-traits {
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
}
</style>
