// ── Agent 类型定义 ──

/** Agent 基础配置 */
export interface AgentConfig {
  id?: string
  name: string
  persona: string
  skills: string[]
  tools: string[]
  rules: string[]
  contextConfig: {
    relatedScope: string[]
    characterFilter: string
    foreshadowScope: string[]
    maxTokens: number
  }
  defaultModel: string
}

// ── v0.3 多 Agent 协作类型（预留） ──

/** Agent 调用 Agent 的协作定义 */
export interface AgentCallAgent {
  caller: string       // Agent ID
  callee: string       // Agent ID
  trigger: 'manual' | 'condition' | 'always'
  condition?: string   // e.g. "result.confidence < 0.7"
  timeout: number      // seconds
}

/** Agent 上的协作配置 */
export interface AgentCollaborationConfig {
  canCall: AgentCallAgent[]   // 此 Agent 可以调用的其他 Agent
  canBeCalledBy: string[]     // 哪些 Agent 可以调用此 Agent
}

// ── Agent 间调用记录 ──

/** Agent 间调用调用记录 */
export interface AgentCallRecord {
  id: string
  callerAgentId: string
  calleeAgentId: string
  instruction: string
  result: string
  tokenUsage: { input: number; output: number }
  duration: number
  createdAt: string
}
