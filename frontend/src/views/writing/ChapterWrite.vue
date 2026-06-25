<template>
  <div class="cw-root">
    <!-- ====== Top Status Bar ====== -->
    <div class="cw-topbar">
      <div class="cw-topbar-left">
        <n-button text size="small" @click="router.push('/writing/novels')">
          <template #icon><n-icon :size="16"><ArrowLeft /></n-icon></template>
        </n-button>
        <span class="cw-title">{{ novelTitle || novelId.slice(0,8) }}</span>
        <span class="cw-pkg" v-if="packageName">· {{ packageName }}</span>
      </div>
      <div class="cw-topbar-center">
        <span class="cw-stat"><strong>{{ chapters.length }}</strong> 章</span>
        <span class="cw-stat"><strong>{{ completedCount }}</strong> 收稿</span>
        <span class="cw-stat"><strong>{{ fmtWords(totalWords) }}</strong> 字</span>
      </div>
      <div class="cw-topbar-right">
        <n-tag v-if="pipelineStatus === 'running'" size="small" type="warning" :bordered="false"><n-spin :size="12" /> 运行中</n-tag>
        <n-tag v-else-if="pipelineStatus === 'review'" size="small" type="info" :bordered="false">待审阅</n-tag>
        <n-tag v-else-if="writing || streaming" size="small" type="warning" :bordered="false">写作中</n-tag>
        <n-switch v-model:value="workMode" checked-value="managed" unchecked-value="assisted" size="small">
          <template #unchecked>辅助</template>
          <template #checked>托管</template>
        </n-switch>
        <n-button size="small" quaternary @click="searchOpen = true" title="搜索章节内容">
          <template #icon><n-icon :size="15"><SearchIcon /></n-icon></template>
        </n-button>
        <n-button size="small" secondary @click="router.push('/writing/' + novelId + '/cast')">角色</n-button>
        <n-button size="small" secondary @click="router.push('/writing/' + novelId + '/foreshadows')">伏笔</n-button>
        <n-button size="small" secondary @click="router.push('/writing/' + novelId + '/audit')">审计</n-button>
      </div>
    </div>

    <!-- Search Panel -->
    <ChapterSearchPanel
      v-model="searchOpen"
      :novel-id="novelId"
      @select="(n: number) => selectChapter(n)"
    />

    <!-- ====== Main 3-Panel Split ====== -->
    <div class="cw-body">
      <n-split direction="horizontal" :min="0.10" :max="0.25" :default-size="0.18" class="cw-split">
        <!-- LEFT: PipelinePanel -->
        <template #1>
          <PipelinePanel :novel-id="novelId" :writing="writing || streaming" @status-change="handlePipelineStatus" />
        </template>

        <template #2>
          <n-split direction="horizontal" :min="0.60" :max="0.85" :default-size="0.75" class="cw-main-split">
            <!-- CENTER: Tabs + Editor -->
            <template #1>
              <div class="cw-center">
                <!-- Chapter Tabs -->
                <div class="cw-tabs-bar">
                  <div class="cw-tabs">
                    <div v-for="ch in sortedChapterList" :key="ch.number"
                         class="cw-tab" :class="{ active: activeChapter === ch.number }"
                         @click="selectChapter(ch.number)">
                      <span class="cw-tab-num">{{ ch.number }}</span>
                      <span class="cw-tab-title">{{ ch.title || '未命名' }}</span>
                      <span class="cw-tab-words">{{ fmtWords(chapterWordCounts[ch.number] || 0) }}</span>
                    </div>
                  </div>
                  <n-button size="tiny" quaternary @click="startNewChapter" class="cw-tab-add">
                    <template #icon><n-icon :size="14"><Plus /></n-icon></template>
                  </n-button>
                </div>

                <!-- New Chapter Form -->
                <div v-if="showNewChapter" class="cw-new-chapter">
                  <n-card size="small" title="新建章节" segmented>
                    <n-grid cols="3" x-gap="12">
                      <n-gi><n-form-item label="章号" label-placement="left"><n-input-number v-model:value="form.chapterNumber" :min="1" :max="9999" style="width:100%" /></n-form-item></n-gi>
                      <n-gi><n-form-item label="标题" label-placement="left"><n-input v-model:value="form.chapterTitle" placeholder="如：开端" /></n-form-item></n-gi>
                      <n-gi><n-form-item label="场景描述"><n-input v-model:value="form.sceneDescription" placeholder="留空由 AI 自主发挥" /></n-form-item></n-gi>
                    </n-grid>
                    <n-space justify="end" style="margin-top:8px">
                      <n-button size="small" @click="showNewChapter=false">取消</n-button>
                      <n-button size="small" type="primary" @click="triggerWrite" :loading="writing" :disabled="!form.chapterNumber">
                        <template #icon><n-icon :size="14"><SparklesIcon /></n-icon></template>
                        触发 AI 写作
                      </n-button>
                    </n-space>
                  </n-card>
                </div>

                <!-- Streaming Display -->
                <div v-else-if="streaming" class="cw-streaming">
                  <div class="cw-stream-header">
                    <n-spin :size="16" />
                    <n-text strong style="font-size:15px">AI 写作中 — 第 {{ form.chapterNumber }} 章</n-text>
                    <n-tag type="warning" size="small" :bordered="false" round>{{ streamContent.length }} 字</n-tag>
                    <div class="cw-stream-events">
                      <n-tag v-for="ev in nodeEvents" :key="ev.event" :type="ev.done?'success':'default'" size="tiny" :bordered="false" round>
                        <n-spin v-if="!ev.done" :size="10" /> {{ ev.label || ev.event }}
                      </n-tag>
                    </div>
                  </div>
                  <div class="cw-stream-body">
                    <pre class="cw-stream-text">{{ streamContent }}</pre>
                  </div>
                </div>

                <!-- Editor -->
                <div v-else-if="activeChapter" class="cw-editor-view">
                  <div class="cw-editor-toolbar">
                    <div class="cw-editor-toolbar-left">
                      <n-button-group size="tiny">
                        <n-button @click="prevChapter" :disabled="!canPrev" quaternary><template #icon><n-icon :size="14"><ChevronLeft /></n-icon></template></n-button>
                        <n-button @click="nextChapter" :disabled="!canNext" quaternary><template #icon><n-icon :size="14"><ChevronRight /></n-icon></template></n-button>
                      </n-button-group>
                      <n-divider vertical />
                      <n-tag size="small" :bordered="false" type="info">{{ fmtWords(currentDraft.length) }} 字</n-tag>
                      <n-tag size="small" :bordered="false" :type="saveStatus === 'saved' ? 'success' : saveStatus === 'saving' ? 'warning' : 'error'" round>{{ saveStatusText }}</n-tag>
                    </div>
                    <div class="cw-editor-toolbar-right">
                      <n-button size="tiny" @click="showPreview=!showPreview" quaternary>{{ showPreview ? '编辑' : '预览' }}</n-button>
                      <n-button size="tiny" @click="resetEditor" :disabled="!hasChanges" quaternary>重置</n-button>
                      <n-button size="tiny" type="primary" @click="saveEditor()" :loading="saving" :disabled="!hasChanges">保存</n-button>
                    </div>
                  </div>
                  <div v-if="showPreview" class="cw-preview" v-html="sanitizedPreviewHtml" />
                  <div v-else class="cw-editor-body">
                    <div v-if="chapterLoading" class="cw-editor-loading"><n-skeleton text :repeat="10" /></div>
                    <n-input v-else v-model:value="editorContent" type="textarea" placeholder="开始写作...&#10;&#10;Ctrl+S 保存" class="cw-textarea" :autosize="{ minRows: 10 }" @update:value="onContentChange" />
                  </div>
                </div>

                <!-- Empty State -->
                <div v-else class="cw-empty">
                  <n-empty description="选择上方章节开始编辑，或创建新章" size="large">
                    <template #extra><n-button type="primary" @click="startNewChapter" style="margin-top:12px">创建第一章</n-button></template>
                  </n-empty>
                </div>
              </div>
            </template>

            <!-- RIGHT: Details + Review + Context -->
            <template #2>
              <div class="cw-right">
                <ChapterRightPanel
                  :novel-id="novelId"
                  :package-id="packageId"
                  :active-chapter="activeChapter"
                  :current-chapter="currentChapter"
                  :current-draft="currentDraft"
                  :last-saved-time="lastSavedTime"
                  :context-data="contextData"
                  :show-all-taboos="showAllTaboos"
                  :combat-score-result="combatScoreResult"
                  :combat-score-loading="combatScoreLoading"
                  :drama-score-result="dramaScoreResult"
                  :drama-score-loading="dramaScoreLoading"
                  :theme-check-result="themeCheckResult"
                  :theme-check-loading="themeCheckLoading"
                  :latest-review="latestReview"
                  :dim-labels="dimLabels"
                  :review-failed-dims="reviewFailedDims"
                  @update:show-all-taboos="showAllTaboos = $event"
                  @run-combat-score="runCombatScore"
                  @run-drama-score="runDramaScore"
                  @run-theme-check="runThemeCheck"
                />

                <!-- 5. 对话分析 -->
                <ChapterDialogueAnalyzer
                  v-if="activeChapter"
                  :dialogue-lines="dialogueLines"
                  :stats="dialogueStats"
                />

                <!-- 6. 实时规则检查 -->
                <n-collapse v-if="activeChapter" :default-expanded-names="realtimeViolationCount > 0 ? ['rules'] : []" class="cw-rules-group">
                  <n-collapse-item name="rules">
                    <template #header>
                      <span style="font-size:12px;font-weight:600">实时规则</span>
                      <n-tag v-if="realtimeViolationCount > 0" size="tiny" type="error" :bordered="false" round style="margin-left:6px">{{ realtimeViolationCount }}</n-tag>
                      <n-tag v-else size="tiny" type="success" :bordered="false" round style="margin-left:6px">&#x2713;</n-tag>
                    </template>
                    <div v-if="realtimeViolations.length" class="cw-rule-block">
                      <div class="cw-rule-label">术语红线</div>
                      <div v-for="v in realtimeViolations.slice(0, 5)" :key="v.line + v.alias" class="cw-rule-item">
                        <n-tag size="tiny" type="error" :bordered="false">L{{ v.line }}</n-tag>
                        <span class="cw-rule-alias">{{ v.alias }}</span>
                        <span class="cw-rule-arrow">&rarr;</span>
                        <span class="cw-rule-canonical">{{ v.canonical }}</span>
                      </div>
                      <div v-if="realtimeViolations.length > 5" class="cw-rule-more">...还有 {{ realtimeViolations.length - 5 }} 条</div>
                    </div>
                    <div class="cw-rule-block">
                      <div class="cw-rule-label">感官通道覆盖</div>
                      <div class="cw-sensory-grid">
                        <div class="cw-sensory-item" :class="{ missing: sensoryCoverage.visual === 0 }">
                          <span class="cw-sensory-count">{{ sensoryCoverage.visual }}</span>
                          <span class="cw-sensory-name">视觉</span>
                        </div>
                        <div class="cw-sensory-item" :class="{ missing: sensoryCoverage.auditory === 0 }">
                          <span class="cw-sensory-count">{{ sensoryCoverage.auditory }}</span>
                          <span class="cw-sensory-name">听觉</span>
                        </div>
                        <div class="cw-sensory-item" :class="{ missing: sensoryCoverage.tactile === 0 }">
                          <span class="cw-sensory-count">{{ sensoryCoverage.tactile }}</span>
                          <span class="cw-sensory-name">触觉</span>
                        </div>
                        <div class="cw-sensory-item" :class="{ missing: sensoryCoverage.olfactory === 0 }">
                          <span class="cw-sensory-count">{{ sensoryCoverage.olfactory }}</span>
                          <span class="cw-sensory-name">嗅觉</span>
                        </div>
                      </div>
                    </div>
                  </n-collapse-item>
                </n-collapse>
              </div>
            </template>
          </n-split>
        </template>
      </n-split>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useMessage } from 'naive-ui'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import {
  ArrowLeft, ChevronLeft, ChevronRight,
  Sparkles, Search, Plus,
} from 'lucide-vue-next'
import * as writingApi from '../../api/writing'
import { useWritingStore } from '../../stores/writing'
import PipelinePanel from '../../components/workbench/PipelinePanel.vue'
import ChapterSearchPanel from './components/ChapterSearchPanel.vue'
import ChapterDialogueAnalyzer from './components/ChapterDialogueAnalyzer.vue'
import ChapterRightPanel from './components/ChapterRightPanel.vue'
import { useDebouncedTask } from '../../composables/useDebouncedTask'

const route = useRoute()
const router = useRouter()
const store = useWritingStore()
const message = useMessage()

const novelId = computed(() => route.params.novelId as string)
const novelTitle = ref('')
const packageName = ref('')
const packageId = ref('')

const SparklesIcon = Sparkles
const SearchIcon = Search

// ── UI State ──
const showNewChapter = ref(false)
const sortedChapterList = computed(() =>
  chapters.value.map((c: any) => {
    const wc = chapterWordCounts.value[c.number] || 0
    return { ...c, wordCount: wc }
  }).sort((a: any, b: any) => a.number - b.number)
)
function startNewChapter() {
  showNewChapter.value = true
  form.chapterNumber = (chapters.value.length || 0) + 1
  form.chapterTitle = ''
  form.sceneDescription = ''
}

// ── State ──
const chapters = ref<any[]>([])
const chaptersLoading = ref(false)
const activeChapter = ref<number | null>(null)
const currentChapter = ref<any>(null)
const currentDraft = ref('')
const currentReviews = ref<any[]>([])

const editorContent = ref('')
const originalContent = ref('')
const realtimeViolations = ref<any[]>([])
const realtimeViolationCount = computed(() => realtimeViolations.value.length)
const sensoryCoverage = ref({ visual: 0, auditory: 0, tactile: 0, olfactory: 0 })
const hasChanges = computed(() => editorContent.value !== originalContent.value)
const showPreview = ref(false)
const sanitizedPreviewHtml = computed(() => {
  try {
    const raw = marked.parse(editorContent.value || '') as string
    return DOMPurify.sanitize(raw)
  } catch { return '' }
})

const saving = ref(false)
const lastSavedTime = ref('')
const saveStatus = ref<'saved' | 'unsaved' | 'saving'>('saved')
const saveStatusText = computed(() => {
  if (saveStatus.value === 'saving') return '保存中...'
  if (saveStatus.value === 'unsaved') return '未保存'
  return '已保存'
})
const autosaveTask = useDebouncedTask(
  async () => {
    if (!hasChanges.value || !activeChapter.value) return
    await saveEditor(true)
  },
  30000,
  { onError: () => { message.error('自动保存失败') } },
)

function onKeydown(e: KeyboardEvent) {
  if ((e.ctrlKey || e.metaKey) && e.key === 's') {
    e.preventDefault()
    if (hasChanges.value) saveEditor()
  }
}

const writing = ref(false)
const streaming = ref(false)
const streamContent = ref('')
const nodeEvents = ref<any[]>([])

const chapterLoading = ref(false)
const chapterWordCounts = ref<Record<number, number>>({})

const workMode = ref<'assisted' | 'managed'>('assisted')
const pipelineStatus = ref<'idle' | 'running' | 'review' | 'done'>('idle')

// ── 评估状态 ──
const combatScoreResult = ref<any>(null)
const combatScoreLoading = ref(false)
const dramaScoreResult = ref<any>(null)
const dramaScoreLoading = ref(false)
const themeCheckResult = ref<any>(null)
const themeCheckLoading = ref(false)

async function runCombatScore() {
  if (!editorContent.value) return
  combatScoreLoading.value = true
  try { const { data } = await writingApi.combatScore(editorContent.value); combatScoreResult.value = data }
  catch (e) { console.warn('[ChapterWrite] combat score failed', e) }
  finally { combatScoreLoading.value = false }
}

async function runDramaScore() {
  if (!editorContent.value) return
  dramaScoreLoading.value = true
  try { const { data } = await writingApi.dramaScore(editorContent.value); dramaScoreResult.value = data }
  catch (e) { console.warn('[ChapterWrite] drama score failed', e) }
  finally { dramaScoreLoading.value = false }
}

// ── 对话分析 ──
interface DialogueLine { text: string; power: string; emotion: string; info: string; line: number }
const dialogueLines = ref<DialogueLine[]>([])

const POWER_HIGH = /(命令|必须|不许|禁止|跪下|滚|杀|灭|诛|斩|罚|处死)/g
const POWER_LOW = /(求|请|能否|可以吗|饶命|不敢|遵命|听令)/g
const EMOTION_POS = /(笑|喜|乐|愉悦|欣慰|温暖|感动)/g
const EMOTION_NEG = /(怒|恨|悲|哀|恐惧|颤抖|颤|怕|惊)/g
const INFO_HIGH = /(告诉|发现|原来|竟然|因为|所以|灵子|灵场|灵压|频率|功率|耦合)/g

function analyzeDialogue(text: string): DialogueLine[] {
  const results: DialogueLine[] = []
  const re = /"[^"]{4,}"|"[^"]{4,}"|「[^」]{4,}」|『[^』]{4,}』/g
  let match: RegExpExecArray | null
  let lineNum = 1
  while ((match = re.exec(text)) !== null) {
    const dtext = match[0].replace(/^["「『]/, '').replace(/["」』]$/, '')
    const ph = POWER_HIGH.test(dtext) ? '高' : POWER_LOW.test(dtext) ? '低' : '中'
    const em = EMOTION_POS.test(dtext) ? '+' : EMOTION_NEG.test(dtext) ? '-' : '0'
    const info = INFO_HIGH.test(dtext) ? '高' : '低'
    lineNum = (text.slice(0, match.index).match(/\n/g) || []).length + 1
    results.push({ text: dtext.slice(0, 60) + (dtext.length > 60 ? '...' : ''), power: ph, emotion: em, info, line: lineNum })
    POWER_HIGH.lastIndex = 0; POWER_LOW.lastIndex = 0
    EMOTION_POS.lastIndex = 0; EMOTION_NEG.lastIndex = 0; INFO_HIGH.lastIndex = 0
  }
  return results
}

let dialogueTimer: ReturnType<typeof setTimeout> | null = null
watch(editorContent, (val) => {
  if (dialogueTimer) clearTimeout(dialogueTimer)
  dialogueTimer = setTimeout(() => {
    dialogueLines.value = analyzeDialogue(val)
  }, 2000)
}, { immediate: true })

async function runThemeCheck() {
  if (!editorContent.value) return
  themeCheckLoading.value = true
  try { const { data } = await writingApi.themeCheck(editorContent.value); themeCheckResult.value = data }
  catch (e) { console.warn('[ChapterWrite] theme check failed', e) }
  finally { themeCheckLoading.value = false }
}
function handlePipelineStatus(status: string) { pipelineStatus.value = status as any }

const form = reactive({
  chapterNumber: 1,
  chapterTitle: '',
  sceneDescription: '',
  charactersInScene: [] as string[],
})

// ── Search ──
const searchOpen = ref(false)

// ── Context ──
const contextData = ref<any>(null)
const showAllTaboos = ref(false)
const contextLoading = ref(false)

// ── Cast ──
const castRelations = ref<any[]>([])
const castLoading = ref(false)

// ── Computed ──
const completedCount = computed(() => chapters.value.filter((c: any) => c.status === 'completed').length)
const totalWords = computed(() => {
  let sum = 0
  for (const w of Object.values(chapterWordCounts.value)) sum += Number(w)
  return sum
})

const sortedChapterNums = computed(() =>
  chapters.value.map((c: any) => c.number).sort((a: number, b: number) => a - b)
)
const activeIndex = computed(() => {
  if (!activeChapter.value) return -1
  return sortedChapterNums.value.indexOf(activeChapter.value)
})
const canPrev = computed(() => activeIndex.value > 0)
const canNext = computed(() => activeIndex.value >= 0 && activeIndex.value < sortedChapterNums.value.length - 1)

const dimLabels: Record<string, string> = {
  world_building: '世界观', society: '社会结构', character: '人物塑造',
  plot: '情节逻辑', theme: '主题一致性', aesthetic: '审美风格',
}
const reviewFailedDims = computed(() => {
  const r = latestReview.value
  if (!r?.dimensions) return []
  return Object.entries(r.dimensions).filter(([,s]) => (s as number) < 70).map(([k]) => k)
})

const dialogueStats = computed(() => {
  if (!dialogueLines.value.length) return ''
  const highP = dialogueLines.value.filter(d => d.power === '高').length
  const lowI = dialogueLines.value.filter(d => d.info === '低').length
  if (highP > dialogueLines.value.length * 0.6) return '⚠ 对话权力失衡 (P高占' + Math.round(highP/dialogueLines.value.length*100) + '%)，建议增加信息交换'
  if (lowI > dialogueLines.value.length * 0.7) return '⚠ 信息增量偏低，考虑增加揭示性对话'
  return '✓ 对话结构正常'
})

const latestReview = computed(() => {
  if (!currentReviews.value.length) return null
  return currentReviews.value[currentReviews.value.length - 1]
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
  autosaveTask.cancel()
})

// ── Methods ──
function fmtWords(n: number): string {
  if (!n) return '0'
  if (n >= 10000) return (n / 10000).toFixed(1) + 'w'
  if (n >= 1000) return (n / 1000).toFixed(1) + 'k'
  return String(n)
}

async function loadChapters() {
  chaptersLoading.value = true
  try {
    const { data } = await writingApi.getNovelContext(novelId.value)
    chapters.value = data.chapters || []
    novelTitle.value = data.title || ''
    packageId.value = data.subculture_package_id || ''
    const wordResults = await Promise.all(
      chapters.value.map(ch => store.fetchChapter(novelId.value, ch.number).catch(() => null))
    )
    for (let i = 0; i < chapters.value.length; i++) {
      chapterWordCounts.value[chapters.value[i].number] = wordResults[i]?.chapter?.word_count || 0
    }
  } catch { console.warn('[ChapterWrite] loadChapters failed') }
  finally { chaptersLoading.value = false }
}

async function loadContext() {
  contextLoading.value = true
  try {
    const { data: ctxData } = await writingApi.getNovelContext(novelId.value)
    contextData.value = ctxData
    if (packageId.value) {
      try {
        const pr = await writingApi.getPackage(packageId.value)
        packageName.value = pr.data.name || ''
      } catch (e) { console.warn('[ChapterWrite] failed', e) }
    }
  } catch (e) { console.warn('[ChapterWrite] loadContext failed', e) }
  finally { contextLoading.value = false }
}

async function loadCharacters() {
  castLoading.value = true
  try {
    const res = await writingApi.getCharacters(novelId.value)
    castRelations.value = (res.data as any).cast_relations || []
  } catch (e) { console.warn('[ChapterWrite] loadCharacters failed', e) }
  finally { castLoading.value = false }
}

function selectChapter(num: number) {
  activeChapter.value = num
  loadChapterDetail(num)
}

async function loadChapterDetail(num: number) {
  chapterLoading.value = true
  try {
    const data = await store.fetchChapter(novelId.value, num)
    currentChapter.value = data.chapter
    currentReviews.value = data.reviews || []
    const draft = data.drafts?.[0]?.content || data.chapter?.content || ''
    currentDraft.value = draft
    editorContent.value = draft
    originalContent.value = draft
    chapterWordCounts.value[num] = draft.length
  } catch {
    currentChapter.value = null
    currentReviews.value = []
    editorContent.value = ''
    originalContent.value = ''
  } finally { chapterLoading.value = false }
}

function prevChapter() {
  const idx = activeIndex.value
  if (idx > 0) selectChapter(sortedChapterNums.value[idx - 1])
}
function nextChapter() {
  const idx = activeIndex.value
  if (idx < sortedChapterNums.value.length - 1) selectChapter(sortedChapterNums.value[idx + 1])
}

function onContentChange() {
  if (editorContent.value !== originalContent.value) {
    saveStatus.value = 'unsaved'
    store.setSaveStatus('unsaved')
    autosaveTask.schedule()
  }
}

function resetEditor() { editorContent.value = originalContent.value }

async function saveEditor(fromAutosave = false) {
  if (!hasChanges.value || !activeChapter.value) return
  if (fromAutosave && saveStatus.value === 'saved') return
  saveStatus.value = 'saving'
  store.setSaveStatus('saving')
  saving.value = true
  try {
    await writingApi.updateChapter(novelId.value, activeChapter.value, {
      content: editorContent.value,
      title: currentChapter.value?.title,
    })
    originalContent.value = editorContent.value
    chapterWordCounts.value[activeChapter.value] = editorContent.value.length
    store.setChapterWordCount(editorContent.value.length)
    lastSavedTime.value = new Date().toLocaleTimeString('zh-CN')
    saveStatus.value = 'saved'
    store.setSaveStatus('saved')
    if (!fromAutosave) message.success('已保存')
  } catch (e) {
    saveStatus.value = 'unsaved'
    store.setSaveStatus('unsaved')
    if (!fromAutosave) message.error('保存失败，请检查网络连接')
    console.warn('[ChapterWrite] save failed:', e)
  } finally { saving.value = false }
}

async function triggerWrite() {
  if (pipelineStatus.value === 'running' || pipelineStatus.value === 'review') {
    message.warning('当前有任务正在运行，请等待完成')
    return
  }
  writing.value = true
  streaming.value = true
  pipelineStatus.value = 'running'
  streamContent.value = ''
  nodeEvents.value = []
  try {
    const params = {
      novel_id: novelId.value,
      chapter_number: form.chapterNumber,
      chapter_title: form.chapterTitle || undefined,
      scene_description: form.sceneDescription,
      characters_in_scene: form.charactersInScene,
    }
    for await (const sse of writingApi.streamChapterWrite(params)) {
      try {
        const evt = JSON.parse(sse.data)
        if (evt.event === 'chunk') {
          streamContent.value += evt.text || ''
        } else if (evt.event === 'chapter_complete') {
          editorContent.value = evt.text || streamContent.value
          streaming.value = false
          pipelineStatus.value = 'done'
          showNewChapter.value = false
          await loadChapters()
          await loadCharacters()
          activeChapter.value = form.chapterNumber
          await loadChapterDetail(form.chapterNumber)
          originalContent.value = editorContent.value
        } else {
          const eventLabels: Record<string, string> = {
            'chapter_outline': '大纲生成',
            'chapter_write': '正文写作',
            'chapter_review': '审查中',
            'chapter_complete': '已完成',
            'chunk': '生成中',
            'error': '错误',
          }
          nodeEvents.value.push({ ...evt, label: eventLabels[evt.event] || evt.event, done: evt.event !== 'chunk' })
        }
      } catch { /* SSE parse skip */ }
    }
  } catch (e) {
    console.warn('[ChapterWrite] stream failed:', e)
    message.error('AI 写作失败，请重试')
  } finally {
    writing.value = false
    streaming.value = false
  }
}

onMounted(async () => {
  window.addEventListener('keydown', onKeydown)
  showNewChapter.value = false
  await loadChapters()
  await loadContext()
  await loadCharacters()
  const drafts = chapters.value.filter((c: any) => c.status !== 'completed')
  if (drafts.length > 0) {
    const lastDraft = drafts[drafts.length - 1]
    selectChapter(lastDraft.number)
  } else if (chapters.value.length > 0) {
    selectChapter(chapters.value[chapters.value.length - 1].number)
  }
})
</script>

<style>
/* ── Root ── */
.cw-root { height: 100vh; display: flex; flex-direction: column; overflow: hidden; background: var(--shuxia-bg-base); }
.cw-body { flex: 1; min-height: 0; }
.cw-split, .cw-main-split { height: 100%; }

/* ── Top Bar ── */
.cw-topbar { display: flex; align-items: center; justify-content: space-between; padding: 6px 14px; flex-shrink: 0; border-bottom: 1px solid var(--shuxia-border); background: var(--shuxia-bg-elevated); gap: 12px; }
.cw-topbar-left { display: flex; align-items: center; gap: 8px; }
.cw-title { font-weight: 600; font-size: 14px; }
.cw-pkg { font-size: 11px; color: var(--shuxia-text-muted); }
.cw-topbar-center { display: flex; gap: 14px; font-size: 12px; color: var(--shuxia-text-secondary); }
.cw-stat strong { color: var(--shuxia-accent); font-family: var(--shuxia-font-mono); }
.cw-topbar-right { display: flex; align-items: center; gap: 8px; }

/* ── Chapter Tabs ── */
.cw-tabs-bar { display: flex; align-items: center; flex-shrink: 0; border-bottom: 1px solid var(--shuxia-border); background: var(--shuxia-bg-muted); padding: 0 8px; overflow: hidden; }
.cw-tabs { display: flex; flex: 1; overflow-x: auto; gap: 2px; padding: 4px 0; }
.cw-tab { display: flex; align-items: center; gap: 6px; padding: 5px 12px; cursor: pointer; border-radius: var(--shuxia-radius-sm) var(--shuxia-radius-sm) 0 0; font-size: 12px; flex-shrink: 0; white-space: nowrap; transition: background 120ms; border: 1px solid transparent; border-bottom: none; color: var(--shuxia-text-secondary); }
.cw-tab:hover { background: var(--shuxia-bg-surface); color: var(--shuxia-text-primary); }
.cw-tab.active { background: var(--shuxia-bg-base); color: var(--shuxia-accent); border-color: var(--shuxia-border); font-weight: 600; }
.cw-tab-num { font-family: var(--shuxia-font-mono); font-size: 11px; color: var(--shuxia-text-muted); }
.cw-tab.active .cw-tab-num { color: var(--shuxia-accent); }
.cw-tab-title { max-width: 100px; overflow: hidden; text-overflow: ellipsis; }
.cw-tab-words { font-size: 10px; font-family: var(--shuxia-font-mono); color: var(--shuxia-text-muted); }
.cw-tab-add { flex-shrink: 0; margin-left: 4px; }

/* ── Center Panel ── */
.cw-center { height: 100%; display: flex; flex-direction: column; overflow: hidden; }
.cw-new-chapter { padding: 16px 20px; flex-shrink: 0; }

/* ── Streaming ── */
.cw-streaming { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
.cw-stream-header { padding: 10px 16px; display: flex; align-items: center; gap: 10px; flex-shrink: 0; border-bottom: 1px solid var(--shuxia-border); flex-wrap: wrap; }
.cw-stream-events { display: flex; gap: 4px; flex-wrap: wrap; width: 100%; margin-top: 4px; }
.cw-stream-body { flex: 1; overflow-y: auto; padding: 20px 24px; }
.cw-stream-text { font-family: 'Source Han Serif SC', 'Noto Serif SC', Georgia, serif; font-size: 15px; line-height: 1.85; white-space: pre-wrap; margin: 0; color: var(--shuxia-text-primary); }

/* ── Editor ── */
.cw-editor-view { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
.cw-editor-toolbar { display: flex; align-items: center; justify-content: space-between; padding: 4px 14px; flex-shrink: 0; border-bottom: 1px solid var(--shuxia-divider); background: var(--shuxia-bg-surface); }
.cw-editor-toolbar-left { display: flex; align-items: center; gap: 8px; }
.cw-editor-toolbar-right { display: flex; align-items: center; gap: 6px; }
.cw-preview { flex: 1; overflow-y: auto; padding: 20px 28px; font-size: 15px; line-height: 1.85; color: var(--shuxia-text-primary); }
.cw-editor-body { flex: 1; min-height: 0; overflow: hidden; padding: 0; background: var(--shuxia-bg-base); }
.cw-editor-loading { padding: 20px; }
.cw-textarea { height: 100%; }
.cw-textarea :deep(.n-input-wrapper) { height: 100% !important; max-height: none !important; display: flex; flex-direction: column; background: transparent; }
.cw-textarea :deep(.n-input__textarea-el) {
  flex: 1; height: 100% !important; min-height: 200px;
  font-family: 'Cascadia Code', 'Fira Code', 'JetBrains Mono', 'Source Han Serif SC', monospace;
  font-size: 14px; line-height: 1.75; letter-spacing: 0.02em;
  overflow-y: auto !important; resize: none; padding: 16px 20px;
  color: var(--shuxia-text-primary); background: var(--shuxia-bg-base);
  border: none !important; outline: none;
  tab-size: 4;
}
.cw-empty { flex: 1; display: flex; align-items: center; justify-content: center; }

/* ── Right Panel ── */
.cw-right { height: 100%; overflow-y: auto; background: var(--shuxia-bg-muted); border-left: 1px solid var(--shuxia-border); padding: 8px; display: flex; flex-direction: column; gap: 6px; }
.cw-right-section { background: var(--shuxia-bg-surface); border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md); padding: 10px 12px; }
.cw-right-title { font-size: 11px; font-weight: 600; margin-bottom: 6px; color: var(--shuxia-text-primary); }
.cw-right-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; }
.cw-right-item { display: flex; flex-direction: column; gap: 1px; }
.cw-right-label { font-size: 10px; color: var(--shuxia-text-muted); }
.cw-right-val { font-size: 11px; color: var(--shuxia-text-primary); font-weight: 500; }
.cw-review-header { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.cw-review-score { font-size: 12px; font-weight: 600; font-family: var(--shuxia-font-mono); color: var(--shuxia-accent); }
.cw-review-critique { font-size: 11px; line-height: 1.5; color: var(--shuxia-text-secondary); margin: 6px 0; }
.cw-review-dims { margin-top: 6px; font-size: 12px; }
.cw-review-dims :deep(.n-collapse-item__header) { padding: 6px 8px; font-size: 12px; }
.cw-dim-name { font-weight: 500; }
.cw-subfactors { padding: 4px 0; }
.cw-subfactor { display: flex; align-items: center; gap: 6px; padding: 3px 8px; font-size: 11px; border-radius: 3px; }
.cw-subfactor.fail { background: var(--shuxia-danger-soft); }
.cw-sf-name { flex: 1; color: var(--shuxia-text-secondary); }
.cw-sf-score { font-family: var(--shuxia-font-mono); font-weight: 600; color: var(--shuxia-accent); }
.cw-sf-threshold { font-weight: 400; color: var(--shuxia-text-muted); font-size: 10px; }
.cw-sf-hint { cursor: help; color: var(--shuxia-warning); font-weight: 700; font-size: 11px; margin-left: 2px; }
.cw-subfactors-empty { padding: 4px 8px; }
.cw-failed-dims { margin-top: 8px; padding: 6px 8px; background: var(--shuxia-danger-soft); border-radius: var(--shuxia-radius-sm); }

/* ── Realtime Rules ── */
.cw-rule-block { margin-top: 8px; }
.cw-rule-label { font-size: 10px; font-weight: 600; color: var(--shuxia-text-muted); text-transform: uppercase; margin-bottom: 4px; }
.cw-rule-item { display: flex; align-items: center; gap: 4px; padding: 2px 0; font-size: 11px; }
.cw-rule-alias { color: var(--shuxia-error); font-weight: 500; }
.cw-rule-arrow { color: var(--shuxia-text-muted); font-size: 10px; }
.cw-rule-canonical { color: var(--shuxia-success); font-size: 10px; }
.cw-rule-more { font-size: 10px; color: var(--shuxia-text-muted); padding: 2px 0; }
.cw-sensory-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 4px; }
.cw-sensory-item { text-align: center; padding: 4px; border-radius: var(--shuxia-radius-sm); background: var(--shuxia-bg-base); }
.cw-sensory-item.missing { background: var(--shuxia-warning-soft); }
.cw-sensory-icon { font-size: 14px; display: block; }
.cw-sensory-count { font-size: 13px; font-weight: 700; font-family: var(--shuxia-font-mono); color: var(--shuxia-accent); }

/* ── Context Panel ── */
.cw-context-doc { padding: 14px 16px !important; }
.cw-ctx-doc-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.cw-ctx-doc-title { font-family: var(--shuxia-font-mono); font-size: 13px; font-weight: 700; color: var(--shuxia-accent); }
.cw-ctx-doc-link { font-size: 11px !important; }
.cw-ctx-doc-block { margin-top: 12px; padding: 8px 10px; background: var(--shuxia-bg-base); border-radius: var(--shuxia-radius-sm); border: 1px solid var(--shuxia-divider); }
.cw-ctx-doc-block:first-of-type { margin-top: 0; }
.cw-ctx-doc-heading { font-family: var(--shuxia-font-mono); font-size: 11px; font-weight: 700; color: var(--shuxia-accent); margin-bottom: 6px; }
.cw-ctx-doc-count { font-weight: 400; color: var(--shuxia-text-muted); font-family: var(--shuxia-font-mono); }
.cw-ctx-doc-list { display: flex; flex-direction: column; gap: 4px; }
.cw-ctx-doc-item { display: flex; align-items: baseline; gap: 5px; font-size: 11px; line-height: 1.55; }
.cw-ctx-doc-num { font-family: var(--shuxia-font-mono); color: var(--shuxia-text-muted); font-size: 10px; min-width: 20px; flex-shrink: 0; text-align: right; }
.cw-ctx-doc-text { color: var(--shuxia-text-primary); }
.cw-ctx-doc-expand { margin-top: 6px; font-size: 11px !important; padding: 2px 6px; }
.cw-ctx-doc-kv-list { display: flex; flex-direction: column; gap: 3px; }
.cw-ctx-doc-kv-item { display: flex; gap: 4px; font-size: 11px; line-height: 1.5; }
.cw-ctx-doc-kv-key { color: var(--shuxia-accent); font-weight: 600; font-family: var(--shuxia-font-mono); font-size: 10px; white-space: nowrap; }
.cw-ctx-doc-kv-colon { color: var(--shuxia-text-muted); }
.cw-ctx-doc-kv-val { color: var(--shuxia-text-secondary); }
.cw-ctx-doc-tags { display: flex; flex-wrap: wrap; gap: 4px; }
.cw-ctx-doc-tag { font-size: 10px; padding: 2px 8px; border-radius: 10px; background: var(--shuxia-accent-soft); color: var(--shuxia-accent); border: 1px solid var(--shuxia-accent-border, rgba(24,160,88,0.2)); font-family: var(--shuxia-font-mono); }
.cw-ctx-doc-tag em { font-weight: 400; color: var(--shuxia-text-muted); font-style: normal; font-size: 9px; }
.cw-ctx-doc-empty { font-size: 11px; color: var(--shuxia-text-muted); padding: 8px 0; text-align: center; }

/* ── Collapse Groups ── */
.cw-assessment-group,
.cw-review-group,
.cw-rules-group {
  background: var(--shuxia-bg-surface);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
  overflow: hidden;
  font-size: 11px;
}
.cw-assessment-group :deep(.n-collapse-item__header),
.cw-review-group :deep(.n-collapse-item__header),
.cw-rules-group :deep(.n-collapse-item__header) {
  padding: 8px 12px;
  font-size: 12px;
}
.cw-assessment-group :deep(.n-collapse-item__content-inner),
.cw-review-group :deep(.n-collapse-item__content-inner),
.cw-rules-group :deep(.n-collapse-item__content-inner) {
  padding: 0 12px 10px;
}
.cw-assess-block { margin-bottom: 10px; }
.cw-assess-block:last-child { margin-bottom: 0; }
.cw-assess-label { font-size: 10px; font-weight: 600; color: var(--shuxia-text-muted); text-transform: uppercase; margin-bottom: 4px; }

/* ── Score Panels ── */
.cw-score-result { margin-top: 4px; }
.cw-score-num { font-size: 14px; font-weight: 700; font-family: var(--shuxia-font-mono); color: var(--shuxia-accent); margin-left: 6px; }
.cw-drama-dim { display: flex; align-items: center; gap: 4px; margin-top: 3px; }
.cw-drama-dim-label { font-size: 10px; color: var(--shuxia-text-muted); width: 48px; flex-shrink: 0; }
.cw-theme-signal { display: flex; align-items: center; gap: 4px; padding: 2px 0; font-size: 10px; }
.cw-theme-signal-name { font-family: var(--shuxia-font-mono); color: var(--shuxia-text-secondary); width: 80px; }
.cw-theme-signal-val { color: var(--shuxia-text-primary); }
.cw-theme-deviations { margin-top: 4px; display: flex; flex-wrap: wrap; gap: 2px; align-items: center; }
</style>
