/** Agent Builder 状态管理 — 对接 /api/v1/settings/agents */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  getAgents,
  createAgent as apiCreateAgent,
  updateAgent as apiUpdateAgent,
  deleteAgent as apiDeleteAgent,
  testAgent as apiTestAgent,
} from '@/api/agents'
import type { AgentResponse, AgentCreateRequest } from '@/api/agents'

// ── 类型 ──

/** 前端展示用 Agent（API AgentResponse 超集） */
export interface Agent {
  id: string
  name: string
  persona: string
  contextConfig: Record<string, unknown>
  defaultModel: string
  isSystem: boolean
  // ponytail: 以下字段未在 API 中，由 context_config 承载 | 触发条件: 后端 Agent 模型增加 type/icon/description 字段后对齐
  type: string           // 从 context_config.type 读取
  icon: string           // 从 context_config.icon 读取
  description: string    // 从 context_config.description 读取
  skillIds: string[]
  toolNames: string[]
  ruleIds: string[]
  createdAt: string
  updatedAt: string
}

export interface AgentTestResult {
  agentId: string
  agentName: string
  instruction: string
  response: string
}

// ── 映射工具 ──

function fromApiResponse(r: AgentResponse): Agent {
  return {
    id: r.id,
    name: r.name,
    persona: r.persona,
    contextConfig: r.context_config,
    defaultModel: r.default_model,
    isSystem: r.is_system,
    type: (r.context_config?.type as string) || 'reviewer',
    icon: (r.context_config?.icon as string) || 'robot',
    description: (r.context_config?.description as string) || r.persona,
    skillIds: r.skill_ids || [],
    toolNames: r.tool_names || [],
    ruleIds: r.rule_ids || [],
    createdAt: r.created_at,
    updatedAt: r.updated_at,
  }
}

// ── Store ──

export const useAgentStore = defineStore('agent', () => {
  const agents = ref<Agent[]>([])
  const activeAgentId = ref<string | null>(null)
  const loading = ref(false)
  const testing = ref(false)
  const lastTestResult = ref<AgentTestResult | null>(null)

  const activeAgent = computed(() =>
    agents.value.find(a => a.id === activeAgentId.value) || null,
  )

  const systemAgents = computed(() => agents.value.filter(a => a.isSystem))
  const customAgents = computed(() => agents.value.filter(a => !a.isSystem))

  // ── Actions ──

  async function fetchAgents() {
    loading.value = true
    try {
      const res = await getAgents()
      agents.value = res.data.map(fromApiResponse)
    } finally {
      loading.value = false
    }
  }

  async function createAgent(params: {
    name: string
    persona: string
    contextConfig?: Record<string, unknown>
    defaultModel?: string
    skillIds?: string[]
    toolNames?: string[]
    ruleIds?: string[]
  }): Promise<Agent | null> {
    try {
      const res = await apiCreateAgent({
        name: params.name,
        persona: params.persona,
        context_config: params.contextConfig || {},
        default_model: params.defaultModel || 'default',
        skill_ids: params.skillIds || [],
        tool_names: params.toolNames || [],
        rule_ids: params.ruleIds || [],
      })
      const agent = fromApiResponse(res.data)
      agents.value.push(agent)
      return agent
    } catch {
      return null
    }
  }

  async function updateAgent(
    id: string,
    params: Partial<{
      name: string
      persona: string
      contextConfig: Record<string, unknown>
      defaultModel: string
      skillIds: string[]
      toolNames: string[]
      ruleIds: string[]
    }>,
  ): Promise<Agent | null> {
    try {
      const payload: Partial<AgentCreateRequest> = {}
      if (params.name !== undefined) payload.name = params.name
      if (params.persona !== undefined) payload.persona = params.persona
      if (params.contextConfig !== undefined) payload.context_config = params.contextConfig
      if (params.defaultModel !== undefined) payload.default_model = params.defaultModel
      if (params.skillIds !== undefined) payload.skill_ids = params.skillIds
      if (params.toolNames !== undefined) payload.tool_names = params.toolNames
      if (params.ruleIds !== undefined) payload.rule_ids = params.ruleIds

      const res = await apiUpdateAgent(id, payload)
      const updated = fromApiResponse(res.data)
      const idx = agents.value.findIndex(a => a.id === id)
      if (idx !== -1) agents.value[idx] = updated
      return updated
    } catch {
      return null
    }
  }

  async function deleteAgent(id: string): Promise<boolean> {
    try {
      await apiDeleteAgent(id)
      agents.value = agents.value.filter(a => a.id !== id)
      if (activeAgentId.value === id) activeAgentId.value = null
      return true
    } catch {
      return false
    }
  }

  async function testAgent(id: string, instruction: string): Promise<AgentTestResult> {
    testing.value = true
    try {
      const res = await apiTestAgent(id, instruction)
      const result: AgentTestResult = {
        agentId: res.data.agent_id,
        agentName: res.data.agent_name,
        instruction: res.data.instruction,
        response: res.data.response,
      }
      lastTestResult.value = result
      return result
    } finally {
      testing.value = false
    }
  }

  function setActiveAgent(id: string | null) {
    activeAgentId.value = id
  }

  return {
    agents,
    activeAgentId,
    loading,
    testing,
    lastTestResult,
    activeAgent,
    systemAgents,
    customAgents,
    fetchAgents,
    createAgent,
    updateAgent,
    deleteAgent,
    testAgent,
    setActiveAgent,
  }
})
