<template>
  <div class="cp-root">
    <div class="cp-toolbar">
      <n-radio-group v-model:value="viewMode" size="small">
        <n-radio-button value="graph">关系图</n-radio-button>
        <n-radio-button value="cards">角色卡片</n-radio-button>
      </n-radio-group>
      <n-input v-model:value="searchQuery" placeholder="搜索角色…" size="small" clearable style="width:180px">
        <template #prefix><n-icon :size="14"><Search /></n-icon></template>
      </n-input>
    </div>

    <!-- Graph View -->
    <div v-if="viewMode === 'graph'" class="cp-graph-wrap">
      <v-chart v-if="graphOption" :option="graphOption" autoresize style="height:100%" @click="handleGraphClick" />
      <div v-else class="cp-empty">
        <n-text depth="3">暂无角色关系数据</n-text>
      </div>
    </div>

    <!-- Cards View -->
    <div v-if="viewMode === 'cards'" class="cp-cards">
      <div v-for="ch in filteredCharacters" :key="ch.character_name" class="cp-card" @click="openCardDetail(ch)">
        <div class="cp-card-head">
          <n-avatar :size="36" style="background:var(--shuxia-accent);font-size:16px">{{ ch.character_name?.charAt(0) }}</n-avatar>
          <div>
            <n-text strong>{{ ch.character_name }}</n-text>
            <n-text depth="3" style="font-size:11px;display:block">{{ parsedRelations(ch).length }} 个关系</n-text>
          </div>
        </div>
        <n-space :size="4" v-if="parsedRelations(ch).length" style="margin-top:8px">
          <n-tag v-for="rel in parsedRelations(ch).slice(0,3)" :key="rel.target" size="tiny" :type="relTagType(rel.type)" :bordered="false" round>
            {{ rel.type }} {{ rel.target }}
          </n-tag>
          <n-text v-if="parsedRelations(ch).length > 3" depth="3" style="font-size:11px">+{{ parsedRelations(ch).length - 3 }}</n-text>
        </n-space>
      </div>
    </div>

    <!-- Drawer -->
    <n-drawer v-model:show="showDrawer" :width="420" placement="right">
      <n-drawer-content v-if="selectedChar" :title="selectedChar.name">
        <n-space vertical :size="12">
          <div v-for="rel in selectedChar.relations" :key="rel.target" class="cp-rel-item">
            <n-tag :type="relTagType(rel.type)" size="small" :bordered="false" round>{{ rel.type }}</n-tag>
            <n-text strong>{{ rel.target }}</n-text>
            <n-text depth="3" style="font-size:12px;display:block;margin-top:2px">{{ rel.description }}</n-text>
          </div>
        </n-space>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue"
import { Search } from "lucide-vue-next"
import VChart from "vue-echarts"
import "echarts"
import "echarts/lib/chart/graph"
import "echarts/lib/component/tooltip"
import "echarts/lib/component/legend"

const p = defineProps<{ characters: any[] }>()

const searchQuery = ref("")
const viewMode = ref<"graph" | "cards">("graph")
const showDrawer = ref(false)
const selectedChar = ref<any>(null)

const REL_COLORS: Record<string, string> = {
  "盟友": "#22C55E", "敌人": "#EF4444", "师徒": "#F59E0B",
  "亲友": "#3B82F6", "恋人": "#EC4899", "同门": "#8B5CF6",
  "上下级": "#64748B", "合作": "#06B6D4", "中立": "#94A3B8",
  "对抗": "#F97316", "追随": "#10B981",
}

function parsedRelations(ch: any): any[] {
  try { return typeof ch.relations === "string" ? JSON.parse(ch.relations) : (ch.relations || []) }
  catch { return [] }
}

function relTagType(type: string): "success" | "error" | "warning" | "info" | "default" {
  if (["敌人", "对抗"].includes(type)) return "error"
  if (["师徒", "上下级"].includes(type)) return "warning"
  if (["盟友", "亲友", "恋人", "追随"].includes(type)) return "success"
  return "info"
}

const filteredCharacters = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return p.characters
  return p.characters.filter((c: any) => c.character_name?.toLowerCase().includes(q))
})

const graphOption = computed(() => {
  const nodes: any[] = []; const links: any[] = []; const nameSet = new Set<string>()
  for (const ch of p.characters) {
    if (!nameSet.has(ch.character_name)) {
      nameSet.add(ch.character_name)
      nodes.push({ name: ch.character_name, id: ch.id, symbolSize: Math.max(24, Math.min(60, parsedRelations(ch).length * 10 + 24)), itemStyle: { color: "#6366F1" }, label: { show: true, fontSize: 12 } })
    }
    for (const rel of parsedRelations(ch)) {
      if (!nameSet.has(rel.target)) { nameSet.add(rel.target); nodes.push({ name: rel.target, id: rel.target, symbolSize: 20, itemStyle: { color: "#94A3B8" } }) }
      links.push({ source: ch.character_name, target: rel.target, label: { show: true, formatter: rel.type, fontSize: 10 }, lineStyle: { color: REL_COLORS[rel.type] || "#94A3B8", width: 1.5 } })
    }
  }
  if (!nodes.length) return null
  return { tooltip: { formatter: (p: any) => p.dataType === "node" ? `<b>${p.name}</b>` : `${p.data.source} → ${p.data.target}` }, animation: true, series: [{ type: "graph", layout: "force", roam: true, draggable: true, force: { repulsion: 300, edgeLength: [150, 350], gravity: 0.1 }, data: nodes, links, emphasis: { focus: "adjacency", lineStyle: { width: 3 } }, scaleLimit: { min: 0.3, max: 5 } }] }
})

function handleGraphClick(params: any) {
  if (params.dataType === "node") {
    const ch = p.characters.find((c: any) => c.character_name === params.name)
    if (ch) openCardDetail(ch)
  }
}

function openCardDetail(ch: any) {
  selectedChar.value = { name: ch.character_name, relations: parsedRelations(ch) }
  showDrawer.value = true
}
</script>

<style scoped>
.cp-root { height: 100%; display: flex; flex-direction: column; }
.cp-toolbar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; flex-shrink: 0; }
.cp-graph-wrap { flex: 1; min-height: 0; }
.cp-empty { display: flex; align-items: center; justify-content: center; height: 200px; }
.cp-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 10px; flex: 1; overflow-y: auto; align-content: start; }
.cp-card { padding: 12px; background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md); cursor: pointer; }
.cp-card:hover { border-color: var(--shuxia-accent); }
.cp-card-head { display: flex; align-items: center; gap: 10px; }
.cp-rel-item { padding: 8px 0; border-bottom: 1px solid var(--shuxia-divider); }
.cp-rel-item:last-child { border-bottom: none; }
</style>
