<template>
  <div class="ot-layout">
    <div class="ot-tree-panel">
      <n-input v-model:value="searchQuery" placeholder="搜索章节…" size="small" clearable style="margin-bottom:12px">
        <template #prefix><n-icon :size="14"><Search /></n-icon></template>
      </n-input>
      <div class="ot-tree">
        <template v-for="vol in filteredVolumes" :key="vol.number">
          <div class="ot-vol">
            <div class="ot-vol-head" @click="vol._expanded = !vol._expanded">
              <n-icon :size="12" :style="{ transform: vol._expanded ? 'rotate(90deg)' : '', transition: 'transform .15s' }"><ChevronRight /></n-icon>
              <span class="ot-vol-title">卷{{ vol.number }} · {{ vol.title }}</span>
            </div>
            <div v-if="vol._expanded" class="ot-vol-body">
              <template v-for="part in vol._children" :key="part.number">
                <div class="ot-part">
                  <div class="ot-part-head" @click="part._expanded = !part._expanded">
                    <n-icon :size="10" :style="{ transform: part._expanded ? 'rotate(90deg)' : '', transition: 'transform .15s' }"><ChevronRight /></n-icon>
                    <span class="ot-part-title">{{ part.title }}</span>
                    <span class="ot-part-range" v-if="part._chapters?.length">{{ part._chapters[0].number }}–{{ part._chapters[part._chapters.length-1].number }}章</span>
                  </div>
                  <div v-if="part._expanded" class="ot-part-body">
                    <div v-for="ch in part._chapters" :key="ch.number" class="ot-ch" :class="{ 'ot-ch--active': selectedNum === ch.number }" @click="select(ch)">
                      <span class="ot-ch-num">{{ ch.number }}</span>
                      <span class="ot-ch-title">{{ ch.title }}</span>
                    </div>
                  </div>
                </div>
              </template>
            </div>
          </div>
        </template>
      </div>
    </div>
    <div class="ot-hint" v-if="!selectedNum">
      <n-icon :size="32" color="var(--shuxia-text-muted)"><BookOpen /></n-icon>
      <n-text depth="3">点击左侧章节查看详情</n-text>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue"
import { ChevronRight, Search, BookOpen } from "lucide-vue-next"

const p = defineProps<{ outline: any; storylines: any[]; foreshadows: any[]; beatAllocation: any[]; novelId: string }>()
const emit = defineEmits<{ "select-chapter": [ch: any] }>()

const searchQuery = ref("")
const selectedNum = ref(0)

function select(ch: any) {
  selectedNum.value = ch.number
  emit("select-chapter", ch)
}

// Build tree with expanded state on mount
const treeData = computed(() => {
  const vols = (p.outline?.volumes || []).map((v: any, vi: number) => ({
    ...v,
    _expanded: vi === 0,
    _children: (v.parts || []).map((part: any, pi: number) => ({
      ...part,
      _expanded: vi === 0 && pi === 0,
      _chapters: part.chapters || [],
    })),
  }))
  return vols
})

const filteredVolumes = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return treeData.value
  return treeData.value.map((v: any) => ({
    ...v, _expanded: true,
    _children: v._children.map((p: any) => ({
      ...p, _expanded: true,
      _chapters: p._chapters.filter((ch: any) => ch.title?.toLowerCase().includes(q) || String(ch.number).includes(q)),
    })).filter((p: any) => p._chapters.length > 0),
  })).filter((v: any) => v._children.length > 0)
})
</script>

<style scoped>
.ot-layout { display: flex; gap: 0; height: 100%; }
.ot-tree-panel { width: 320px; flex-shrink: 0; overflow-y: auto; padding-right: 12px; }
.ot-hint { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; color: var(--shuxia-text-muted); }
.ot-vol { margin-bottom: 8px; }
.ot-vol-head { display: flex; align-items: center; gap: 6px; cursor: pointer; padding: 6px 4px; border-radius: 4px; }
.ot-vol-head:hover { background: var(--shuxia-bg-hover); }
.ot-vol-title { font-weight: 600; font-size: 14px; color: var(--shuxia-accent); }
.ot-vol-body { margin-left: 18px; }
.ot-part { margin-bottom: 2px; }
.ot-part-head { display: flex; align-items: center; gap: 4px; cursor: pointer; padding: 4px; border-radius: 4px; }
.ot-part-head:hover { background: var(--shuxia-bg-hover); }
.ot-part-title { font-size: 13px; color: var(--shuxia-text-primary); }
.ot-part-range { font-size: 11px; color: var(--shuxia-text-muted); margin-left: auto; }
.ot-part-body { margin-left: 14px; border-left: 1px solid var(--shuxia-border); padding-left: 8px; }
.ot-ch { display: flex; align-items: center; gap: 8px; padding: 5px 8px; cursor: pointer; border-radius: 4px; }
.ot-ch:hover { background: var(--shuxia-bg-hover); }
.ot-ch--active { background: var(--shuxia-info-soft, #e3f2fd); }
.ot-ch-num { font-size: 11px; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-muted); width: 22px; flex-shrink: 0; }
.ot-ch-title { font-size: 13px; color: var(--shuxia-text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
</style>
