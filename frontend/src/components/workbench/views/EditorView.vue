<template>
  <div class="ev-root">
    <!-- 工具栏 -->
    <div class="ev-toolbar">
      <n-button size="tiny" quaternary @click="wrapSelection('**', '**')" title="粗体">
        <strong>B</strong>
      </n-button>
      <n-button size="tiny" quaternary @click="wrapSelection('*', '*')" title="斜体">
        <em>I</em>
      </n-button>
      <n-button size="tiny" quaternary @click="wrapSelection('## ', '')" title="标题">
        H
      </n-button>
      <span class="ev-toolbar-sep" />
      <!-- AI 行内编辑：选中文本后启用 -->
      <n-button
        size="tiny"
        :type="hasSelection ? 'primary' : 'default'"
        :disabled="!hasSelection || isStreaming || !novelId"
        ghost
        @click="onAIBtnClick"
        :title="!novelId ? '需要 novelId 才能调用 AI' : !hasSelection ? '请先选中文本' : '召唤 AI 修改选中文本'"
      >
        ✨ AI 编辑{{ hasSelection ? '（选中）' : '' }}
      </n-button>
      <n-button v-if="isStreaming" size="tiny" type="error" ghost @click="abortStream" title="中断流式">
        ⏹ 停止
      </n-button>
    </div>

    <!-- 指令输入条（AI 编辑触发后显示） -->
    <div v-if="showInstructionBar" class="ev-instruction-bar">
      <span class="ev-instruction-label">指令：</span>
      <input
        ref="instructionInputRef"
        v-model="instructionText"
        class="ev-instruction-input"
        placeholder="例如：让这段描写更有张力 / 增加环境细节 / 改为第一人称…"
        @keydown.enter.prevent="submitInstruction"
        @keydown.esc="cancelInstruction"
      />
      <n-button size="tiny" type="primary" :loading="isStreaming" :disabled="!instructionText.trim()" @click="submitInstruction">
        发送
      </n-button>
      <n-button size="tiny" quaternary @click="cancelInstruction">取消</n-button>
    </div>

    <!-- 编辑器区域 -->
    <div class="ev-editor-wrap">
      <!-- @ / / 补全下拉 -->
      <div v-if="showAutocomplete" class="ev-autocomplete" ref="autocompleteRef">
        <div
          v-for="item in autocompleteItems"
          :key="item.value"
          class="ev-ac-item"
          :class="{ 'ev-ac-item--active': autocompleteIndex === item.value }"
          @click="selectAutocomplete(item)"
          @mouseenter="autocompleteIndex = item.value"
        >
          <span class="ev-ac-label">{{ item.label }}</span>
          <span class="ev-ac-desc">{{ item.desc }}</span>
        </div>
      </div>

      <textarea
        ref="textareaRef"
        class="ev-textarea"
        :value="content"
        @input="onInput"
        @keydown="onKeydown"
        @mouseup="updateSelection"
        @keyup="updateSelection"
        @blur="updateSelection"
        placeholder="输入正文内容，输入 @agent 或 /skill 触发指令；选中文本后点 ✨ AI 编辑召唤 AI 修改。"
      />
    </div>

    <!-- 段落预览 + 内联 Diff 展示区 -->
    <div class="ev-paragraphs">
      <div class="ev-paragraphs-head">
        <span class="ev-para-title">段落预览</span>
        <span class="ev-para-count">{{ paragraphs.length }} 段 · {{ wordCount }} 字</span>
      </div>

      <div class="ev-para-list">
        <div
          v-for="p in paragraphs"
          :key="p.id"
          class="ev-para"
          :data-author="p.author"
        >
          <span class="ev-para-num">{{ p.id }}</span>
          <span class="ev-para-text">{{ p.text }}</span>
        </div>

        <!-- 流式输出中：实时插入的 AI 文本 -->
        <div v-if="isStreaming && streamingText" class="ev-para ev-para--streaming" data-author="ai">
          <span class="ev-para-num">…</span>
          <span class="ev-para-text">
            {{ streamingText }}
            <span class="ev-stream-cursor" aria-hidden="true">▋</span>
          </span>
        </div>

        <!-- 内联 Diff 建议（流式结束后展示，等待接受/拒绝） -->
        <DiffSuggestion
          v-if="currentDiff && !isStreaming"
          :diff="currentDiff"
          @accept="acceptDiff"
          @reject="rejectDiff"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, onMounted, onBeforeUnmount } from "vue"
import { NButton } from "naive-ui"
import DiffSuggestion from "../DiffSuggestion.vue"
import { inlineEditStream } from "@/api/writing"
import type { SSEEvent } from "@/api/writing"
import type { DiffSuggestion as DiffItem } from "@/stores/taskPanel"

// ── Props ──
const props = withDefaults(
  defineProps<{
    /** Novel ID，启用 inline-edit SSE 必需 */
    novelId?: string
    /** 章节号，传给后端 inline-edit 端点 */
    chapterNum?: number
  }>(),
  { novelId: "", chapterNum: 1 },
)

// ── 默认示例内容（演示用，后续接入 chapter content API 后替换） ──
const DEFAULT_CONTENT = [
  "天元历七十二年，青州城外三十里，一处荒废已久的破庙中，少年缓缓睁开了眼睛。",
  "他叫林北，是青州城林家的旁系子弟，资质平庸，修为低下，在家族中几乎毫无存在感。",
  "然而此刻，他的瞳孔深处，却倒映着一缕若有若无的金色火焰——那是上古神凰涅槃时留下的本命真火。",
  "\"既然天不亡我，这一世，我定要踏上这九州之巅。\" 林北握紧了拳头，指节因用力而微微发白。",
  "庙外，风雨欲来。远方的天际线上，一道黑色的裂缝正在缓缓扩散，像是有什么东西正在撕裂苍穹。",
].join("\n\n")

// ── 编辑器内容 ──
const content = ref(DEFAULT_CONTENT)
const textareaRef = ref<HTMLTextAreaElement>()

// ── 段落作者标记（按段落序号，user / ai） ──
const paragraphAuthors = ref<("user" | "ai")[]>([])

interface Paragraph { id: number; text: string; author: "user" | "ai" }

const paragraphs = computed<Paragraph[]>(() => {
  const blocks = content.value.split(/\n\n+/).map(t => t.trim()).filter(Boolean)
  return blocks.map((text, i) => ({
    id: i + 1,
    text,
    author: paragraphAuthors.value[i] || "user",
  }))
})

const wordCount = computed(() => content.value.replace(/\s/g, "").length)

// ── 撤销/重做栈 ──
const undoStack = ref<string[]>([])
const redoStack = ref<string[]>([])
const MAX_UNDO = 50
let lastSnapshot = content.value

function snapshot() {
  if (lastSnapshot === content.value) return
  undoStack.value.push(lastSnapshot)
  if (undoStack.value.length > MAX_UNDO) undoStack.value.shift()
  redoStack.value = []
}

function undoEdit() {
  if (undoStack.value.length === 0) return
  redoStack.value.push(content.value)
  content.value = undoStack.value.pop()!
  lastSnapshot = content.value
}

function redoEdit() {
  if (redoStack.value.length === 0) return
  undoStack.value.push(content.value)
  content.value = redoStack.value.pop()!
  lastSnapshot = content.value
}

function onInput(e: Event) {
  snapshot()
  const val = (e.target as HTMLTextAreaElement).value
  content.value = val
  lastSnapshot = val
  onInputChange(val)
  // 内容变化后清除当前 diff（已过期）
  if (currentDiff.value && currentDiff.value.accepted === null) {
    currentDiff.value = null
    selectedRange.value = null
  }
}

// ── 选中文本检测 ──
interface SelectionRange { start: number; end: number; text: string }
const selectedRange = ref<SelectionRange | null>(null)
const hasSelection = computed(() => {
  const r = selectedRange.value
  return !!r && r.end > r.start && r.text.trim().length > 0
})

function updateSelection() {
  const ta = textareaRef.value
  if (!ta) return
  const start = ta.selectionStart
  const end = ta.selectionEnd
  if (end > start) {
    selectedRange.value = { start, end, text: content.value.slice(start, end) }
  } else {
    selectedRange.value = null
  }
}

// ── 工具栏：包裹选中文本 ──
function wrapSelection(prefix: string, suffix: string) {
  const ta = textareaRef.value
  if (!ta) return
  const start = ta.selectionStart
  const end = ta.selectionEnd
  if (start === end) return
  snapshot()
  const before = content.value.slice(0, start)
  const sel = content.value.slice(start, end)
  const after = content.value.slice(end)
  content.value = before + prefix + sel + suffix + after
  lastSnapshot = content.value
  nextTick(() => {
    ta.focus()
    ta.setSelectionRange(start + prefix.length, end + prefix.length)
  })
}

// ── 自动补全（@agent / /skill，保留原逻辑） ──
const showAutocomplete = ref(false)
const autocompleteIndex = ref("")
const autocompleteRef = ref<HTMLElement>()

interface ACItem { value: string; label: string; desc: string }
const autocompleteItems = ref<ACItem[]>([])

const agents: ACItem[] = [
  { value: "@writer", label: "@writer", desc: "正文生成器 — 生成章节正文" },
  { value: "@reviewer", label: "@reviewer", desc: "审查员 — 六维审查评估" },
  { value: "@voice", label: "@voice", desc: "文风分析师 — 亚文化文风分析" },
  { value: "@beat", label: "@beat", desc: "节拍规划师 — 规划节拍序列" },
]

const skills: ACItem[] = [
  { value: "/write", label: "/write", desc: "开始写作章节" },
  { value: "/review", label: "/review", desc: "审查当前内容" },
  { value: "/foreshadow-check", label: "/foreshadow-check", desc: "检查伏笔状态" },
  { value: "/beat-plan", label: "/beat-plan", desc: "规划节拍序列" },
]

let cursorPos = 0

function onInputChange(val: string) {
  const atPos = val.lastIndexOf("@")
  const slashPos = val.lastIndexOf("/")

  if (atPos >= 0 && atPos > slashPos) {
    const query = val.slice(atPos + 1).toLowerCase()
    const filtered = agents.filter(a => a.label.toLowerCase().includes(query))
    if (filtered.length > 0) {
      autocompleteItems.value = filtered
      autocompleteIndex.value = filtered[0].value
      showAutocomplete.value = true
      cursorPos = atPos
      return
    }
  }

  if (slashPos >= 0 && slashPos > atPos) {
    const query = val.slice(slashPos + 1).toLowerCase()
    const filtered = skills.filter(s => s.label.toLowerCase().includes(query))
    if (filtered.length > 0) {
      autocompleteItems.value = filtered
      autocompleteIndex.value = filtered[0].value
      showAutocomplete.value = true
      cursorPos = slashPos
      return
    }
  }

  showAutocomplete.value = false
}

function selectAutocomplete(item: ACItem) {
  const ta = textareaRef.value
  if (!ta) return
  const before = content.value.slice(0, cursorPos)
  const after = content.value.slice(ta.selectionStart)
  content.value = before + item.value + " " + after
  showAutocomplete.value = false
  nextTick(() => {
    ta.focus()
    const newPos = before.length + item.value.length + 1
    ta.setSelectionRange(newPos, newPos)
  })
}

function onKeydown(e: KeyboardEvent) {
  // Ctrl+Z 撤销 / Ctrl+Y 或 Ctrl+Shift+Z 重做
  if ((e.ctrlKey || e.metaKey) && e.key === 'z' && !e.shiftKey) {
    e.preventDefault()
    undoEdit()
    return
  }
  if ((e.ctrlKey || e.metaKey) && (e.key === 'y' || (e.key === 'z' && e.shiftKey))) {
    e.preventDefault()
    redoEdit()
    return
  }

  if (!showAutocomplete.value) return

  if (e.key === "ArrowDown") {
    e.preventDefault()
    const idx = autocompleteItems.value.findIndex(i => i.value === autocompleteIndex.value)
    const next = (idx + 1) % autocompleteItems.value.length
    autocompleteIndex.value = autocompleteItems.value[next].value
  } else if (e.key === "ArrowUp") {
    e.preventDefault()
    const idx = autocompleteItems.value.findIndex(i => i.value === autocompleteIndex.value)
    const prev = (idx - 1 + autocompleteItems.value.length) % autocompleteItems.value.length
    autocompleteIndex.value = autocompleteItems.value[prev].value
  } else if (e.key === "Enter" || e.key === "Tab") {
    e.preventDefault()
    const item = autocompleteItems.value.find(i => i.value === autocompleteIndex.value)
    if (item) selectAutocomplete(item)
  } else if (e.key === "Escape") {
    showAutocomplete.value = false
  }
}

function onClickOutside(e: MouseEvent) {
  if (autocompleteRef.value && !autocompleteRef.value.contains(e.target as Node)) {
    showAutocomplete.value = false
  }
}

onMounted(() => {
  document.addEventListener("click", onClickOutside)
})
onBeforeUnmount(() => {
  document.removeEventListener("click", onClickOutside)
  // 组件卸载时中止流式
  _abortStream = true
})

// ═══════════════════════════════════════════════════════════════
// 行内 AI 协作编辑 — SSE 流式 diff
// ═══════════════════════════════════════════════════════════════

const showInstructionBar = ref(false)
const instructionText = ref("")
const instructionInputRef = ref<HTMLInputElement>()
const isStreaming = ref(false)
const streamingText = ref("")
const currentDiff = ref<DiffItem | null>(null)
let _abortStream = false

function onAIBtnClick() {
  if (!hasSelection.value) return
  showInstructionBar.value = true
  nextTick(() => instructionInputRef.value?.focus())
}

function cancelInstruction() {
  showInstructionBar.value = false
  instructionText.value = ""
}

async function submitInstruction() {
  const inst = instructionText.value.trim()
  if (!inst || !selectedRange.value || !props.novelId) return

  showInstructionBar.value = false
  instructionText.value = ""
  isStreaming.value = true
  streamingText.value = ""
  currentDiff.value = null
  _abortStream = false

  const sel = selectedRange.value
  const gen = inlineEditStream(props.novelId, props.chapterNum, {
    selected_text: sel.text,
    instruction: inst,
  })

  try {
    for await (const ev of gen) {
      if (_abortStream) break
      handleInlineSSE(ev, sel)
    }
  } catch (err) {
    console.error("[EditorView] inline-edit SSE error:", err)
  } finally {
    // 流式结束：若有文本，转为 pending diff
    if (streamingText.value && !_abortStream) {
      currentDiff.value = {
        id: `diff-${Date.now()}`,
        type: "modify",
        original: sel.text,
        suggestion: streamingText.value.trim(),
        accepted: null,
      }
    }
    isStreaming.value = false
    streamingText.value = ""
  }
}

function handleInlineSSE(ev: SSEEvent, _sel: SelectionRange) {
  let payload: Record<string, any> = {}
  try { payload = ev.data ? JSON.parse(ev.data) : {} } catch { /* ignore */ }

  if (ev.event === "thinking") {
    // 思考阶段：不追加文本
    return
  }
  if (ev.event === "diff_chunk") {
    const chunk: string = payload.content || ""
    if (chunk) streamingText.value += chunk
    return
  }
  if (ev.event === "complete") {
    // 流式完成，finally 中转 diff
    return
  }
  if (ev.event === "error") {
    console.error("[EditorView] inline-edit error:", payload.message || payload.code)
    _abortStream = true
  }
}

function abortStream() {
  _abortStream = true
  isStreaming.value = false
  streamingText.value = ""
}

// ── 接受 / 拒绝 diff ──

function acceptDiff(_id: string) {
  const diff = currentDiff.value
  if (!diff || !selectedRange.value) return

  snapshot()
  const { start, end } = selectedRange.value
  const before = content.value.slice(0, start)
  const after = content.value.slice(end)
  content.value = before + diff.suggestion + after
  lastSnapshot = content.value

  // 标记受影响段落为 AI 作者
  markParagraphsAI(start, start + diff.suggestion.length)

  diff.accepted = true
  currentDiff.value = null
  selectedRange.value = null

  nextTick(() => textareaRef.value?.focus())
}

function rejectDiff(_id: string) {
  if (currentDiff.value) currentDiff.value.accepted = false
  currentDiff.value = null
  selectedRange.value = null
  nextTick(() => textareaRef.value?.focus())
}

/** 标记 [from, to] 字符范围覆盖的段落为 AI 作者 */
function markParagraphsAI(from: number, to: number) {
  const blocks = content.value.split(/\n\n+/)
  let pos = 0
  for (let i = 0; i < blocks.length; i++) {
    const blockStart = pos
    const blockEnd = pos + blocks[i].length
    // 段落区间与 [from, to] 有交集 → 标记为 ai
    if (blockEnd > from && blockStart < to) {
      paragraphAuthors.value[i] = "ai"
    }
    // 跳过 \n\n
    pos = blockEnd + (i < blocks.length - 1 ? 2 : 0)
  }
}
</script>

<style scoped>
.ev-root {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
}

/* ── 工具栏 ── */
.ev-toolbar {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px 8px;
  border-bottom: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-elevated);
}

.ev-toolbar-sep {
  width: 1px;
  height: 16px;
  background: var(--shuxia-border);
  margin: 0 4px;
}

/* ── 指令输入条 ── */
.ev-instruction-bar {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border-bottom: 1px solid var(--shuxia-border);
  background: color-mix(in srgb, var(--shuxia-accent) 6%, var(--shuxia-bg-elevated));
}

.ev-instruction-label {
  font-size: 12px;
  color: var(--shuxia-text-secondary);
  flex-shrink: 0;
}

.ev-instruction-input {
  flex: 1;
  min-width: 0;
  height: 26px;
  padding: 0 8px;
  font-size: 12px;
  border: 1px solid var(--shuxia-border);
  border-radius: 4px;
  background: var(--shuxia-bg-surface);
  color: var(--shuxia-text-primary);
  outline: none;
}

.ev-instruction-input:focus {
  border-color: var(--shuxia-accent);
}

/* ── 编辑器 ── */
.ev-editor-wrap {
  flex: 1;
  position: relative;
  min-height: 0;
}

.ev-textarea {
  width: 100%;
  height: 100%;
  resize: none;
  border: none;
  outline: none;
  padding: 12px 14px;
  font-size: 13px;
  font-family: var(--shuxia-font-mono, "Cascadia Code", "Fira Code", monospace);
  line-height: 1.75;
  color: var(--shuxia-text-primary);
  background: var(--shuxia-bg-surface);
}

.ev-textarea::placeholder {
  color: var(--shuxia-text-muted);
}

/* ── 补全下拉 ── */
.ev-autocomplete {
  position: absolute;
  top: 4px;
  left: 14px;
  right: 14px;
  max-height: 150px;
  overflow-y: auto;
  background: var(--shuxia-bg-elevated);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm, 6px);
  box-shadow: var(--shuxia-shadow-md);
  z-index: 20;
}

.ev-ac-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px;
  cursor: pointer;
  font-size: 12px;
}

.ev-ac-item:hover,
.ev-ac-item--active {
  background: var(--shuxia-accent-soft);
}

.ev-ac-label {
  font-weight: 600;
  color: var(--shuxia-accent);
  font-family: var(--shuxia-font-mono);
  white-space: nowrap;
}

.ev-ac-desc {
  color: var(--shuxia-text-muted);
  font-size: 11px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* ── 段落预览区 ── */
.ev-paragraphs {
  flex-shrink: 0;
  border-top: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-muted);
  display: flex;
  flex-direction: column;
  max-height: 45%;
}

.ev-paragraphs-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px 12px;
  border-bottom: 1px solid var(--shuxia-divider);
  font-size: 11px;
  color: var(--shuxia-text-muted);
}

.ev-para-title {
  font-weight: 600;
}

.ev-para-count {
  font-family: var(--shuxia-font-mono);
}

.ev-para-list {
  flex: 1;
  overflow-y: auto;
  padding: 6px 12px;
}

.ev-para {
  display: flex;
  gap: 8px;
  padding: 4px 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--shuxia-text-secondary);
  position: relative;
}

.ev-para + .ev-para {
  border-top: 1px solid var(--shuxia-divider);
}

.ev-para-num {
  flex-shrink: 0;
  width: 22px;
  text-align: right;
  color: var(--shuxia-text-muted);
  font-weight: 500;
}

.ev-para-text {
  flex: 1;
  min-width: 0;
  white-space: pre-wrap;
  word-break: break-word;
}

/* ── 段落作者标记（CSS 伪元素） ── */
.ev-para[data-author="ai"]::before {
  content: "🤖 AI";
  position: absolute;
  left: -2px;
  top: 4px;
  font-size: 9px;
  font-weight: 600;
  padding: 0 4px;
  border-radius: 2px;
  background: color-mix(in srgb, var(--shuxia-accent) 18%, transparent);
  color: var(--shuxia-accent);
  transform: translateX(-100%);
  white-space: nowrap;
}

.ev-para[data-author="ai"] .ev-para-text {
  color: var(--shuxia-text-primary);
}

/* 流式段落：高亮背景 */
.ev-para--streaming {
  background: color-mix(in srgb, var(--shuxia-accent) 6%, transparent);
  border-radius: 4px;
  padding: 4px 6px;
}

.ev-stream-cursor {
  display: inline-block;
  margin-left: 1px;
  color: var(--shuxia-accent);
  font-weight: 700;
  animation: ev-blink 1s steps(2, start) infinite;
}

@keyframes ev-blink {
  to { visibility: hidden; }
}
</style>
