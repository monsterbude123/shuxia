<template>
  <div class="cr-root">
    <div class="cr-header">
      <n-button text @click="router.back()">
        <template #icon><n-icon :size="16"><ArrowLeft /></n-icon></template>
        返回
      </n-button>
      <n-divider vertical />
      <n-text strong style="font-size:16px">第{{ chapterNum }}章 · {{ chapterTitle }}</n-text>
      <n-space style="margin-left:auto" :size="8">
        <n-tag v-if="wordCount" size="small" :bordered="false" round>{{ wordCount }} 字</n-tag>
        <n-button size="small" @click="openAiChat" :disabled="!hasChapterState">AI 对话</n-button>
        <n-button size="small" type="warning" @click="goRewrite">重写</n-button>
        <n-button size="small" :type="markingMode ? 'warning' : 'default'" @click="markingMode = !markingMode">{{ markingMode ? '退出标注' : '审阅标注' }}</n-button>
        <n-button size="small" type="primary" @click="goEdit">编辑</n-button>
      </n-space>
    </div>

    <div class="cr-body">
      <!-- 世界上下文信息条 -->
      <div v-if="worldContext && (worldContext.taboos?.length || Object.keys(worldContext.style_convention || {}).length)" class="cr-world-ctx">
        <div class="cr-world-ctx-bar" @click="worldCtxOpen = !worldCtxOpen">
          <n-icon :size="14"><component :is="worldCtxOpen ? ChevronUp : ChevronDown" /></n-icon>
          <span class="cr-world-ctx-label">世界上下文</span>
          <n-tag v-if="worldContext.taboos?.length" size="tiny" :bordered="false" type="warning" round>{{ worldContext.taboos.length }} 规约</n-tag>
          <n-tag v-if="Object.keys(worldContext.style_convention || {}).length" size="tiny" :bordered="false" type="info" round>{{ Object.keys(worldContext.style_convention).length }} 文风</n-tag>
        </div>
        <div v-if="worldCtxOpen" class="cr-world-ctx-body">
          <div v-if="worldContext.taboos?.length" class="cr-world-ctx-section">
            <div class="cr-world-ctx-section-title">宪法规约</div>
            <div class="cr-world-ctx-taboos">
              <n-tag v-for="(t, i) in worldContext.taboos.slice(0, 5)" :key="i" size="tiny" :bordered="false" type="warning">{{ t }}</n-tag>
              <n-text v-if="worldContext.taboos.length > 5" depth="3" style="font-size:10px">...共 {{ worldContext.taboos.length }} 条</n-text>
            </div>
          </div>
          <div v-if="Object.keys(worldContext.style_convention || {}).length" class="cr-world-ctx-section">
            <div class="cr-world-ctx-section-title">文风公约</div>
            <div class="cr-world-ctx-styles">
              <div v-for="(v, k) in worldContext.style_convention" :key="k" class="cr-world-ctx-style-item">
                <span class="cr-world-ctx-style-key">{{ k }}</span>: {{ v }}
              </div>
            </div>
          </div>
        </div>
      </div>
      <n-spin v-if="loading" style="display:flex;justify-content:center;padding:80px 0" />
      <n-empty v-else-if="!content && !loading" description="本章尚未写作" style="padding:80px 0">
        <template #extra>
          <n-button type="primary" @click="goEdit">去写这一章</n-button>
        </template>
      </n-empty>
      <div v-else class="cr-content">
        <div v-for="(para, i) in paragraphs" :key="i" class="cr-para" :class="{ 'cr-para-marked': annotations.some((a:any)=>a.paraIdx===i) }">
            {{ para }}
            <n-button v-if="markingMode" size="tiny" quaternary circle @click="addAnnotation(i)" class="cr-mark-btn" title="添加标注">+</n-button>
            <div v-if="markingMode" v-for="(ann, ai) in annotations.filter((a:any)=>a.paraIdx===i)" :key="ai" class="cr-annotation">
              <n-select v-model:value="ann.type" :options="annotationTypes.map(t=>({label:t,value:t}))" size="tiny" style="width:100px" @update:value="saveAnnotations" />
              <n-input v-model:value="ann.note" size="tiny" placeholder="备注..." @update:value="saveAnnotations" style="flex:1" />
              <n-button size="tiny" quaternary @click="removeAnnotation(annotations.indexOf(ann))" type="error">x</n-button>
            </div>
          </div>
      </div>
    </div>

    <!-- AI 对话 Drawer -->
    <n-drawer v-model:show="aiDrawerOpen" :width="420" placement="right">
      <n-drawer-content title="第{{ chapterNum }}章 · AI 对话">
        <n-spin v-if="aiLoading" style="display:flex;justify-content:center;padding:60px 0" />
        <n-empty v-else-if="!chapterState" description="未找到该章的 AI 对话记录" style="padding:60px 0">
          <template #extra>
            <n-text depth="3" style="font-size:12px">可能还未写作，或是手动编辑的章节</n-text>
          </template>
        </n-empty>
        <ChatLog v-else :messages="chatMessages" />
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { ArrowLeft, ChevronUp, ChevronDown } from "lucide-vue-next"
import * as writingApi from "../../api/writing"
import ChatLog, { type ChatMessage } from "./components/ChatLog.vue"

const route = useRoute()
const router = useRouter()
const novelId = computed(() => route.params.novelId as string)
const chapterNum = computed(() => Number(route.params.chapterNum))

const loading = ref(true)
const chapterTitle = ref("")
const content = ref("")
const wordCount = ref(0)

const paragraphs = computed(() => content.value.split(/\n{2,}/).filter((p: string) => p.trim()))

const aiDrawerOpen = ref(false)
const aiLoading = ref(false)
const chapterState = ref<any>(null)
const chatMessages = ref<ChatMessage[]>([])

const hasChapterState = ref(false)
const markingMode = ref(false)
const annotations = ref<any[]>([])
const annotationTypes = ['术语违规', '逻辑问题', '角色不一致', '文风问题', '其他']

// 世界上下文
const worldContext = ref<any>(null)
const worldCtxOpen = ref(false)

// 从 localStorage 加载标注
const annotationsKey = computed(() => `annotations_${novelId.value}_${chapterNum.value}`)

function loadAnnotations() {
  try { const stored = localStorage.getItem(annotationsKey.value); annotations.value = stored ? JSON.parse(stored) : [] }
  catch { annotations.value = [] }
}
function saveAnnotations() {
  localStorage.setItem(annotationsKey.value, JSON.stringify(annotations.value))
}
function addAnnotation(paraIdx: number) {
  annotations.value.push({ paraIdx, type: '术语违规', note: '', createdAt: new Date().toISOString() })
  saveAnnotations()
}
function removeAnnotation(idx: number) {
  annotations.value.splice(idx, 1)
  saveAnnotations()
}

function goEdit() {
  router.push(`/writing/chapter/${novelId.value}?ch=${chapterNum.value}`)
}
function goRewrite() {
  router.push(`/writing/chapter/${novelId.value}?ch=${chapterNum.value}&rewrite=1`)
}
async function openAiChat() {
  aiDrawerOpen.value = true
  if (!chapterState.value) {
    aiLoading.value = true
    try {
      const { data } = await writingApi.getPipelineState(novelId.value)
      if (data?.has_state && data.state_values) {
        chapterState.value = data.state_values
        if (data.state_values.chat_log?.length) {
          chatMessages.value = data.state_values.chat_log
        }
        hasChapterState.value = true
      }
    } catch { /* ignore */ }
    aiLoading.value = false
  }
}



onMounted(async () => {
  loadAnnotations()
  // 加载世界上下文
  try {
    const ctx = await writingApi.getNovelContext(novelId.value)
    if (ctx.data) worldContext.value = ctx.data
  } catch { /* 世界上下文加载失败不影响阅读 */ }
  try {
    const { data } = await writingApi.getChapter(novelId.value, chapterNum.value)
    chapterTitle.value = data.title || ""
    content.value = data.content || ""
    wordCount.value = data.word_count || 0
  } catch {
    // Chapter not written yet — show empty state
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.cr-root { height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
.cr-header { display: flex; align-items: center; gap: 10px; padding: 12px var(--shuxia-space-lg); flex-shrink: 0; border-bottom: 1px solid var(--shuxia-border); }
.cr-body { flex: 1; overflow-y: auto; padding: 24px var(--shuxia-space-lg); max-width: 720px; margin: 0 auto; width: 100%; }
.cr-content { line-height: 2; font-size: 16px; color: var(--shuxia-text-primary); }

.cr-para { margin-bottom: 16px; text-indent: 2em; position: relative; }
.cr-para-marked { background: var(--shuxia-warning-soft); border-radius: 4px; padding: 4px 8px; }
.cr-mark-btn { position: absolute; right: 4px; top: 2px; font-size: 12px; opacity: 0.5; }
.cr-mark-btn:hover { opacity: 1; }
.cr-annotation { display: flex; gap: 4px; margin-top: 4px; padding-left: 0; text-indent: 0; }

/* ── 世界上下文信息条 ── */
.cr-world-ctx {
  margin-bottom: 16px;
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
  overflow: hidden;
}
.cr-world-ctx-bar {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 12px; cursor: pointer;
  background: var(--shuxia-bg-muted);
  font-size: 12px; color: var(--shuxia-text-secondary);
  transition: background 120ms;
}
.cr-world-ctx-bar:hover { background: var(--shuxia-bg-surface); }
.cr-world-ctx-label { font-weight: 600; font-size: 12px; color: var(--shuxia-text-primary); }
.cr-world-ctx-body {
  padding: 10px 12px;
  background: var(--shuxia-bg-base);
  border-top: 1px solid var(--shuxia-divider);
}
.cr-world-ctx-section { margin-bottom: 10px; }
.cr-world-ctx-section:last-child { margin-bottom: 0; }
.cr-world-ctx-section-title { font-size: 11px; font-weight: 600; color: var(--shuxia-text-secondary); margin-bottom: 6px; }
.cr-world-ctx-taboos { display: flex; flex-wrap: wrap; gap: 4px; }
.cr-world-ctx-styles { display: flex; flex-direction: column; gap: 3px; }
.cr-world-ctx-style-item { font-size: 11px; line-height: 1.5; color: var(--shuxia-text-secondary); }
.cr-world-ctx-style-key { font-weight: 600; color: var(--shuxia-accent); font-size: 10px; text-transform: uppercase; }
</style>
