<template>
  <div class="cast-assign-root">
    <!-- 头部 -->
    <div class="ca-header">
      <div class="ca-breadcrumb">
        <n-breadcrumb>
          <n-breadcrumb-item @click="router.push('/writing/' + novelId)">总纲</n-breadcrumb-item>
          <n-breadcrumb-item @click="router.push('/writing/' + novelId + '/volume/' + volNum)">
            第 {{ volNum }} 卷
          </n-breadcrumb-item>
          <n-breadcrumb-item>角色分配</n-breadcrumb-item>
        </n-breadcrumb>
      </div>
      <div class="ca-title-row">
        <n-tag :bordered="false" type="info" size="small">第 {{ volNum }} 卷</n-tag>
        <span class="ca-title">{{ volumeTitle || '加载中…' }}</span>
      </div>
    </div>

        <!-- 顶部统计栏 -->
    <div class="ca-stats" v-if="!loading">
      <div class="ca-stat-item">
        <span class="ca-stat-label">角色</span>
        <n-tag size="small" :bordered="false" type="info">{{ characters.length }}</n-tag>
      </div>
      <div class="ca-stat-item">
        <span class="ca-stat-label">章节</span>
        <n-tag size="small" :bordered="false" type="info">{{ chapters.length }}</n-tag>
      </div>
      <div class="ca-stat-item" v-if="unassignedChars.length > 0">
        <span class="ca-stat-label">未分配</span>
        <n-tag size="small" :bordered="false" type="warning">{{ unassignedChars.length }}</n-tag>
      </div>
      <n-alert v-if="unassignedChars.length > 0" type="warning" :bordered="false" style="flex:1;margin-left:12px">
        {{ unassignedChars.join('、') }} 尚未分配到任何章节
      </n-alert>
    </div>

    <!-- 矩阵网格 -->
    <div class="ca-matrix-wrap" v-if="!loading">
      <div class="ca-matrix" v-if="characters.length > 0 && chapters.length > 0">
        <!-- 表头行：章节号 -->
        <div class="ca-matrix-row ca-matrix-header">
          <div class="ca-matrix-cell ca-matrix-corner"></div>
          <div v-for="ch in chapters" :key="'h'+ch.chapter_number" class="ca-matrix-cell ca-matrix-ch-label">
            <span class="ca-ch-label">CH{{ ch.chapter_number }}</span>
          </div>
        </div>
        <!-- 数据行：每角色一行 -->
        <div v-for="c in characters" :key="c.character_name" class="ca-matrix-row">
          <div class="ca-matrix-cell ca-matrix-char-name">
            <span class="ca-char-label">{{ c.character_name }}</span>
          </div>
          <div v-for="ch in chapters" :key="c.character_name+'-'+ch.chapter_number" class="ca-matrix-cell">
            <n-switch
              :value="(assignments[ch.chapter_number] || []).includes(c.character_name)"
              @update:value="toggleCell(c.character_name, ch.chapter_number, $event)"
              size="small"
            />
          </div>
        </div>
      </div>
      <n-empty v-else-if="characters.length === 0" description="暂无角色数据" size="small" />
      <n-empty v-else description="暂无章节数据" size="small" />
    </div>

    <!-- 加载态 -->
    <div v-else-if="loading" class="ca-loading">
      <n-spin size="medium" />
      <n-text depth="3">加载中…</n-text>
    </div>  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useWritingStore } from '../../stores/writing'
import { useToast } from '../../composables/useToast'
import * as writingApi from '../../api/writing'
import type { CastRelation } from '../../api/writing'

const route = useRoute()
const router = useRouter()
const store = useWritingStore()
const toast = useToast()

// ── 路由参数 ──
const novelId = computed(() => route.params.novelId as string)
const volNum = computed(() => Number(route.params.n))

// ── 状态 ──
const loading = ref(true)
const volumeTitle = ref('')
const chapters = ref<any[]>([])
const characters = ref<CastRelation[]>([])

// assignments: chapter_number → character_name[]
const assignments = ref<Record<number, string[]>>({})

// ── 计算 ──
/** 未分配到任何章节的角色列表 */
const unassignedChars = computed(() => {
  const assigned = new Set<string>()
  for (const names of Object.values(assignments.value)) {
    for (const n of names) assigned.add(n)
  }
  return characters.value.filter(c => !assigned.has(c.character_name)).map(c => c.character_name)
})

// ── 方法 ──
/** 切换单个 cell：角色 × 章节 */
function toggleCell(charName: string, chNum: number, checked: boolean) {
  const arr = assignments.value[chNum] || []
  if (checked) {
    if (!arr.includes(charName)) {
      assignments.value[chNum] = [...arr, charName]
    }
  } else {
    assignments.value[chNum] = arr.filter(n => n !== charName)
  }
}
// ── 数据加载 ──
async function loadData() {
  loading.value = true
  try {
    // 并行加载卷数据和角色
    const [volRes, charRes] = await Promise.all([
      writingApi.getVolume(novelId.value, volNum.value),
      writingApi.getCharacters(novelId.value),
    ])

    const vol = volRes.data.volume || volRes.data
    if (vol) {
      volumeTitle.value = vol.title || ''
      chapters.value = vol.parts || []
    } else {
      toast.warning("未找到卷数据")
    }

    characters.value = charRes.data.characters || []

    // 尝试从 store.designResult 恢复已有分配
    initAssignmentsFromDesign()
  } catch (e) {
    console.warn('[CastAssign] load failed', e)
    toast.warning("加载角色分配数据失败")
  } finally {
    loading.value = false
  }
}

function initAssignmentsFromDesign() {
  const dr = store.designResult?.result
  if (!dr?.beat_allocation) return

  const beats: any[] = dr.beat_allocation
  for (const beat of beats) {
    const chNum = beat.chapter_number
    if (!chNum) continue
    // beat 中的章节号可能跨卷，只取当前卷的
    const inVolume = chapters.value.some(c => c.chapter_number === chNum)
    if (!inVolume) continue

    const chars: string[] = beat.characters || []
    if (chars.length > 0) {
      assignments.value[chNum] = chars
    }
  }
}

// ── 初始化 ──
onMounted(loadData)
</script>

<style scoped>
.cast-assign-root {
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 0;
}

/* ── Header ── */
.ca-header {
  padding: 12px 16px;
  border-bottom: 1px solid var(--n-border-color);
}
.ca-breadcrumb { margin-bottom: 4px; }
.ca-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.ca-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--n-text-color);
}

/* ── Stats ── */
.ca-stats {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 16px;
  border-bottom: 1px solid var(--n-border-color);
  flex-wrap: wrap;
}
.ca-stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
}
.ca-stat-label {
  font-size: 12px;
  color: var(--n-text-color-3);
}

/* ── Matrix Grid ── */
.ca-matrix-wrap {
  flex: 1;
  overflow: auto;
  padding: 0;
}
.ca-matrix {
  display: inline-block;
  min-width: 100%;
  border-collapse: collapse;
}
.ca-matrix-row {
  display: flex;
  border-bottom: 1px solid var(--n-border-color);
}
.ca-matrix-header {
  position: sticky;
  top: 0;
  z-index: 2;
  background: var(--n-color);
}
.ca-matrix-cell {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 70px;
  height: 36px;
  padding: 2px 6px;
  border-right: 1px solid var(--n-border-color);
  flex-shrink: 0;
}
.ca-matrix-corner {
  min-width: 110px;
  position: sticky;
  left: 0;
  z-index: 3;
  background: var(--n-color);
}
.ca-matrix-char-name {
  min-width: 110px;
  justify-content: flex-start;
  padding-left: 10px;
  position: sticky;
  left: 0;
  z-index: 1;
  background: var(--n-color);
}
.ca-matrix-row:nth-child(even) .ca-matrix-char-name {
  background: var(--n-color-embedded);
}
.ca-ch-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--n-text-color-2);
  white-space: nowrap;
}
.ca-char-label {
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* ── Load / Empty ── */
.ca-loading {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

/* ── Footer ── */
.ca-footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  padding: 10px 16px;
  border-top: 1px solid var(--n-border-color);
}
</style>
