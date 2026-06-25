/** Agent CRUD API — 对接 backend/interfaces/api/v1/agents.py */
import api from './client'

// ── 请求模型 ──

export interface AgentCreateRequest {
  name: string
  persona: string
  context_config: Record<string, unknown>
  default_model: string
  skill_ids: string[]
  tool_names: string[]
  rule_ids: string[]
}

// ── 响应模型 ──

export interface AgentResponse {
  id: string
  name: string
  persona: string
  context_config: Record<string, unknown>
  default_model: string
  is_system: boolean
  skill_ids: string[]
  tool_names: string[]
  rule_ids: string[]
  created_at: string
  updated_at: string
}

export interface AgentTestResult {
  agent_id: string
  agent_name: string
  instruction: string
  response: string
}

// ── API 函数 ──

/** 获取 Agent 列表 */
export function getAgents() {
  return api.get<AgentResponse[]>('/v1/settings/agents')
}

/** 创建 Agent */
export function createAgent(data: AgentCreateRequest) {
  return api.post<AgentResponse>('/v1/settings/agents', data)
}

/** 更新 Agent */
export function updateAgent(id: string, data: Partial<AgentCreateRequest>) {
  return api.put<AgentResponse>(`/v1/settings/agents/${id}`, data)
}

/** 删除 Agent */
export function deleteAgent(id: string) {
  return api.delete<{ success: boolean }>(`/v1/settings/agents/${id}`)
}

/** 测试运行 Agent（调真实 LLM） */
export function testAgent(agentId: string, instruction?: string) {
  return api.post<AgentTestResult>(`/v1/settings/agents/${agentId}/test`, {
    instruction: instruction || undefined,
  })
}
