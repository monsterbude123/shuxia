/**
 * 模型路由器 — 根据 Agent 配置和用户上下文动态选择 LLM 模型
 *
 * 优先级（从高到低）：
 *  1. Agent 配置的 model（显式指定）
 *  2. Chat 手动选择的 model（用户切换）
 *  3. TopBar 全局默认 model（全局设置）
 *  4. 降级模型（所有模型不可用时的 fallback）
 *
 * ponytail: 当前使用预设模型列表，后续按需接入后端 /api/settings/models | 触发条件: 需要动态模型列表时 | 添加日期: 2026-06-24
 */

import { ref, computed } from "vue"
import api from "@/api/client"

// ── Types ──

export interface ModelInfo {
  id: string
  name: string
  provider: string
  /** 最大上下文长度 (tokens) */
  maxTokens: number
  /** 是否可用 */
  available: boolean
  /** 优先级：数值越小优先级越高 */
  priority: number
}

export interface ModelRouteResult {
  modelId: string
  /** 模型来源 */
  source: "agent" | "chat_manual" | "global_default" | "fallback"
  /** 原始请求的模型 */
  requestedId: string | null
  /** 是否发生了降级 */
  downgraded: boolean
}

// ── Fallback models (后端不可用时使用) ──

const FALLBACK_MODELS: ModelInfo[] = [
  { id: "deepseek-v3", name: "DeepSeek V3", provider: "DeepSeek", maxTokens: 128_000, available: true, priority: 0 },
  { id: "qwen-max", name: "Qwen Max", provider: "Alibaba", maxTokens: 131_072, available: true, priority: 0 },
  { id: "glm-4-plus", name: "GLM-4 Plus", provider: "Zhipu", maxTokens: 128_000, available: true, priority: 0 },
  { id: "gpt-4o", name: "GPT-4o", provider: "OpenAI", maxTokens: 128_000, available: true, priority: 1 },
  { id: "claude-3.5-sonnet", name: "Claude 3.5 Sonnet", provider: "Anthropic", maxTokens: 200_000, available: true, priority: 1 },
  { id: "local-llm", name: "本地模型", provider: "Local", maxTokens: 8_192, available: true, priority: 2 },
]

// ── API response type ──

interface ServerModelInfo {
  id: string
  name: string
  provider: string
  has_api_key: boolean
  base_url: string
  is_default: boolean
}

// ── Global state ──

const availableModels = ref<ModelInfo[]>(FALLBACK_MODELS)

const globalDefaultModelId = ref<string>("deepseek-v3")

/** 用户在 Chat 中手动切换的模型 */
const chatManualModelId = ref<string | null>(null)

/** 模型降级通知列表 */
const downgradeNotifications = ref<Array<{ from: string; to: string; ts: number }>>([])

// ── Composable ──

export function useModelRouter() {
  /** 根据 Agent 配置路由到具体模型 */
  function routeModel(agentModelId?: string | null): ModelRouteResult {
    const requestedId = agentModelId ?? chatManualModelId.value ?? globalDefaultModelId.value

    // 检查请求的模型是否可用
    const requested = availableModels.value.find(m => m.id === requestedId && m.available)
    if (requested) {
      const source = agentModelId ? "agent" : chatManualModelId.value ? "chat_manual" : "global_default"
      return { modelId: requestedId, source, requestedId, downgraded: false }
    }

    // 降级：选择最高优先级的可用模型
    const sorted = [...availableModels.value]
      .filter(m => m.available)
      .sort((a, b) => a.priority - b.priority)

    if (sorted.length === 0) {
      return { modelId: "local-llm", source: "fallback", requestedId, downgraded: true }
    }

    const fallback = sorted[0]
    downgradeNotifications.value.push({
      from: requestedId,
      to: fallback.id,
      ts: Date.now(),
    })

    return {
      modelId: fallback.id,
      source: "fallback",
      requestedId,
      downgraded: true,
    }
  }

  /** 获取模型选项列表（用于下拉选择器） */
  const modelOptions = computed(() =>
    availableModels.value.map(m => ({
      label: `${m.name} (${m.provider})`,
      value: m.id,
      disabled: !m.available,
    })),
  )

  /** 设置用户在 Chat 中手动选择的模型 */
  function setChatModel(modelId: string | null) {
    chatManualModelId.value = modelId
  }

  /** 设置全局默认模型 */
  function setGlobalDefault(modelId: string) {
    globalDefaultModelId.value = modelId
  }

  /** 设置模型可用性 */
  function setModelAvailability(modelId: string, available: boolean) {
    const m = availableModels.value.find(x => x.id === modelId)
    if (m) m.available = available
  }

  /** 获取当前活跃的模型 ID（不考虑 Agent 配置） */
  const effectiveModelId = computed(() => routeModel().modelId)

  /** 从后端加载模型配置，失败时保留 fallback */
  async function loadModelsFromServer() {
    try {
      const res = await api.get<ServerModelInfo[]>('/v1/settings/models')
      const serverModels: ModelInfo[] = res.data.map((m) => ({
        id: m.id,
        name: m.name,
        provider: m.provider,
        maxTokens: 128_000,
        available: m.has_api_key,
        priority: m.is_default ? 0 : 1,
      }))
      if (serverModels.length > 0) {
        availableModels.value = serverModels
        const defaultModel = serverModels.find((m) => m.priority === 0)
        if (defaultModel) globalDefaultModelId.value = defaultModel.id
      }
    } catch {
      // 后端不可用时保留 FALLBACK_MODELS
    }
  }

  /** 清除过期的降级通知（超过 30s） */
  function cleanNotifications() {
    const now = Date.now()
    downgradeNotifications.value = downgradeNotifications.value.filter(n => now - n.ts < 30_000)
  }

  return {
    // state
    availableModels,
    globalDefaultModelId,
    chatManualModelId,
    downgradeNotifications,

    // computed
    modelOptions,
    effectiveModelId,

    // methods
    routeModel,
    setChatModel,
    setGlobalDefault,
    setModelAvailability,
    cleanNotifications,
    loadModelsFromServer,
  }
}
