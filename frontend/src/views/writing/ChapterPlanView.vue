<template>
  <div class="chapter-plan">
    <!-- Header -->
    <div class="cp-header">
      <n-breadcrumb>
        <n-breadcrumb-item @click="router.push('/writing/' + novelId)">写作工作区</n-breadcrumb-item>
        <n-breadcrumb-item @click="router.push('/writing/' + novelId + '/volume/1')">卷设计</n-breadcrumb-item>
        <n-breadcrumb-item>第 {{ chapNum }} 章 · 计划</n-breadcrumb-item>
      </n-breadcrumb>
      <n-space align="center">
        <n-tag :bordered="false" type="info" size="small">第 {{ chapNum }} 章</n-tag>
        <span class="cp-title">{{ chapterTitle || '(无标题)' }}</span>
      </n-space>
    </div>

    <n-spin v-if="loading" size="medium" style="min-height:300px; display:flex; align-items:center; justify-content:center" />
    <template v-else>
      <n-space vertical size="medium" class="cp-body">
        <!-- 1. Scene Description -->
        <n-card title="场景描述" size="small" :segmented="{ content: true }">
          <n-input
            type="textarea"
            :autosize="{ minRows: 3, maxRows: 8 }"
            placeholder="描述本章的场景设定、氛围、核心冲突..."
            :value="plan.scene_description"
            @update:value="(v: string) => { plan.scene_description = v; markDirty() }"
          />
        </n-card>

        <!-- 2. Beat Sequence -->
        <n-card title="节拍序列" size="small" :segmented="{ content: true }">
          <template #header-extra>
            <n-button size="tiny" secondary @click="addBeat">
              <template #icon><n-icon :size="12"><PlusIcon /></n-icon></template>
              添加节拍
            </n-button>
          </template>
          <div v-if="plan.beats.length === 0" class="cp-empty">
            <n-text depth="3">暂无节拍 — 点击「添加节拍」开始</n-text>
          </div>
          <n-list v-else>
            <n-list-item v-for="(beat, idx) in plan.beats" :key="idx">
              <template #prefix>
                <span class="cp-beat-num">#{{ beat.beat_number || idx + 1 }}</span>
              </template>
              <template #suffix>
                <n-button text size="tiny" type="error" @click="removeBeat(idx)">
                  <template #icon><n-icon :size="14"><TrashIcon /></n-icon></template>
                </n-button>
              </template>
              <div class="cp-beat-card">
                <n-space :size="6">
                  <n-select
                    v-model:value="beat.type"
                    :options="beatTypeOptions"
                    size="tiny"
                    placeholder="类型"
                    style="width:100px"
                    @update:value="markDirty"
                  />
                  <n-input
                    size="tiny"
                    placeholder="POV"
                    :value="beat.pov"
                    @update:value="(v: string) => { beat.pov = v; markDirty() }"
                    style="width:100px"
                  />
                </n-space>
                <n-input
                  size="small"
                  type="textarea"
                  :autosize="{ minRows: 1, maxRows: 3 }"
                  placeholder="节拍描述..."
                  :value="beat.description"
                  @update:value="(v: string) => { beat.description = v; markDirty() }"
                />
              </div>
            </n-list-item>
          </n-list>
        </n-card>

        <!-- 3. Characters in Scene -->
        <n-card title="出场角色" size="small" :segmented="{ content: true }">
          <n-dynamic-tags
            :value="plan.characters_in_scene"
            @update:value="(v: string[]) => { plan.characters_in_scene = v; markDirty() }"
          />
        </n-card>

        <!-- 4. Foreshadow Links -->
        <n-card title="伏笔关联" size="small" :segmented="{ content: true }">
          <n-select
            v-model:value="plan.foreshadow_ids"
            :options="foreshadowOptions"
            multiple
            placeholder="选择关联的伏笔..."
            filterable
            @update:value="markDirty"
          />
        </n-card>

        <!-- 5. Emotional Temperature -->
        <n-card size="small" :segmented="{ content: true }">
          <template #header>
            <div class="cp-slider-header">
              <span>情感温度</span>
              <span class="cp-slider-val">{{ plan.emotional_temperature }}</span>
            </div>
          </template>
          <n-slider
            v-model:value="plan.emotional_temperature"
            :min="0"
            :max="100"
            :step="5"
            :marks="{ 0: '冷', 25: '克制', 50: '中性', 75: '温热', 100: '炽烈' }"
            @update:value="markDirty"
          />
        </n-card>

        <!-- 6. Action/Dialogue Toggle -->
        <n-card size="small" :segmented="{ content: true }">
          <template #header>
            <div class="cp-slider-header">
              <span>武戏/文戏</span>
              <n-tag :bordered="false" :type="plan.is_action ? 'error' : 'info'" size="tiny">
                {{ plan.is_action ? '武戏' : '文戏' }}
              </n-tag>
            </div>
          </template>
          <n-switch
            v-model:value="plan.is_action"
            @update:value="markDirty"
          >
            <template #checked>武戏</template>
            <template #unchecked>文戏</template>
          </n-switch>
        </n-card>

        <!-- 7. Pacing Density -->
        <n-card size="small" :segmented="{ content: true }">
          <template #header>
            <div class="cp-slider-header">
              <span>节奏密度</span>
              <span class="cp-slider-val">{{ plan.pacing_density }}</span>
            </div>
          </template>
          <n-slider
            v-model:value="plan.pacing_density"
            :min="0"
            :max="100"
            :step="5"
            :marks="{ 0: '极缓', 25: '舒缓', 50: '正常', 75: '紧凑', 100: '急促' }"
            @update:value="markDirty"
          />
        </n-card>

        <!-- 8. Notes -->
        <n-card title="备注" size="small" :segmented="{ content: true }">
          <n-input
            type="textarea"
            :autosize="{ minRows: 2, maxRows: 6 }"
            placeholder="额外备注、灵感记录、待确认事项..."
            :value="plan.notes"
            @update:value="(v: string) => { plan.notes = v; markDirty() }"
          />
        </n-card>

        <!-- 9. Positioning -->
        <n-card title="定位" size="small" :segmented="{ content: true }">
          <n-select
            v-model:value="plan.positioning"
            :options="positioningOptions"
            placeholder="本章在卷中的功能定位..."
            clearable
            @update:value="markDirty"
          />
        </n-card>

        <!-- 10. Spacetime -->
        <n-card title="时空" size="small" :segmented="{ content: true }">
          <n-grid :cols="3" :x-gap="8">
            <n-gi>
              <n-input
                size="small"
                placeholder="时间线"
                :value="plan.spacetime.time"
                @update:value="(v: string) => { plan.spacetime.time = v; markDirty() }"
              />
            </n-gi>
            <n-gi>
              <n-input
                size="small"
                placeholder="地点"
                :value="plan.spacetime.location"
                @update:value="(v: string) => { plan.spacetime.location = v; markDirty() }"
              />
            </n-gi>
            <n-gi>
              <n-input
                size="small"
                placeholder="氛围"
                :value="plan.spacetime.atmosphere"
                @update:value="(v: string) => { plan.spacetime.atmosphere = v; markDirty() }"
              />
            </n-gi>
          </n-grid>
        </n-card>

        <!-- 11. World Deps -->
        <n-card title="世界观依赖" size="small" :segmented="{ content: true }">
          <n-dynamic-tags
            :value="plan.world_deps"
            @update:value="(v: string[]) => { plan.world_deps = v; markDirty() }"
          />
        </n-card>

        <!-- 12. Plot -->
        <n-card title="剧情" size="small" :segmented="{ content: true }">
          <n-grid :cols="1" :y-gap="8">
            <n-gi>
              <n-input
                size="small"
                placeholder="核心事件"
                :value="plan.plot.core_event"
                @update:value="(v: string) => { plan.plot.core_event = v; markDirty() }"
              />
            </n-gi>
            <n-gi>
              <n-input
                size="small"
                placeholder="冲突"
                :value="plan.plot.conflict"
                @update:value="(v: string) => { plan.plot.conflict = v; markDirty() }"
              />
            </n-gi>
            <n-gi>
              <n-input
                size="small"
                placeholder="转折"
                :value="plan.plot.twist"
                @update:value="(v: string) => { plan.plot.twist = v; markDirty() }"
              />
            </n-gi>
          </n-grid>
        </n-card>

        <!-- 13. Bridges -->
        <n-card title="衔接" size="small" :segmented="{ content: true }">
          <n-grid :cols="2" :x-gap="8">
            <n-gi>
              <n-input
                size="small"
                placeholder="前章衔接"
                :value="plan.bridges.from_prev"
                @update:value="(v: string) => { plan.bridges.from_prev = v; markDirty() }"
              />
            </n-gi>
            <n-gi>
              <n-input
                size="small"
                placeholder="下章引子"
                :value="plan.bridges.to_next"
                @update:value="(v: string) => { plan.bridges.to_next = v; markDirty() }"
              />
            </n-gi>
          </n-grid>
        </n-card>

        <!-- 14. Tech Tree -->
        <n-card title="科技树" size="small" :segmented="{ content: true }">
          <n-input
            type="textarea"
            :autosize="{ minRows: 2, maxRows: 4 }"
            placeholder="本章涉及的能力进化/功法节点..."
            :value="plan.tech_tree"
            @update:value="(v: string) => { plan.tech_tree = v; markDirty() }"
          />
        </n-card>
      </n-space>

      <!-- Bottom Toolbar -->
      <div class="cp-toolbar">
        <n-space>
          <n-button
            type="primary"
            :loading="saving"
            :disabled="!dirty"
            @click="save"
          >保存计划</n-button>
        </n-space>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import {
  NInput, NButton, NTag, NCard, NList, NListItem, NSelect,
  NSlider, NSwitch, NSpace, NIcon, NText, NBreadcrumb, NBreadcrumbItem,
  NDynamicTags, NSpin, NGrid, NGi
} from "naive-ui"
import { Plus, Trash2 } from "lucide-vue-next"
import * as writingApi from "../../api/writing"
import type { Foreshadow, ChapterPlan } from "../../api/writing"
import { useToast } from "../../composables/useToast"

const route = useRoute()
const router = useRouter()
const toast = useToast()

const PlusIcon = Plus
const TrashIcon = Trash2

const novelId = computed(() => route.params.novelId as string)
const chapNum = computed(() => Number(route.params.n))

const chapterTitle = ref("")
const loading = ref(true)
const dirty = ref(false)
const saving = ref(false)

const plan = reactive<ChapterPlan>({
  scene_description: "",
  beats: [],
  characters_in_scene: [],
  foreshadow_ids: [],
  emotional_temperature: 50,
  is_action: false,
  pacing_density: 50,
  notes: "",
  positioning: "",
  spacetime: { time: "", location: "", atmosphere: "" },
  world_deps: [] as string[],
  plot: { core_event: "", conflict: "", twist: "" },
  bridges: { from_prev: "", to_next: "" },
  tech_tree: "",
})

const beatTypeOptions = [
  { label: "开场", value: "opening" },
  { label: "发展", value: "development" },
  { label: "转折", value: "turning_point" },
  { label: "高潮", value: "climax" },
  { label: "收束", value: "resolution" },
  { label: "过渡", value: "transition" },
  { label: "伏笔", value: "foreshadow" },
]

const positioningOptions = [
  { label: "开篇", value: "opening" },
  { label: "推进", value: "advancement" },
  { label: "高潮", value: "climax" },
  { label: "过渡", value: "transition" },
  { label: "收束", value: "resolution" },
]

const foreshadows = ref<Foreshadow[]>([])
const foreshadowOptions = computed(() =>
  foreshadows.value.map((fs: Foreshadow) => ({
    label: `${fs.description.slice(0, 30)}${fs.description.length > 30 ? "..." : ""} [CH${fs.planted_chapter}]`,
    value: fs.id,
  }))
)

function markDirty() { dirty.value = true }

function addBeat() {
  plan.beats.push({
    beat_number: plan.beats.length + 1,
    type: "development",
    description: "",
    pov: "",
  })
  markDirty()
}

function removeBeat(idx: number) {
  plan.beats.splice(idx, 1)
  // Renumber
  plan.beats.forEach((b, i) => { b.beat_number = i + 1 })
  markDirty()
}

async function loadData() {
  try {
    // Load chapter plan from API
    const res = await writingApi.getChapterPlan(novelId.value, chapNum.value)
    if (res.data) {
      const d = res.data
      plan.scene_description = d.scene_description || ""
      plan.beats = d.beats || []
      plan.characters_in_scene = d.characters_in_scene || []
      plan.foreshadow_ids = d.foreshadow_ids || []
      plan.emotional_temperature = d.emotional_temperature ?? 50
      plan.is_action = d.is_action ?? false
      plan.pacing_density = d.pacing_density ?? 50
      plan.notes = d.notes || ""
      plan.positioning = d.positioning || ""
      plan.spacetime = d.spacetime || { time: "", location: "", atmosphere: "" }
      plan.world_deps = d.world_deps || []
      plan.plot = d.plot || { core_event: "", conflict: "", twist: "" }
      plan.bridges = d.bridges || { from_prev: "", to_next: "" }
      plan.tech_tree = d.tech_tree || ""
      chapterTitle.value = d.chapter_title || ""
    }

    // Load foreshadows for the select options
    const fsRes = await writingApi.getForeshadows(novelId.value)
    foreshadows.value = fsRes.data.foreshadows || []
    loading.value = false
  } catch (e) {
    console.warn("[ChapterPlan] load failed, trying chapter detail fallback", e)
    toast.warning("加载计划数据失败，尝试降级加载...")
    // Fallback: try loading from chapter detail beat_sheet
    try {
      const chRes = await writingApi.getChapter(novelId.value, chapNum.value)
      const ch = chRes.data
      chapterTitle.value = ch.chapter?.title || ""
      if (ch.beat_sheet?.beats) {
        const parsed = typeof ch.beat_sheet.beats === "string"
          ? JSON.parse(ch.beat_sheet.beats)
          : ch.beat_sheet.beats
        plan.beats = Array.isArray(parsed) ? parsed.map((b: any, i: number) => ({
          beat_number: i + 1,
          type: b.type || "development",
          description: b.description || "",
          pov: b.pov || "",
        })) : []
      }
      plan.scene_description = ch.chapter?.scene_description || ""
      plan.characters_in_scene = ch.chapter?.characters_in_scene || []
      loading.value = false
    } catch (e2) {
      console.warn("[ChapterPlan] fallback also failed", e2)
      toast.error("加载失败，请检查后端是否运行")
      loading.value = false
    }

    // Still try to load foreshadows for selector
    try {
      const fsRes = await writingApi.getForeshadows(novelId.value)
      foreshadows.value = fsRes.data.foreshadows || []
    } catch { /* ignore */ }
  }
}

async function save() {
  saving.value = true
  try {
    await writingApi.saveChapterPlan(novelId.value, chapNum.value, {
      scene_description: plan.scene_description,
      beats: plan.beats,
      characters_in_scene: plan.characters_in_scene,
      foreshadow_ids: plan.foreshadow_ids,
      emotional_temperature: plan.emotional_temperature,
      is_action: plan.is_action,
      pacing_density: plan.pacing_density,
      notes: plan.notes,
      positioning: plan.positioning,
      spacetime: plan.spacetime,
      world_deps: plan.world_deps,
      plot: plan.plot,
      bridges: plan.bridges,
      tech_tree: plan.tech_tree,
    })
    dirty.value = false
    toast.success("保存成功")
  } catch (e) {
    console.warn("[ChapterPlan] save failed", e)
    toast.error("保存失败")
  } finally {
    saving.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.chapter-plan {
  padding: 16px;
  max-width: 800px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 100%;
}

.cp-header {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.cp-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
}

.cp-body {
  flex: 1;
}

.cp-empty {
  padding: 24px 0;
  text-align: center;
}

.cp-beat-num {
  font-size: 13px;
  font-weight: 600;
  color: var(--shuxia-accent);
  min-width: 32px;
}

.cp-beat-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
}

.cp-slider-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.cp-slider-val {
  font-size: 13px;
  font-weight: 600;
  color: var(--shuxia-accent);
}

.cp-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-top: 1px solid var(--shuxia-border);
  position: sticky;
  bottom: 0;
  background: var(--shuxia-bg-base);
}
</style>
