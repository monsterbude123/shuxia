import { defineStore } from "pinia"
import { ref, computed } from "vue"
import { planTask } from "@/api/writing"
import { testAgent as apiTestAgent } from "@/api/agents"

// ============================================================
// Types
// ============================================================

export interface ChatMessage {
  id: string
  role: "user" | "ai" | "system"
  content: string
  agentId?: string
  skillId?: string
  toolCalls?: string[]
  diffs?: DiffSuggestion[]
  timestamp: number
}

export interface DiffSuggestion {
  id: string
  type: "add" | "remove" | "modify"
  original?: string
  suggestion: string
  accepted: boolean | null // null=未处理
}

export interface BuilderTask {
  id: string
  label: string
  instruction: string
  status: "pending" | "running" | "done" | "error"
}

export type ChatStatus = "idle" | "sending" | "streaming" | "waiting_review" | "done"
export type BuilderStatus = "draft" | "running" | "paused" | "completed" | "failed"

// ============================================================
// Helpers
// ============================================================

let _msgSeq = 0
function nextMsgId(): string {
  return "msg-" + ++_msgSeq
}

let _taskSeq = 0
function nextTaskId(): string {
  return "btask-" + ++_taskSeq
}

function nowTs(): number {
  return Date.now()
}

// ============================================================
// Store
// ============================================================

export const useTaskPanelStore = defineStore("taskPanel", () => {
  // ---- 通用 ----
  const mode = ref<"chat" | "builder">("chat")
  const visible = ref(true)
  const height = ref(240)
  const novelId = ref<string>("")

  // ---- Chat 模式 ----
  const chatStatus = ref<ChatStatus>("idle")
  const messages = ref<ChatMessage[]>([])
  const pendingDiffs = ref<DiffSuggestion[]>([])
  const inputValue = ref("")

  // ---- Builder 模式 ----
  const builderStatus = ref<BuilderStatus>("draft")
  const tasks = ref<BuilderTask[]>([])
  const activeTaskId = ref<string | null>(null)

  // ---- Computed ----
  const completedCount = computed(() => tasks.value.filter((t) => t.status === "done").length)
  const isRunning = computed(() => tasks.value.some((t) => t.status === "running"))

  // ============================================================
  // Chat Actions
  // ============================================================

  // ponytail: 当前用 testAgent 作为 chat 通道 | 触发条件: 实现专用 task/chat SSE 端点后可替换为 streamChat
  const DEFAULT_CHAT_AGENT_ID = "agent-default"

  async function sendMessage(text: string, agentId?: string) {
    if (!text.trim()) return

    const targetAgentId = agentId || DEFAULT_CHAT_AGENT_ID
    chatStatus.value = "sending"

    // 1. 添加用户消息
    messages.value.push({
      id: nextMsgId(),
      role: "user",
      content: text,
      timestamp: nowTs(),
    })

    // 2. 调用真实 API
    try {
      chatStatus.value = "streaming"
      const res = await apiTestAgent(targetAgentId, text)
      const aiMsg: ChatMessage = {
        id: nextMsgId(),
        role: "ai",
        content: res.data.response,
        agentId: res.data.agent_id,
        toolCalls: [],
        timestamp: nowTs(),
      }
      messages.value.push(aiMsg)
      chatStatus.value = "done"
    } catch {
      chatStatus.value = "idle"
      messages.value.push({
        id: nextMsgId(),
        role: "system",
        content: "⚠️ AI 请求失败，请检查后端连接或 Agent 配置。",
        timestamp: nowTs(),
      })
    }
  }

  function acceptDiff(diffId: string) {
    const diff = pendingDiffs.value.find((d) => d.id === diffId)
    if (diff) {
      diff.accepted = true
      pendingDiffs.value = pendingDiffs.value.filter((d) => d.id !== diffId)
    }
    if (pendingDiffs.value.length === 0 && chatStatus.value === "waiting_review") {
      chatStatus.value = "done"
    }
  }

  function rejectDiff(diffId: string) {
    const diff = pendingDiffs.value.find((d) => d.id === diffId)
    if (diff) {
      diff.accepted = false
      pendingDiffs.value = pendingDiffs.value.filter((d) => d.id !== diffId)
    }
    if (pendingDiffs.value.length === 0 && chatStatus.value === "waiting_review") {
      chatStatus.value = "done"
    }
  }

  // ============================================================
  // Builder Actions
  // ============================================================

  function setNovelId(id: string) {
    novelId.value = id
  }

  function addBuilderTask(label: string, instruction: string) {
    const task: BuilderTask = {
      id: nextTaskId(),
      label,
      instruction,
      status: "pending",
    }
    tasks.value.push(task)
    if (builderStatus.value === "completed" || builderStatus.value === "failed") {
      builderStatus.value = "draft"
    }
  }

  // ponytail: planTask 做任务规划，runTaskBuilder SSE 流式执行待集成 | 触发条件: runAllTasks 中接入 runTaskBuilder 的 AsyncGenerator 更新 task 状态
  async function runAllTasks() {
    if (tasks.value.length === 0) return
    if (!novelId.value) {
      console.warn("[taskPanel] runAllTasks: novelId 未设置，跳过 Builder 执行")
      return
    }

    builderStatus.value = "running"

    // 对每个 pending task 调用 planTask 拆解
    for (const t of tasks.value.filter(x => x.status === "pending")) {
      t.status = "running"
      try {
        const res = await planTask(novelId.value, t.instruction)
        // 后端返回任务规划，暂不修改本地 task 列表
        void res
      } catch {
        t.status = "error"
      }
    }

    // ponytail: SSE 流式执行集成点 — 此处应遍历 runTaskBuilder() 的 AsyncGenerator 事件更新 task status
    // 触发条件: 前端 SSE 消费层就绪后替换此标记块 | 添加日期: 2026-06-25
    // 示例: for await (const ev of runTaskBuilder(novelId.value, tasksPayload)) { ... }
    const remaining = tasks.value.filter(t => t.status === "running")
    if (remaining.length === 0) {
      if (tasks.value.every(t => t.status === "done")) {
        builderStatus.value = "completed"
      } else if (tasks.value.some(t => t.status === "error")) {
        builderStatus.value = "failed"
      }
      return
    }

    // 无 SSE 消费层时，标记剩余 running 任务为 done（占位）
    for (const t of remaining) {
      t.status = "done"
    }
    builderStatus.value = "completed"
  }

  function pauseAll() {
    for (const t of tasks.value) {
      if (t.status === "running") {
        t.status = "pending"
      }
    }
    builderStatus.value = "paused"
    activeTaskId.value = null
  }

  function retryTask(taskId: string) {
    const task = tasks.value.find((t) => t.id === taskId)
    if (!task || task.status !== "error") return
    task.status = "running"
    activeTaskId.value = taskId

    if (builderStatus.value === "failed") {
      builderStatus.value = "running"
    }

    if (!novelId.value) {
      task.status = "error"
      return
    }

    planTask(novelId.value, task.instruction)
      .then(() => {
        task.status = "done"
        activeTaskId.value = null
        if (tasks.value.every((x) => x.status === "done")) {
          builderStatus.value = "completed"
        }
      })
      .catch(() => {
        task.status = "error"
        activeTaskId.value = null
      })
  }

  return {
    // 通用
    mode,
    visible,
    height,
    novelId,
    // Chat
    chatStatus,
    messages,
    pendingDiffs,
    inputValue,
    // Builder
    builderStatus,
    tasks,
    activeTaskId,
    completedCount,
    isRunning,
    // Actions
    sendMessage,
    acceptDiff,
    rejectDiff,
    addBuilderTask,
    setNovelId,
    runAllTasks,
    pauseAll,
    retryTask,
  }
})
