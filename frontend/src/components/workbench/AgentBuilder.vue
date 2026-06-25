<template>
  <n-modal
    v-model:show="modalVisible"
    preset="card"
    title="Agent Builder"
    size="medium"
    style="width: 640px; max-height: 90vh"
    :mask-closable="false"
  >
    <div class="ab-body">
      <!-- Name -->
      <div class="ab-field">
        <label class="ab-label">Name</label>
        <n-input
          v-model:value="form.name"
          placeholder="输入 Agent 名称（如：章节审查员）"
          size="small"
        />
      </div>

      <!-- Persona -->
      <div class="ab-field">
        <label class="ab-label">Persona</label>
        <n-input
          v-model:value="form.persona"
          type="textarea"
          placeholder="输入 Agent 角色描述，例如：你是一位资深网文编辑，擅长节奏把控与伏笔管理..."
          :autosize="{ minRows: 3, maxRows: 6 }"
          size="small"
        />
      </div>

      <!-- Skills -->
      <div class="ab-field">
        <label class="ab-label">Skills</label>
        <n-select
          v-model:value="form.skills"
          :options="skillOptions"
          multiple
          tag
          placeholder="选择技能标签"
          size="small"
        />
      </div>

      <!-- Tools -->
      <div class="ab-field">
        <label class="ab-label">Tools</label>
        <n-select
          v-model:value="form.tools"
          :options="toolOptions"
          multiple
          tag
          placeholder="选择工具"
          size="small"
        />
      </div>

      <!-- Rules -->
      <div class="ab-field">
        <label class="ab-label">Rules</label>
        <n-select
          v-model:value="form.rules"
          :options="ruleOptions"
          multiple
          tag
          placeholder="选择规则集"
          size="small"
        />
      </div>

      <!-- Context Scope -->
      <fieldset class="ab-fieldset">
        <legend class="ab-legend">Context Scope</legend>

        <div class="ab-field">
          <label class="ab-label">关联范围</label>
          <n-select
            v-model:value="form.contextScope.relationScope"
            :options="relationScopeOptions"
            multiple
            placeholder="选择关联范围"
            size="small"
          />
        </div>

        <div class="ab-field">
          <label class="ab-label">角色过滤</label>
          <n-select
            v-model:value="form.contextScope.characterFilter"
            :options="characterFilterOptions"
            multiple
            placeholder="选择角色过滤"
            size="small"
          />
        </div>

        <div class="ab-field">
          <label class="ab-label">伏笔范围</label>
          <n-select
            v-model:value="form.contextScope.foreshadowScope"
            :options="foreshadowScopeOptions"
            multiple
            placeholder="选择伏笔范围"
            size="small"
          />
        </div>

        <div class="ab-field">
          <label class="ab-label">
            Max tokens
            <span class="ab-label-extra">{{ form.contextScope.maxTokens }}</span>
          </label>
          <div class="ab-tokens-row">
            <n-slider
              v-model:value="form.contextScope.maxTokens"
              :min="1000"
              :max="32000"
              :step="500"
              style="flex:1"
            />
            <n-input-number
              v-model:value="form.contextScope.maxTokens"
              :min="1000"
              :max="32000"
              :step="500"
              size="small"
              style="width: 90px"
            />
          </div>
        </div>
      </fieldset>

      <!-- Agent 协作 -->
      <fieldset class="ab-fieldset">
        <legend class="ab-legend">Agent 协作</legend>

        <div class="ab-field">
          <label class="ab-label">可调用 Agent</label>
          <n-select
            v-model:value="form.collaboration.canCall"
            :options="agentOptions"
            multiple
            placeholder="选择可调用的 Agent"
            size="small"
            :disabled="agentOptions.length === 0"
          />
        </div>

        <div class="ab-field">
          <label class="ab-label">可被哪些 Agent 调用</label>
          <n-select
            v-model:value="form.collaboration.canBeCalledBy"
            :options="agentOptions"
            multiple
            placeholder="选择可调用此 Agent 的 Agent（留空=全部）"
            size="small"
            :disabled="agentOptions.length === 0"
          />
        </div>
      </fieldset>

      <!-- Model -->
      <div class="ab-field">
        <label class="ab-label">Model</label>
        <n-select
          v-model:value="form.model"
          :options="modelOptions"
          placeholder="选择模型"
          size="small"
        />
      </div>

      <!-- 测试指令 -->
      <div class="ab-field">
        <label class="ab-label">测试指令（可选）</label>
        <n-input
          v-model:value="testInstruction"
          placeholder="输入测试指令，留空则使用默认问候"
          size="small"
        />
      </div>

      <!-- 测试结果面板 -->
      <n-spin :show="testLoading" size="small">
        <n-alert
          v-if="testResult"
          type="info"
          :title="`${testResult.agent_name} 测试结果`"
          :bordered="false"
          closable
          @close="testResult = null"
        >
          <div class="ab-test-response">{{ testResult.response }}</div>
          <div class="ab-test-meta">指令：{{ testResult.instruction }}</div>
        </n-alert>
      </n-spin>
    </div>

    <template #footer>
      <div class="ab-footer">
        <n-button size="small" @click="handleCopy">复制 Agent</n-button>
        <n-space justify="end">
          <n-button size="small" type="warning" @click="handleTest">测试运行</n-button>
          <n-button size="small" type="primary" @click="handleSave">保存 Agent</n-button>
        </n-space>
      </div>
    </template>
  </n-modal>
</template>

<script setup lang="ts">
import { reactive, ref, computed } from "vue"
import {
  NModal,
  NInput,
  NInputNumber,
  NSelect,
  NSlider,
  NButton,
  NSpace,
  NSpin,
  NAlert,
} from "naive-ui"
import { createAgent, testAgent } from "@/api/agents"
import type { AgentTestResult } from "@/api/agents"

// --- Types ---
export interface AgentContextScope {
  relationScope: string[]
  characterFilter: string[]
  foreshadowScope: string[]
  maxTokens: number
}

export interface AgentCollaboration {
  canCall: string[]
  canBeCalledBy: string[]
}

export interface AgentConfig {
  id: string
  persona: string
  skills: string[]
  tools: string[]
  rules: string[]
  contextScope: AgentContextScope
  collaboration: AgentCollaboration
  model: string
}

// --- Props / v-model ---
const props = defineProps<{
  visible: boolean
  modelValue: AgentConfig[]
}>()

const emit = defineEmits<{
  (e: "update:visible", v: boolean): void
  (e: "update:modelValue", v: AgentConfig[]): void
}>()

const modalVisible = computed({
  get: () => props.visible,
  set: (v) => emit("update:visible", v),
})

// --- Select options ---
const skillOptions = [
  { label: "伏笔检查", value: "foreshadow-check" },
  { label: "节奏分析", value: "pace-analysis" },
  { label: "对话润色", value: "dialogue-polish" },
  { label: "武力值校验", value: "power-level-validation" },
  { label: "情感线追踪", value: "emotion-line-tracking" },
  { label: "世界观校验", value: "world-building-validation" },
]

const toolOptions = [
  { label: "get_chapter_context", value: "get_chapter_context" },
  { label: "search_foreshadows", value: "search_foreshadows" },
  { label: "write_diff_suggestion", value: "write_diff_suggestion" },
  { label: "generate_full_rewrite", value: "generate_full_rewrite" },
]

const ruleOptions = [
  { label: "global-rules", value: "global-rules" },
  { label: "project-rules", value: "project-rules" },
  { label: "inline-rules", value: "inline-rules" },
]

const relationScopeOptions = [
  { label: "当前章节", value: "current-chapter" },
  { label: "前1章", value: "prev-chapter" },
  { label: "后大纲", value: "next-outline" },
]

const characterFilterOptions = [
  { label: "本章出场角色", value: "chapter-characters" },
  { label: "全部角色", value: "all-characters" },
]

const foreshadowScopeOptions = [
  { label: "未回收", value: "unresolved" },
  { label: "本章触发", value: "chapter-triggered" },
  { label: "全部", value: "all" },
]

const modelOptions = [
  { label: "deepseek-v3", value: "deepseek-v3" },
  { label: "gpt-4", value: "gpt-4" },
  { label: "claude-3.5-sonnet", value: "claude-3.5-sonnet" },
  { label: "gpt-4o-mini", value: "gpt-4o-mini" },
]

// --- Agent 选项（从已有 Agent 列表构建） ---
const agentOptions = computed(() => {
  return props.modelValue.map((a) => ({
    label: a.persona.slice(0, 30) || a.id,
    value: a.id,
  }))
})

// --- Form state ---
function defaultContextScope(): AgentContextScope {
  return {
    relationScope: [],
    characterFilter: [],
    foreshadowScope: [],
    maxTokens: 8000,
  }
}

function defaultCollaboration(): AgentCollaboration {
  return {
    canCall: [],
    canBeCalledBy: [],
  }
}

const form = reactive<{
  name: string
  persona: string
  skills: string[]
  tools: string[]
  rules: string[]
  contextScope: AgentContextScope
  collaboration: AgentCollaboration
  model: string | null
}>({
  name: "",
  persona: "",
  skills: [],
  tools: [],
  rules: [],
  contextScope: defaultContextScope(),
  collaboration: defaultCollaboration(),
  model: null,
})

// --- Test state ---
const testLoading = ref(false)
const testInstruction = ref("")
const backendAgentId = ref<string | null>(null)
const testResult = ref<AgentTestResult | null>(null)

// --- Agent ID ---
// ponytail: agent ID 应来自后端 createAgent 响应 | 触发条件: handleSave 对接 createAgent API 后迁移 | 添加日期: 2026-06-25
function agentId(): string {
  return crypto.randomUUID()
}

// --- Actions ---
function buildAgent(): AgentConfig {
  return {
    id: agentId(),
    persona: form.persona,
    skills: [...form.skills],
    tools: [...form.tools],
    rules: [...form.rules],
    contextScope: { ...form.contextScope, relationScope: [...form.contextScope.relationScope], characterFilter: [...form.contextScope.characterFilter], foreshadowScope: [...form.contextScope.foreshadowScope] },
    collaboration: { canCall: [...form.collaboration.canCall], canBeCalledBy: [...form.collaboration.canBeCalledBy] },
    model: form.model || "",
  }
}

function handleSave() {
  const agent = buildAgent()
  const list = [...props.modelValue, agent]
  emit("update:modelValue", list)
  resetForm()
  modalVisible.value = false
}

async function handleTest() {
  if (!form.name.trim()) {
    testResult.value = {
      agent_id: "",
      agent_name: "(未命名)",
      instruction: "",
      response: "请先输入 Agent 名称后再测试。",
    } as AgentTestResult
    return
  }

  testLoading.value = true
  testResult.value = null

  try {
    // 若已创建过则复用 backendAgentId，否则先创建
    let agentId = backendAgentId.value
    if (!agentId) {
      const createRes = await createAgent({
        name: form.name.trim(),
        persona: form.persona || "你是一个AI助手。",
        context_config: {
          ...form.contextScope,
          collaboration: form.collaboration,
        },
        default_model: form.model || "deepseek-v3",
        skill_ids: [...form.skills],
        tool_names: [...form.tools],
        rule_ids: [...form.rules],
      })
      agentId = createRes.data.id
      backendAgentId.value = agentId
    }

    // 发送测试指令
    const testRes = await testAgent(
      agentId,
      testInstruction.value.trim() || undefined,
    )
    testResult.value = testRes.data
  } catch {
    // 全局 error handler 已弹通知，此处静默
  } finally {
    testLoading.value = false
  }
}

function handleCopy() {
  const agent = buildAgent()
  const text = JSON.stringify(agent, null, 2)
  navigator.clipboard.writeText(text).catch(() => {
    // 复制失败静默处理
  })
}

function resetForm() {
  form.name = ""
  form.persona = ""
  form.skills = []
  form.tools = []
  form.rules = []
  form.contextScope = defaultContextScope()
  form.collaboration = defaultCollaboration()
  form.model = null
  testResult.value = null
  testInstruction.value = ""
  backendAgentId.value = null
}
</script>

<style scoped>
.ab-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
  max-height: 60vh;
  overflow-y: auto;
  padding-right: 4px;
}

/* ── 字段 ── */
.ab-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.ab-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--shuxia-text-secondary);
  display: flex;
  align-items: center;
  gap: 8px;
}

.ab-label-extra {
  font-family: var(--shuxia-font-mono);
  font-size: 11px;
  color: var(--shuxia-accent);
  font-weight: 400;
}

/* ── Fieldset（Context Scope 分组） ── */
.ab-fieldset {
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm);
  padding: 12px 14px;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.ab-legend {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
  padding: 0 4px;
}

/* ── Max Tokens 行 ── */
.ab-tokens-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

/* ── Footer ── */
.ab-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

/* ── Test Result ── */
.ab-test-response {
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
  margin-bottom: 8px;
  color: var(--shuxia-text-primary);
}

.ab-test-meta {
  font-size: 11px;
  color: var(--shuxia-text-secondary);
}
</style>
