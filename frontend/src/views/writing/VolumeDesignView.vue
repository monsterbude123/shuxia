<template>
  <div class="volume-design">
    <!-- Header -->
    <div class="vd-header">
      <div class="vd-breadcrumb">
        <n-breadcrumb>
          <n-breadcrumb-item @click="router.push('/writing/' + novelId)">写作工作区</n-breadcrumb-item>
          <n-breadcrumb-item>卷 {{ volNum }}</n-breadcrumb-item>
        </n-breadcrumb>
      </div>
      <div class="vd-title-row">
        <n-tag :bordered="false" type="info" size="small">第 {{ volNum }} 卷</n-tag>
        <n-input
          v-model:value="volumeTitle"
          placeholder="输入卷标题"
          size="large"
          class="vd-title-input"
          @blur="markDirty"
        />
      </div>
    </div>

    <n-space vertical size="medium">
      <!-- Storylines -->
      <n-card title="故事线" size="small" :segmented="{ content: true }">
        <template #header-extra>
          <n-tag size="small" :bordered="false">{{ storylines.length }} 条</n-tag>
        </template>
        <div v-if="storylines.length === 0" class="vd-empty">
          <n-text depth="3">暂无故事线 — 请先在「剧情设计」中生成</n-text>
        </div>
        <n-collapse v-else>
          <n-collapse-item
            v-for="(sl, idx) in storylines"
            :key="idx"
            :title="sl.name || '故事线 ' + (idx + 1)"
            :name="String(idx)"
          >
            <template #header-extra>
              <n-space :size="6">
                <n-tag size="tiny" :bordered="false" type="info" v-if="sl.start_chapter">CH{{ sl.start_chapter }}</n-tag>
                <n-tag size="tiny" :bordered="false" type="warning" v-if="sl.end_chapter">至 CH{{ sl.end_chapter }}</n-tag>
                <n-tag size="tiny" :bordered="false" v-if="sl.arc_type">{{ sl.arc_type }}</n-tag>
              </n-space>
            </template>
            <div v-if="sl.milestones && sl.milestones.length" class="vd-milestones">
              <n-tag
                v-for="(m, mi) in sl.milestones"
                :key="mi"
                size="tiny"
                :bordered="false"
                round
                type="success"
              >{{ m }}</n-tag>
            </div>
            <n-text depth="3" v-else>无里程碑</n-text>
          </n-collapse-item>
        </n-collapse>
      </n-card>

      <!-- Chapter Skeleton -->
      <n-card title="章节骨架" size="small" :segmented="{ content: true }">
        <template #header-extra>
          <n-tag size="small" :bordered="false">{{ chapters.length }} 章</n-tag>
        </template>
        <div v-if="chapters.length === 0" class="vd-empty">
          <n-text depth="3">暂无章节 — 点击「AI 生成骨架」或手动添加</n-text>
        </div>
        <n-list v-else>
          <n-list-item
            v-for="(ch, idx) in chapters"
            :key="idx"
            :class="{ 'vd-ch-dragging': dragIndex === idx, 'vd-ch-drag-over': dragOverIndex === idx }"
            draggable="true"
            @dragstart="onDragStart($event, idx)"
            @dragover.prevent="onDragOver($event, idx)"
            @dragleave="onDragLeave(idx)"
            @drop="onDrop($event, idx)"
            @dragend="onDragEnd"
          >
            <template #prefix>
              <span class="vd-drag-handle" @mousedown.stop>⋮⋮</span>
              <span class="vd-ch-num">CH{{ ch.chapter_number }}</span>
            </template>
            <template #suffix>
              <n-space :size="2">
                <n-button text size="tiny" :disabled="idx === 0" @click="moveChapter(idx, -1)" title="上移">
                  <template #icon><n-icon :size="12"><ArrowUpIcon /></n-icon></template>
                </n-button>
                <n-button text size="tiny" :disabled="idx >= chapters.length - 1" @click="moveChapter(idx, 1)" title="下移">
                  <template #icon><n-icon :size="12"><ArrowDownIcon /></n-icon></template>
                </n-button>
              </n-space>
            </template>
            <div class="vd-ch-card">
              <div class="vd-ch-title-row">
                <InlineEditor
                  :model-value="ch.title || ''"
                  @update:model-value="(v: string) => { ch.title = v; markDirty() }"
                >
                  <template #display="{ value }">
                    <span class="vd-ch-title">{{ value || '(未命名)' }}</span>
                  </template>
                </InlineEditor>
              </div>
              <n-input
                type="textarea"
                size="small"
                :autosize="{ minRows: 1, maxRows: 4 }"
                placeholder="章节概要..."
                :value="ch.synopsis || ''"
                @update:value="(v: string) => { ch.synopsis = v; markDirty() }"
                @blur="markDirty"
              />
              <div v-if="ch.characters && ch.characters.length" class="vd-ch-tags">
                <n-tag
                  v-for="(c, ci) in ch.characters"
                  :key="ci"
                  size="tiny"
                  :bordered="false"
                  round
                  closable
                  @close="removeCharacter(Number(idx), Number(ci))"
                >{{ c }}</n-tag>
              </div>
            </div>
          </n-list-item>
        </n-list>
      </n-card>

      <!-- Foreshadows in Volume -->
      <n-card title="本卷伏笔" size="small" :segmented="{ content: true }">
        <template #header-extra>
          <n-tag size="small" :bordered="false">{{ volForeshadows.length }} 条</n-tag>
        </template>
        <div v-if="volForeshadows.length === 0" class="vd-empty">
          <n-text depth="3">本卷范围内无伏笔</n-text>
        </div>
        <n-list v-else>
          <n-list-item v-for="fs in volForeshadows" :key="fs.id">
            <div class="vd-fs-row">
              <span class="vd-fs-desc">{{ fs.description }}</span>
              <n-space :size="6" class="vd-fs-chapters">
                <span class="vd-fs-label">布设</span>
                <span class="vd-fs-val">CH{{ fs.planted_chapter }}</span>
                <span class="vd-fs-label">触发</span>
                <n-input-number
                  size="tiny"
                  :value="fs.trigger_chapter"
                  :min="1"
                  placeholder="-"
                  style="width:80px"
                  @update:value="(v: number | null) => { fs.trigger_chapter = v; saveFsField(fs, 'trigger_chapter', v) }"
                />
                <span class="vd-fs-label">回收</span>
                <n-input-number
                  size="tiny"
                  :value="fs.resolved_chapter"
                  :min="1"
                  placeholder="-"
                  style="width:80px"
                  @update:value="(v: number | null) => { fs.resolved_chapter = v; saveFsField(fs, 'resolved_chapter', v) }"
                />
              </n-space>
              <n-tag
                size="tiny"
                :bordered="false"
                :type="fsStatusType(fs.status)"
              >{{ fsStatusLabel(fs.status) }}</n-tag>
            </div>
          </n-list-item>
        </n-list>
      </n-card>
    </n-space>

    <!-- Toolbar -->
    <div class="vd-toolbar">
      <n-space>
        <n-button
          type="primary"
          :loading="generating"
          @click="aiGenerate"
        >
          <template #icon><n-icon :size="16"><SparklesIcon /></n-icon></template>
          AI 生成骨架
        </n-button>
        <n-button
          type="default"
          :loading="saving"
          :disabled="!dirty"
          @click="save"
        >
          保存骨架
        </n-button>
      </n-space>
      <n-text depth="3" v-if="saveMsg" style="font-size:12px">{{ saveMsg }}</n-text>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import {
  NInput, NInputNumber, NButton, NTag, NCard, NList, NListItem,
  NCollapse, NCollapseItem, NSpace, NIcon, NText, NBreadcrumb, NBreadcrumbItem,
  useMessage
} from "naive-ui"
import { ArrowUp, ArrowDown, Sparkles } from "lucide-vue-next"
import InlineEditor from "../../components/shared/InlineEditor.vue"
import { useWritingStore } from "../../stores/writing"
import * as writingApi from "../../api/writing"
import type { Foreshadow } from "../../api/writing"

const route = useRoute()
const router = useRouter()
const store = useWritingStore()
const message = useMessage()

const ArrowUpIcon = ArrowUp
const ArrowDownIcon = ArrowDown
const SparklesIcon = Sparkles

const novelId = computed(() => route.params.novelId as string)
const volNum = computed(() => Number(route.params.n))

const volumeTitle = ref("")
const chapters = ref<any[]>([])
const storylines = ref<any[]>([])
const foreshadows = ref<Foreshadow[]>([])
const dirty = ref(false)
const saving = ref(false)
const generating = ref(false)
const saveMsg = ref("")
const loading = ref(true)

const chapterRange = computed(() => {
  if (!chapters.value.length) return { min: 0, max: 0 }
  const nums = chapters.value.map((c: any) => c.chapter_number)
  return { min: Math.min(...nums), max: Math.max(...nums) }
})

const volForeshadows = computed(() =>
  foreshadows.value.filter((fs: Foreshadow) => {
    const { min, max } = chapterRange.value
    return fs.planted_chapter >= min && fs.planted_chapter <= max
  })
)

function markDirty() { dirty.value = true }

const dragIndex = ref<number | null>(null)
const dragOverIndex = ref<number | null>(null)

function onDragStart(e: DragEvent, idx: number) {
  dragIndex.value = idx
  e.dataTransfer!.effectAllowed = "move"
  e.dataTransfer!.setData("text/plain", String(idx))
}

function onDragOver(e: DragEvent, idx: number) {
  if (dragIndex.value === null || dragIndex.value === idx) return
  e.dataTransfer!.dropEffect = "move"
  dragOverIndex.value = idx
}

function onDragLeave(idx: number) {
  if (dragOverIndex.value === idx) dragOverIndex.value = null
}

function onDrop(e: DragEvent, toIdx: number) {
  e.preventDefault()
  const fromIdx = Number(e.dataTransfer!.getData("text/plain"))
  dragOverIndex.value = null
  if (isNaN(fromIdx) || fromIdx === toIdx) return
  reorderChapters(fromIdx, toIdx)
}

function onDragEnd() {
  dragIndex.value = null
  dragOverIndex.value = null
}

function reorderChapters(fromIdx: number, toIdx: number) {
  const item = chapters.value.splice(fromIdx, 1)[0]
  chapters.value.splice(toIdx, 0, item)
  chapters.value = [...chapters.value]
  markDirty()
}

function moveChapter(idx: number, dir: number) {
  const target = idx + dir
  if (target < 0 || target >= chapters.value.length) return
  const tmp = chapters.value[idx]
  chapters.value[idx] = chapters.value[target]
  chapters.value[target] = tmp
  chapters.value = [...chapters.value]
  markDirty()
}

function removeCharacter(chIdx: number, cIdx: number) {
  chapters.value[chIdx].characters.splice(cIdx, 1)
  markDirty()
}

function fsStatusType(s: string): "info" | "success" | "warning" | "default" {
  const m: Record<string, "info" | "success" | "warning" | "default"> = {
    planted: "info", triggered: "warning", resolved: "success",
  }
  return m[s] || "default"
}

function fsStatusLabel(s: string): string {
  const m: Record<string, string> = {
    planted: "已埋设", triggered: "已触发", resolved: "已回收",
  }
  return m[s] || s
}

async function saveFsField(fs: Foreshadow, field: string, value: any) {
  if (!fs.id) return
  try {
    await store.saveForeshadowPatch(novelId.value, fs.id, { [field]: value })
  } catch (e) {
    console.warn("[VolumeDesign] saveFsField failed", e)
  }
}

async function loadData() {
  loading.value = true
  try {
    // Load volume data
    const volRes = await writingApi.getVolume(novelId.value, volNum.value)
    const vol = volRes.data.volume
    if (vol) {
      volumeTitle.value = vol.title || ""
      chapters.value = vol.parts || []
    }

    // Load foreshadows
    const fsRes = await writingApi.getForeshadows(novelId.value)
    foreshadows.value = fsRes.data.foreshadows || []

    // Load storylines from store (design result)
    const dr = store.designResult?.result
    if (dr?.storylines) {
      storylines.value = dr.storylines
    }
  } catch (e) {
    console.warn("[VolumeDesign] load failed", e)
    message.error("加载卷数据失败")
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  saveMsg.value = ""
  try {
    await writingApi.saveVolume(novelId.value, volNum.value, {
      number: volNum.value,
      title: volumeTitle.value,
      parts: chapters.value,
    })
    dirty.value = false
    saveMsg.value = "保存成功"
    setTimeout(() => { saveMsg.value = "" }, 2000)
  } catch (e) {
    console.warn("[VolumeDesign] save failed", e)
    message.error("保存失败")
  } finally {
    saving.value = false
  }
}

async function aiGenerate() {
  generating.value = true
  try {
    const res = await writingApi.generateVolume(novelId.value, volNum.value)
    const data = res.data as any
    if (data?.volume) {
      const vol = data.volume
      volumeTitle.value = vol.title || ""
      chapters.value = vol.parts || []
      dirty.value = true
      message.success("AI 骨架生成成功")
    } else if (res.data?.result) {
      const vol = res.data.result
      volumeTitle.value = vol.title || ""
      chapters.value = vol.parts || []
      dirty.value = true
      message.success("AI 骨架生成成功")
    }
  } catch (e) {
    console.warn("[VolumeDesign] aiGenerate failed", e)
    message.warning("AI 生成失败（后端可能未就绪）")
  } finally {
    generating.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.volume-design {
  padding: 16px;
  max-width: 960px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 100%;
}

.vd-header {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.vd-breadcrumb {
  font-size: 12px;
}

.vd-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.vd-title-input {
  flex: 1;
  max-width: 400px;
}

.vd-empty {
  padding: 24px 0;
  text-align: center;
}

.vd-milestones {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 8px 0;
}

.vd-ch-num {
  font-size: 13px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
  min-width: 52px;
  flex-shrink: 0;
}

.vd-ch-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
}

.vd-ch-title-row {
  display: flex;
  align-items: center;
}

.vd-ch-title {
  font-size: 14px;
  font-weight: 500;
}

.vd-ch-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.vd-fs-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  width: 100%;
}

.vd-fs-desc {
  flex: 1;
  min-width: 200px;
  font-size: 13px;
}

.vd-fs-chapters {
  flex-shrink: 0;
}

.vd-fs-label {
  font-size: 11px;
  color: var(--shuxia-text-muted);
}

.vd-fs-val {
  font-size: 12px;
  font-weight: 500;
}

.vd-drag-handle {
  cursor: grab;
  font-size: 15px;
  color: var(--shuxia-text-muted);
  margin-right: 4px;
  user-select: none;
  line-height: 1;
}
.vd-drag-handle:active {
  cursor: grabbing;
}
.vd-ch-dragging {
  opacity: 0.35;
}
.vd-ch-drag-over {
  border-top: 2px solid var(--shuxia-primary, #2080f0);
}

.vd-toolbar {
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
