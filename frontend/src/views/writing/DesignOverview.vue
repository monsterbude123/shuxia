<template>
  <div class="do-layout">
    <!-- ChatLog sidebar -->
    <aside class="do-sidebar">
      <div class="do-sidebar-head">
        <n-icon :size="14"><MessageSquare /></n-icon>
        <span>AI 对话</span>
      </div>
      <ChatLog :messages="chatMessages" />
    </aside>

    <!-- Main -->
    <div class="do-root">
    <!-- Header -->
    <div class="do-header">
      <n-button text @click="router.push('/writing/novels')">
        <template #icon><n-icon :size="16"><ArrowLeft /></n-icon></template>
        返回书目
      </n-button>
      <n-divider vertical />
      <n-text strong style="font-size:16px">{{ novelTitle || novelId?.slice(0,8) }}</n-text>
      <n-tag type="success" :bordered="false" round size="small" style="margin-left:8px">设计完成</n-tag>
      <n-button size="tiny" :type="editMode ? 'primary' : 'default'" @click="editMode = !editMode" style="margin-left:12px">
        <template #icon><n-icon :size="12"><PenLine /></n-icon></template>
        编辑
      </n-button>
    </div>

    <n-spin v-if="loading" size="medium" style="min-height:400px; display:flex; align-items:center; justify-content:center" />
    <template v-else>
    <!-- Stats bar -->
    <div class="do-stats-bar" v-if="designData">
      <div class="do-stat"><span class="do-stat-v">{{ designData.outline?.volumes?.length || 0 }}</span><span class="do-stat-l">卷</span></div>
      <div class="do-stat"><span class="do-stat-v">{{ designData.storylines?.length || 0 }}</span><span class="do-stat-l">故事线</span></div>
      <div class="do-stat"><span class="do-stat-v">{{ designData.foreshadows?.length || 0 }}</span><span class="do-stat-l">伏笔</span></div>
      <div class="do-stat"><span class="do-stat-v">{{ characterCount }}</span><span class="do-stat-l">角色</span></div>
      <div class="do-stat"><span class="do-stat-v">{{ totalChapters }}</span><span class="do-stat-l">章节</span></div>
    </div>

    <!-- Tabs -->
    <n-tabs v-model:value="activeTab" type="line" animated>
      <n-tab-pane name="outline" tab="大纲总览">
        <OutlineTree
          v-if="designData?.outline"
          :outline="designData.outline"
          :storylines="designData.storylines || []"
          :foreshadows="designData.foreshadows || []"
          :beatAllocation="designData.beat_allocation || []"
          :novelId="novelId"
          @select-chapter="selectChapter"
        />
      </n-tab-pane>

      <n-tab-pane name="cast" tab="角色">
        <CastPanel
          v-if="characters.length"
          :characters="characters"
        />
      </n-tab-pane>

      <n-tab-pane name="foreshadows" tab="伏笔">
        <ForeshadowPanel
          v-if="designData?.foreshadows?.length"
          :foreshadows="designData.foreshadows"
          :novelId="novelId"
        />
      </n-tab-pane>
      <n-tab-pane name="worldmap" tab="世界观映射">
        <!-- 亚文化来源 -->
        <div v-if="subculturePackageId || taboos.length || Object.keys(styleConvention).length" class="worldmap-source">
          <div class="worldmap-source-header">
            <n-text strong style="font-size:13px">亚文化来源</n-text>
            <n-button v-if="subculturePackageId" text size="tiny" @click="router.push('/packages/' + subculturePackageId)" type="primary">
              查看亚文化包 &rarr;
            </n-button>
          </div>
          <!-- 宪法规约 -->
          <div v-if="taboos.length" class="worldmap-taboos">
            <div class="worldmap-section-title">
              宪法规约
              <n-tag size="tiny" :bordered="false" round>{{ taboos.length }} 条</n-tag>
            </div>
            <n-collapse>
              <n-collapse-item name="taboos">
                <template #header>
                  <span style="font-size:12px">展开查看全部规约</span>
                </template>
                <div class="worldmap-taboo-list">
                  <div v-for="(t, i) in taboos" :key="i" class="worldmap-taboo-item">
                    <span class="worldmap-taboo-num">{{ i + 1 }}.</span>
                    <span>{{ t }}</span>
                  </div>
                </div>
              </n-collapse-item>
            </n-collapse>
          </div>
          <!-- 文风公约 -->
          <div v-if="Object.keys(styleConvention).length" class="worldmap-style">
            <div class="worldmap-section-title">
              文风公约
              <n-tag size="tiny" :bordered="false" round>{{ Object.keys(styleConvention).length }} 项</n-tag>
            </div>
            <div class="worldmap-style-grid">
              <div v-for="(v, k) in styleConvention" :key="k" class="worldmap-style-card">
                <span class="worldmap-style-key">{{ k }}</span>
                <span class="worldmap-style-val">{{ v }}</span>
              </div>
            </div>
          </div>
        </div>
        <!-- 维度文档 -->
        <div v-if="dimensionEntries.length" class="worldmap-grid">
          <n-card v-for="dim in dimensionEntries" :key="dim.key" :title="dim.key" size="small" class="worldmap-card">
            <template #header-extra>
              <n-tag size="tiny" :bordered="false">{{ dim.docs.length }} 篇</n-tag>
            </template>
            <n-thing
              v-for="doc in dim.docs"
              :key="doc.title"
              :title="doc.title"
              style="margin-top: 4px"
            >
              <template #description>
                <n-ellipsis line-clamp="2">{{ doc.summary }}</n-ellipsis>
                <n-space v-if="doc.keywords?.length" :size="4" style="margin-top: 4px">
                  <n-tag v-for="kw in doc.keywords.slice(0, 5)" :key="kw" size="tiny" :bordered="false" type="info">{{ kw }}</n-tag>
                </n-space>
              </template>
            </n-thing>
            <template v-if="dim.docs.length === 0" #default>
              <n-empty description="暂无文档" size="small" />
            </template>
          </n-card>
        </div>
        <n-empty v-else description="尚未进行维度化映射，请先导入亚文化包并完成解析" class="dim-empty" />
      </n-tab-pane>

    </n-tabs>

    <!-- Chapter detail drawer -->
    <n-drawer v-model:show="drawerOpen" :width="480" placement="right">
      <n-drawer-content v-if="selectedChapter" :title="`第${selectedChapter.number}章 · ${selectedChapter.title}`">
        <n-space vertical :size="16">
          <div>
            <n-text depth="3" style="font-size:11px">章节概要</n-text>
            <span v-if="!editMode"><n-text style="display:block;margin-top:4px;line-height:1.6">{{ selectedChapter.synopsis }}</n-text></span>
            <InlineEditor v-if="editMode" v-model="editForm.synopsis" type="textarea" placeholder="章节概要..." @save="saveChapterEdit" />
          </div>
          <div v-if="selectedChapter.storylineNames?.length">
            <n-text depth="3" style="font-size:11px">关联故事线</n-text>
            <n-space :size="4" style="margin-top:4px">
              <n-tag v-for="sl in selectedChapter.storylineNames" :key="sl" size="small" :bordered="false" round type="info">{{ sl }}</n-tag>
            </n-space>
          </div>
          <div v-if="selectedChapter.foreshadowIds?.length">
            <n-text depth="3" style="font-size:11px">关联伏笔</n-text>
            <n-space :size="4" style="margin-top:4px">
              <n-tag v-for="fid in selectedChapter.foreshadowIds" :key="fid" size="small" :bordered="false" round>{{ fid }}</n-tag>
            </n-space>
          </div>
          <div v-if="selectedChapter.characters?.length || editMode">
            <n-text depth="3" style="font-size:11px">出场角色</n-text>
            <n-dynamic-tags v-if="editMode" v-model:value="editForm.characters" size="small" style="margin-top:4px" />
            <n-space v-else :size="4" style="margin-top:4px">
              <n-tag v-for="ch in selectedChapter.characters" :key="ch" size="small" :bordered="false" round type="success">{{ ch }}</n-tag>
            </n-space>
          </div>
          
          <div v-if="selectedChapter.sceneSequence?.length">
            <n-text depth="3" style="font-size:11px">场景序列</n-text>
            <n-space vertical :size="6" style="margin-top:4px">
              <div v-for="(s, i) in selectedChapter.sceneSequence" :key="i" style="display:flex;align-items:flex-start;gap:8px">
                <n-tag size="tiny" :bordered="false" round>{{ Number(i) + 1 }}</n-tag>
                <n-text style="font-size:13px;line-height:1.5">{{ s }}</n-text>
              </div>
            </n-space>
          </div>
          <div v-if="editMode">
            <n-text depth="3" style="font-size:11px;margin-top:10px;display:block">本章定位</n-text>
            <n-input v-model:value="editForm.positioning" type="textarea" :autosize="{minRows:1,maxRows:3}" size="small" placeholder="铺垫/高潮/过渡/收束..." style="margin-top:4px" />
            <n-text depth="3" style="font-size:11px;margin-top:10px;display:block">关键事件</n-text>
            <n-dynamic-tags v-model:value="editForm.keyEvents" size="small" style="margin-top:4px" />
            <n-text depth="3" style="font-size:11px;margin-top:10px;display:block">伏笔推进</n-text>
            <n-dynamic-tags v-model:value="editForm.foreshadowProgress" size="small" style="margin-top:4px" />
            <n-text depth="3" style="font-size:11px;margin-top:10px;display:block">世界观要点</n-text>
            <n-dynamic-tags v-model:value="editForm.worldPoints" size="small" style="margin-top:4px" />
            <n-text depth="3" style="font-size:11px;margin-top:10px;display:block">节奏标记</n-text>
            <n-select v-model:value="editForm.pacing" :options="pacingOptions" size="small" style="margin-top:4px;width:140px" />
          </div>
          <WinFormulaChecker />
        </n-space>
        <template #footer>
          <n-space justify="space-between" :size="8">
            <n-button v-if="editMode" type="primary" size="small" @click="saveChapterEdit">保存修改</n-button>
          <n-space justify="end" :size="8">
            <n-button @click="goReadChapter(selectedChapter.number)">阅读已写内容</n-button>
            <n-button type="primary" @click="goWriteChapter(selectedChapter.number)">去写这一章</n-button>
          </n-space>
          </n-space>
        </template>
      </n-drawer-content>
    </n-drawer>
    </template>
  </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { ArrowLeft, MessageSquare, PenLine } from "lucide-vue-next"
import * as writingApi from "../../api/writing"
import { useToast } from "../../composables/useToast"
import OutlineTree from "./components/OutlineTree.vue"
import CastPanel from "./components/CastPanel.vue"
import ForeshadowPanel from "./components/ForeshadowPanel.vue"
import ChatLog, { type ChatMessage } from "./components/ChatLog.vue"
import WinFormulaChecker from "../../components/shared/WinFormulaChecker.vue"
import InlineEditor from "../../components/shared/InlineEditor.vue"

const route = useRoute()
const router = useRouter()
const novelId = computed(() => route.params.novelId as string)

const novelTitle = ref("")
const worldInfo = ref<Record<string, any[]>>({})
const taboos = ref<string[]>([])
const styleConvention = ref<Record<string, string>>({})
const subculturePackageId = ref("")
const activeTab = ref("outline")
const loading = ref(true)
const designData = ref<any>(null)
const chatMessages = ref<ChatMessage[]>([])
const characters = ref<any[]>([])
const drawerOpen = ref(false)
const selectedChapter = ref<any>(null)

const characterCount = computed(() => {
  const ds = designData.value
  if (!ds?.cast_relations) return characters.value.length
  return Object.keys(ds.cast_relations).length || characters.value.length
})

const totalChapters = computed(() => {
  const ds = designData.value
  if (!ds?.beat_allocation) return 0
  return ds.beat_allocation.length
})

function selectChapter(ch: any) {
  // Resolve chapter info from beat_allocation
  const beat = designData.value?.beat_allocation?.find((b: any) => b.chapter_number === ch.number)
  const storylineNames = (designData.value?.storylines || [])
    .filter((sl: any) => beat?.storyline_milestones?.some((m: string) => m.includes(sl.name)) || ch.synopsis?.includes(sl.name?.slice(0,3)))
    .map((sl: any) => sl.name)
  selectedChapter.value = {
    ...ch,
    storylineNames: storylineNames.slice(0, 3),
    foreshadowIds: beat?.foreshadow_ids || [],
    characters: beat?.characters || [],
    sceneSequence: beat?.scene_sequence || [],
  }
  editForm.value = { synopsis: ch.synopsis || '', characters: beat?.characters || [], positioning: beat?.positioning || '', keyEvents: beat?.key_events || [], foreshadowProgress: beat?.foreshadow_progress || [], worldPoints: beat?.world_points || [], pacing: beat?.pacing || 'normal' }
  drawerOpen.value = true
}

function goReadChapter(num: number) {
  router.push(`/writing/${novelId.value}/chapter/${num}?mode=read`)
}
function goWriteChapter(num: number) {
  router.push(`/writing/chapter/${novelId.value}?ch=${num}`)
}

const editMode = ref(false)
const toast = useToast()
const editForm = ref({ synopsis: '', characters: [] as string[], positioning: '', keyEvents: [] as string[], foreshadowProgress: [] as string[], worldPoints: [] as string[], pacing: 'normal' })

const pacingOptions = [{label:'舒缓',value:'slow'},{label:'正常',value:'normal'},{label:'紧张',value:'fast'},{label:'高潮',value:'climax'}]

async function saveChapterEdit() {
  // Save back to outline content via store
  const outline = designData.value?.outline
  if (!outline || !selectedChapter.value) return
  // ponytail: update in-memory design data; real persistence via store.saveOutline
  const ch = selectedChapter.value
  ch.synopsis = editForm.value.synopsis
  ch.characters = [...editForm.value.characters]
  selectedChapter.value.characters = [...editForm.value.characters]
  const beat = designData.value?.beat_allocation?.find((b: any) => b.chapter_number === ch.number)
  if (beat) {
    beat.characters = ch.characters
    beat.synopsis = ch.synopsis
    beat.positioning = editForm.value.positioning
    beat.key_events = editForm.value.keyEvents
    beat.foreshadow_progress = editForm.value.foreshadowProgress
    beat.world_points = editForm.value.worldPoints
    beat.pacing = editForm.value.pacing
  }
  try {
    await writingApi.saveOutline(novelId.value as string, designData.value)
    await writingApi.saveChapterPlan(novelId.value as string, selectedChapter.value.number, {
      synopsis: editForm.value.synopsis,
      characters_in_scene: editForm.value.characters,
      positioning: editForm.value.positioning,
      key_events: editForm.value.keyEvents,
      foreshadow_progress: editForm.value.foreshadowProgress,
      world_points: editForm.value.worldPoints,
      pacing: editForm.value.pacing,
    })
    toast.success("保存成功")
  } catch (e) { toast.error("保存失败") }
}

const dimensionEntries = computed(() => {
  const wi = worldInfo.value
  if (!wi || Object.keys(wi).length === 0) return [] as { key: string; docs: { title: string; category: string; summary: string; keywords: string[] }[] }[]
  return Object.entries(wi).map(([key, docs]) => ({ key, docs: (docs || []) as { title: string; category: string; summary: string; keywords: string[] }[] }))
})

onMounted(async () => {
  try {
    const { data } = await writingApi.getNovelContext(novelId.value)
    novelTitle.value = data.title || ""
    worldInfo.value = data.world_info || {}
    taboos.value = data.taboos || []
    styleConvention.value = data.style_convention || {}
    subculturePackageId.value = data.subculture_package_id || ""
  } catch { toast.warning("加载设计数据失败") }

  try {
    const { data } = await writingApi.getPipelineState(novelId.value)
    if (data?.has_state && data.state_values) {
      designData.value = data.state_values
      if (data.state_values.chat_log?.length) {
        chatMessages.value = data.state_values.chat_log
      }
    }
  } catch { toast.warning("加载管线状态失败") }

  // Fallback: load outline from dedicated outline API if pipeline state has no data
  if (!designData.value) {
    try {
      const { data } = await writingApi.getOutline(novelId.value)
      if (data) designData.value = data
    } catch { /* ignore */ }
  }

  try {
    const { data } = await writingApi.getCharacters(novelId.value)
    characters.value = data.characters || []
  } catch { toast.warning("加载角色列表失败") }

  loading.value = false
})
</script>

<style scoped>
.do-layout { display: flex; height: 100vh; overflow: hidden; }
.do-sidebar {
  width: 320px; flex-shrink: 0;
  border-right: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-elevated);
  display: flex; flex-direction: column;
  padding: 12px;
}
.do-sidebar-head {
  display: flex; align-items: center; gap: 6px;
  font-weight: 600; font-size: 13px;
  margin-bottom: 8px; padding-bottom: 8px;
  border-bottom: 1px solid var(--shuxia-divider);
  color: var(--shuxia-text-primary);
}
.do-root { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
.do-header { display: flex; align-items: center; gap: 10px; padding: 12px var(--shuxia-space-lg); flex-shrink: 0; }

.do-stats-bar {
  display: flex; gap: 0; margin: 0 var(--shuxia-space-lg) 16px;
  border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md); overflow: hidden;
}
.do-stat {
  flex: 1; display: flex; flex-direction: column; align-items: center;
  padding: 10px 8px; gap: 2px; border-right: 1px solid var(--shuxia-divider); background: var(--shuxia-bg-surface);
}
.do-stat:last-child { border-right: none; }
.do-stat-v { font-size: 18px; font-weight: 700; font-family: var(--shuxia-font-mono); color: var(--shuxia-accent); }
.do-stat-l { font-size: 10px; color: var(--shuxia-text-muted); }

:deep(.n-tabs) { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
:deep(.n-tabs-nav) { padding: 0 var(--shuxia-space-lg); flex-shrink: 0; }
:deep(.n-tab-pane) { flex: 1; overflow-y: auto; padding: 16px var(--shuxia-space-lg); }
.candidate-selected { border-color: var(--shuxia-accent) !important; background: var(--shuxia-accent-soft) !important; }

.worldmap-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 16px;
}
.worldmap-card {
  border: 1px solid var(--shuxia-border);
}
.dim-empty {
  padding: 60px 0;
}

.worldmap-source {
  margin-bottom: 20px;
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
  padding: 16px;
  background: var(--shuxia-bg-surface);
}
.worldmap-source-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 12px; padding-bottom: 8px;
  border-bottom: 1px solid var(--shuxia-divider);
}
.worldmap-section-title {
  font-size: 12px; font-weight: 600; color: var(--shuxia-text-secondary);
  margin-bottom: 6px; display: flex; align-items: center; gap: 6px;
}
.worldmap-taboos { margin-bottom: 12px; }
.worldmap-taboo-list { display: flex; flex-direction: column; gap: 4px; padding: 4px 0; }
.worldmap-taboo-item { display: flex; gap: 6px; font-size: 12px; line-height: 1.5; }
.worldmap-taboo-num { font-family: var(--shuxia-font-mono); color: var(--shuxia-text-muted); min-width: 20px; }

.worldmap-style-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 8px;
}
.worldmap-style-card {
  padding: 8px 10px;
  border: 1px solid var(--shuxia-divider);
  border-radius: var(--shuxia-radius-sm);
  background: var(--shuxia-bg-base);
}
.worldmap-style-key {
  display: block; font-size: 10px; font-weight: 600;
  color: var(--shuxia-accent); text-transform: uppercase; margin-bottom: 2px;
}
.worldmap-style-val {
  display: block; font-size: 12px; color: var(--shuxia-text-secondary); line-height: 1.5;
}
</style>

