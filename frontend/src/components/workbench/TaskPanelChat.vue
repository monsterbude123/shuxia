<template>
  <div class="tpc-root">
    <!-- 消息列表 -->
    <div class="tpc-messages" ref="messagesRef">
      <div v-if="messages.length === 0" class="tpc-empty">
        <n-text depth="3" style="font-size:12px">💡 输入 @agent 或 /skill 开始对话</n-text>
      </div>

      <div
        v-for="msg in messages"
        :key="msg.id"
        class="tpc-msg"
        :class="'tpc-msg--' + msg.type"
      >
        <!-- 用户消息 -->
        <template v-if="msg.type === 'user'">
          <div class="tpc-msg-bubble tpc-msg-bubble--user">
            <div class="tpc-msg-text">{{ msg.content }}</div>
            <div class="tpc-msg-time">{{ msg.time }}</div>
          </div>
        </template>

        <!-- AI 消息 -->
        <template v-else-if="msg.type === 'ai'">
          <div class="tpc-msg-meta">
            <span class="tpc-msg-agent">{{ msg.agent }}</span>
            <span v-if="msg.skill" class="tpc-msg-skill">/{{ msg.skill }}</span>
          </div>
          <div class="tpc-msg-bubble tpc-msg-bubble--ai">
            <div class="tpc-msg-text">{{ msg.content }}</div>
            <div class="tpc-msg-time">{{ msg.time }}</div>
          </div>
        </template>

        <!-- 工具调用卡片 -->
        <template v-else-if="msg.type === 'tool_chain'">
          <div class="tpc-tool-chain-group">
            <div class="tpc-tool-chain-meta">
              <span class="tpc-tool-icon">🔧</span>
              <span class="tpc-tool-agent">{{ msg.agent }}</span>
              <span class="tpc-tool-status">执行中...</span>
            </div>
            <ToolCard
              v-for="tc in msg.toolCalls"
              :key="tc.id"
              :tool-call="tc"
              :collapsed="true"
            />
          </div>
        </template>

        <!-- Diff 建议卡片 -->
        <template v-else-if="msg.type === 'diff_card'">
          <div class="tpc-diff-card">
            <div class="tpc-diff-title">{{ msg.title }}</div>
            <div class="tpc-diff-lines">
              <div
                v-for="(line, i) in msg.lines"
                :key="i"
                class="tpc-diff-line"
                :class="'tpc-diff-line--' + line.type"
              >
                <span class="tpc-diff-prefix">{{ line.type === 'add' ? '+' : line.type === 'del' ? '-' : '~' }}</span>
                <span class="tpc-diff-content">{{ line.text }}</span>
              </div>
            </div>
            <div class="tpc-diff-actions">
              <n-button size="tiny" type="success" ghost @click="$emit('diff-accept', msg.id)">接受</n-button>
              <n-button size="tiny" type="error" ghost @click="$emit('diff-reject', msg.id)">拒绝</n-button>
              <n-button size="tiny" ghost @click="$emit('diff-ask', msg.id)">追问</n-button>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="tpc-input-area">
      <!-- @agent / /skill 补全下拉 -->
      <div v-if="showAutocomplete" class="tpc-autocomplete" ref="autocompleteRef">
        <div
          v-for="item in autocompleteItems"
          :key="item.value"
          class="tpc-ac-item"
          :class="{ 'tpc-ac-item--active': autocompleteIndex === item.value }"
          @click="selectAutocomplete(item)"
          @mouseenter="autocompleteIndex = item.value"
        >
          <span class="tpc-ac-label">{{ item.label }}</span>
          <span class="tpc-ac-desc">{{ item.desc }}</span>
        </div>
      </div>

      <div class="tpc-input-row">
        <n-input
          ref="inputRef"
          v-model:value="inputText"
          type="textarea"
          :autosize="{ minRows: 1, maxRows: 4 }"
          placeholder="输入消息，@agent 或 /skill ..."
          size="small"
          @keydown="onInputKeydown"
          @update:value="onInputChange"
        />
        <n-button
          size="small"
          type="primary"
          :disabled="!inputText.trim()"
          @click="sendMessage"
        >
          发送
        </n-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted } from "vue"
import { NButton, NInput, NText } from "naive-ui"
import ToolCard, { type ToolCall } from "./ToolCard.vue"
import { testAgent, getAgents } from "@/api/agents"
import { listSkills } from "@/api/skills"
import type { AgentResponse } from "@/api/agents"
import type { Skill } from "@/api/skills"

// ponytail: testAgent 作为 chat 通道 | 触发条件: 实现专用 task/chat SSE 端点后可替换
const DEFAULT_AGENT_ID = "agent-default"

// --- Types ---
export interface ChatMessage {
  id: string
  type: "user" | "ai" | "tool_chain" | "diff_card"
  content?: string
  time?: string
  agent?: string
  skill?: string
  tools?: string[]
  toolCalls?: ToolCall[]
  title?: string
  lines?: { type: "add" | "del" | "mod"; text: string }[]
}

// --- Data ---
let _msgId = 0
function msgId(): string { return "msg-" + (++_msgId) }

function now(): string {
  const d = new Date()
  return d.getHours().toString().padStart(2, "0") + ":" + d.getMinutes().toString().padStart(2, "0")
}

const messages = ref<ChatMessage[]>([])

// --- Input ---
const inputText = ref("")
const inputRef = ref<InstanceType<typeof NInput>>()

// --- Autocomplete ---
const showAutocomplete = ref(false)
const autocompleteIndex = ref("")
const autocompleteRef = ref<HTMLElement>()

interface ACItem { value: string; label: string; desc: string }

const autocompleteItems = ref<ACItem[]>([])
const agentItems = ref<ACItem[]>([])
const skillItems = ref<ACItem[]>([])
const autoLoaded = ref(false)

function mapAgentToAC(a: AgentResponse): ACItem {
  return {
    value: `@${a.name.replace(/\s+/g, "-").toLowerCase()}`,
    label: `@${a.name}`,
    desc: a.persona || a.name,
  }
}

function mapSkillToAC(s: Skill): ACItem {
  return {
    value: `/${s.name.replace(/\s+/g, "-").toLowerCase()}`,
    label: `/${s.name}`,
    desc: s.description || s.name,
  }
}

async function loadAutocompleteData() {
  if (autoLoaded.value) return
  autoLoaded.value = true
  try {
    const [agentsRes, skillsRes] = await Promise.all([
      getAgents(),
      listSkills(),
    ])
    agentItems.value = agentsRes.data.map(mapAgentToAC)
    skillItems.value = skillsRes.data.skills.map(mapSkillToAC)
  } catch {
    // 加载失败时静默，autocomplete 不可用但不阻断聊天
  }
}

function onInputChange(val: string) {
  const cursorPos = val.lastIndexOf("@")
  const slashPos = val.lastIndexOf("/")

  if (cursorPos >= 0 && cursorPos > slashPos) {
    const query = val.slice(cursorPos + 1).toLowerCase()
    const filtered = agentItems.value.filter(a => a.label.toLowerCase().includes(query))
    if (filtered.length > 0) {
      autocompleteItems.value = filtered
      autocompleteIndex.value = filtered[0].value
      showAutocomplete.value = true
      return
    }
  }

  if (slashPos >= 0 && slashPos > cursorPos) {
    const query = val.slice(slashPos + 1).toLowerCase()
    const filtered = skillItems.value.filter(s => s.label.toLowerCase().includes(query))
    if (filtered.length > 0) {
      autocompleteItems.value = filtered
      autocompleteIndex.value = filtered[0].value
      showAutocomplete.value = true
      return
    }
  }

  showAutocomplete.value = false
}

function selectAutocomplete(item: ACItem) {
  const prefix = item.value.startsWith("@") ? "@" : "/"
  const lastPos = inputText.value.lastIndexOf(prefix)
  if (lastPos >= 0) {
    inputText.value = inputText.value.slice(0, lastPos) + item.value + " "
  }
  showAutocomplete.value = false
  nextTick(() => inputRef.value?.focus())
}

function onInputKeydown(e: KeyboardEvent) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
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

// --- Send message ---
const emit = defineEmits<{
  (e: "diff-accept", id: string): void
  (e: "diff-reject", id: string): void
  (e: "diff-ask", id: string): void
}>()

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text) return
  messages.value.push({
    id: msgId(), type: "user", content: text, time: now(),
  })
  inputText.value = ""
  showAutocomplete.value = false
  scrollToBottom()

  // 调用真实 API
  try {
    const res = await testAgent(DEFAULT_AGENT_ID, text)
    messages.value.push({
      id: msgId(),
      type: "ai",
      agent: res.data.agent_name || "AI 助手",
      content: res.data.response,
      time: now(),
    })
  } catch {
    messages.value.push({
      id: msgId(),
      type: "ai",
      agent: "⚠️ 系统",
      content: "AI 请求失败，请检查后端连接或 Agent 配置。",
      time: now(),
    })
  }
  scrollToBottom()
}

// --- Scroll ---
const messagesRef = ref<HTMLElement>()

function scrollToBottom() {
  nextTick(() => {
    const el = messagesRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

// Click outside to close autocomplete
function onClickOutside(e: MouseEvent) {
  if (autocompleteRef.value && !autocompleteRef.value.contains(e.target as Node)) {
    showAutocomplete.value = false
  }
}

onMounted(() => {
  scrollToBottom()
  document.addEventListener("click", onClickOutside)
  loadAutocompleteData()
})

// Cleanup handled by Vue
</script>

<style scoped>
.tpc-root {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
}

/* ── 消息列表 ── */
.tpc-messages {
  flex: 1;
  overflow-y: auto;
  padding: 8px 10px;
  min-height: 0;
}
.tpc-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  padding: 20px;
}

/* ── 单条消息 ── */
.tpc-msg {
  margin-bottom: 10px;
}
.tpc-msg--user {
  display: flex;
  justify-content: flex-end;
}
.tpc-msg--ai {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

/* ── 消息气泡 ── */
.tpc-msg-bubble {
  max-width: 82%;
  padding: 7px 10px;
  border-radius: var(--shuxia-radius-sm);
  font-size: 12px;
  line-height: 1.55;
}
.tpc-msg-bubble--user {
  background: var(--shuxia-accent);
  color: var(--shuxia-text-inverse);
}
.tpc-msg-bubble--ai {
  background: var(--shuxia-bg-elevated);
  color: var(--shuxia-text-primary);
  border: 1px solid var(--shuxia-border);
}
.tpc-msg-text {
  white-space: pre-wrap;
  word-break: break-word;
}
.tpc-msg-time {
  font-size: 10px;
  color: var(--shuxia-text-muted);
  margin-top: 4px;
  text-align: right;
}

/* ── AI 消息元信息 ── */
.tpc-msg-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 3px;
  padding-left: 2px;
}
.tpc-msg-agent {
  font-size: 11px;
  font-weight: 600;
  color: var(--shuxia-accent);
}
.tpc-msg-skill {
  font-size: 10px;
  color: var(--shuxia-warning);
  font-family: var(--shuxia-font-mono);
}

/* ── 工具调用卡片组 ── */
.tpc-tool-chain-group {
  max-width: 90%;
}
.tpc-tool-chain-meta {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 3px 6px;
  font-size: 11px;
  color: var(--shuxia-text-secondary);
}
.tpc-tool-icon { font-size: 12px; }
.tpc-tool-agent { font-weight: 600; color: var(--shuxia-warning); }
.tpc-tool-status { color: var(--shuxia-text-muted); font-style: italic; }

/* ── Diff 建议卡片 ── */
.tpc-diff-card {
  max-width: 90%;
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-md);
  overflow: hidden;
  background: var(--shuxia-bg-elevated);
}
.tpc-diff-title {
  padding: 6px 10px;
  font-size: 11px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
  border-bottom: 1px solid var(--shuxia-divider);
  background: var(--shuxia-bg-muted);
}
.tpc-diff-lines {
  padding: 4px 0;
}
.tpc-diff-line {
  display: flex;
  padding: 2px 10px;
  font-size: 11px;
  font-family: var(--shuxia-font-mono);
  line-height: 1.5;
}
.tpc-diff-line--add {
  background: var(--shuxia-success-soft);
  color: var(--shuxia-success);
}
.tpc-diff-line--del {
  background: var(--shuxia-error-soft);
  color: var(--shuxia-error);
}
.tpc-diff-line--mod {
  background: var(--shuxia-warning-soft);
  color: var(--shuxia-warning);
}
.tpc-diff-prefix {
  width: 16px;
  flex-shrink: 0;
  font-weight: 700;
}
.tpc-diff-content {
  flex: 1;
  min-width: 0;
  word-break: break-all;
}
.tpc-diff-actions {
  display: flex;
  gap: 6px;
  padding: 6px 10px;
  border-top: 1px solid var(--shuxia-divider);
}

/* ── 输入区域 ── */
.tpc-input-area {
  position: relative;
  flex-shrink: 0;
  border-top: 1px solid var(--shuxia-border);
  padding: 6px 8px;
  background: var(--shuxia-bg-surface);
}
.tpc-input-row {
  display: flex;
  gap: 6px;
  align-items: flex-end;
}
.tpc-input-row :deep(.n-input) {
  flex: 1;
}
.tpc-input-row :deep(.n-input textarea) {
  font-size: 12px;
}

/* ── 自动补全 ── */
.tpc-autocomplete {
  position: absolute;
  bottom: 100%;
  left: 8px;
  right: 8px;
  max-height: 160px;
  overflow-y: auto;
  background: var(--shuxia-bg-elevated);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm);
  box-shadow: var(--shuxia-shadow-md);
  z-index: 20;
  margin-bottom: 2px;
}
.tpc-ac-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px;
  cursor: pointer;
  font-size: 12px;
}
.tpc-ac-item:hover,
.tpc-ac-item--active {
  background: var(--shuxia-accent-soft);
}
.tpc-ac-label {
  font-weight: 600;
  color: var(--shuxia-accent);
  font-family: var(--shuxia-font-mono);
  white-space: nowrap;
}
.tpc-ac-desc {
  color: var(--shuxia-text-muted);
  font-size: 11px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
