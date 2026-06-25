<template>
  <div class="wb-root">
    <div class="wb-head">
      <n-button text @click="router.push('/')">
        <template #icon><n-icon :size="16"><ArrowLeft /></n-icon></template>
        返回
      </n-button>
      <n-divider vertical />
      <n-text strong style="font-size:16px">世界构建器</n-text>
      <n-tag type="info" :bordered="false" round size="small" style="margin-left:8px">从零创建</n-tag>
    </div>

    <!-- Step Indicator -->
    <div class="wb-steps">
      <div v-for="(s, i) in steps" :key="s.key" class="wb-step-item"
        :class="{ active: currentStep === i, done: i < currentStep }"
        @click="currentStep = i">
        <span class="wb-step-num">{{ i + 1 }}</span>
        <span class="wb-step-label">{{ s.label }}</span>
      </div>
    </div>

    <!-- Step 1: 宪法公理 -->
    <n-card v-if="currentStep === 0" size="medium" class="wb-card">
      <template #header>
        <n-space align="center" :size="8">
          <n-icon :size="18" color="var(--shuxia-accent)"><Shield /></n-icon>
          <span class="wb-card-title">宪法公理</span>
          <n-tag size="small" :bordered="false" type="warning">{{ axioms.length }} 条</n-tag>
        </n-space>
      </template>
      <n-text depth="3" style="margin-bottom:16px;display:block">定义世界的核心规则——允许什么、禁止什么</n-text>
      <div v-for="(a, i) in axioms" :key="a.id" class="wb-axiom-item">
        <div class="wb-axiom-head">
          <n-text strong>公理 {{ i + 1 }}</n-text>
          <n-button text size="tiny" type="error" @click="removeAxiom(i)">
            <template #icon><n-icon :size="12"><Trash2 /></n-icon></template>
          </n-button>
        </div>
        <div class="wb-field-row">
          <span class="wb-field-label">名称</span>
          <InlineEditor v-model="a.name" placeholder="公理名称" @save="save" />
        </div>
        <div class="wb-field-row">
          <span class="wb-field-label">允许</span>
          <InlineEditor v-model="a.allows" type="textarea" placeholder="此公理允许什么..." @save="save" />
        </div>
        <div class="wb-field-row">
          <span class="wb-field-label">禁止</span>
          <InlineEditor v-model="a.forbids" type="textarea" placeholder="此公理禁止什么..." @save="save" />
        </div>
        <div class="wb-field-row">
          <span class="wb-field-label">严重度</span>
          <InlineEditor v-model="a.severity" type="select"
            :options="severityOptions" @save="save" />
        </div>
      </div>
      <n-button dashed block @click="addAxiom" style="margin-top:12px">
        <template #icon><n-icon :size="14"><Plus /></n-icon></template>
        添加公理
      </n-button>
    </n-card>

    <!-- Step 2: 物理常量 -->
    <n-card v-if="currentStep === 1" size="medium" class="wb-card">
      <template #header>
        <n-space align="center" :size="8">
          <n-icon :size="18" color="var(--shuxia-accent)"><Atom /></n-icon>
          <span class="wb-card-title">物理常量</span>
          <n-tag size="small" :bordered="false" type="warning">{{ constants.length }} 项</n-tag>
        </n-space>
      </template>
      <n-text depth="3" style="margin-bottom:16px;display:block">定义世界的基础物理参数</n-text>
      <n-table :single-line="false" size="small">
        <thead><tr><th>名称</th><th>值</th><th>单位</th><th>说明</th><th></th></tr></thead>
        <tbody>
          <tr v-for="(c, i) in constants" :key="c.id">
            <td><InlineEditor v-model="c.name" @save="save" /></td>
            <td><InlineEditor v-model="c.value" @save="save" /></td>
            <td><InlineEditor v-model="c.unit" @save="save" /></td>
            <td><InlineEditor v-model="c.description" @save="save" /></td>
            <td><n-button text size="tiny" type="error" @click="removeConstant(i)"><template #icon><n-icon :size="12"><Trash2 /></n-icon></template></n-button></td>
          </tr>
        </tbody>
      </n-table>
      <n-button dashed block @click="addConstant" style="margin-top:12px">
        <template #icon><n-icon :size="14"><Plus /></n-icon></template>
        添加常量
      </n-button>
    </n-card>

    <!-- Step 3: 势力版图 -->
    <n-card v-if="currentStep === 2" size="medium" class="wb-card">
      <template #header>
        <n-space align="center" :size="8">
          <n-icon :size="18" color="var(--shuxia-accent)"><Globe /></n-icon>
          <span class="wb-card-title">势力版图</span>
          <n-tag size="small" :bordered="false" type="warning">{{ factions.length }} 个</n-tag>
        </n-space>
      </template>
      <div class="wb-faction-grid">
        <n-card v-for="(f, i) in factions" :key="f.id" size="small" class="wb-faction-card">
          <template #header>
            <n-space align="center" :size="6">
              <InlineEditor v-model="f.name" placeholder="势力名称" @save="save" />
              <n-button text size="tiny" type="error" @click="removeFaction(i)"><template #icon><n-icon :size="12"><Trash2 /></n-icon></template></n-button>
            </n-space>
          </template>
          <div class="wb-field-row"><span class="wb-field-label">类型</span><InlineEditor v-model="f.type" placeholder="宗门/国家/帮派..." @save="save" /></div>
          <div class="wb-field-row"><span class="wb-field-label">领地</span><InlineEditor v-model="f.territory" @save="save" /></div>
          <div class="wb-field-row"><span class="wb-field-label">成员</span><InlineEditor v-model="f.member_count" @save="save" /></div>
          <div class="wb-field-row"><span class="wb-field-label">描述</span><InlineEditor v-model="f.description" type="textarea" @save="save" /></div>
        </n-card>
      </div>
      <n-button dashed block @click="addFaction" style="margin-top:12px">
        <template #icon><n-icon :size="14"><Plus /></n-icon></template>
        添加势力
      </n-button>
    </n-card>

    <!-- Step 4: 角色种子 -->
    <n-card v-if="currentStep === 3" size="medium" class="wb-card">
      <template #header>
        <n-space align="center" :size="8">
          <n-icon :size="18" color="var(--shuxia-accent)"><Users /></n-icon>
          <span class="wb-card-title">角色种子</span>
          <n-tag size="small" :bordered="false" type="warning">{{ characters.length }} 个</n-tag>
        </n-space>
      </template>
      <div class="wb-faction-grid">
        <n-card v-for="(ch, i) in characters" :key="ch.id" size="small" class="wb-faction-card">
          <template #header>
            <n-space align="center" :size="6">
              <InlineEditor v-model="ch.name" placeholder="角色名" @save="save" />
              <n-button text size="tiny" type="error" @click="removeCharacter(i)"><template #icon><n-icon :size="12"><Trash2 /></n-icon></template></n-button>
            </n-space>
          </template>
          <div class="wb-field-row"><span class="wb-field-label">身份</span><InlineEditor v-model="ch.role" @save="save" /></div>
          <div class="wb-field-row"><span class="wb-field-label">允许手段</span><InlineEditor v-model="ch.allowed_methods" type="textarea" @save="save" /></div>
          <div class="wb-field-row"><span class="wb-field-label">禁止手段</span><InlineEditor v-model="ch.forbidden_methods" type="textarea" @save="save" /></div>
          <div class="wb-field-row"><span class="wb-field-label">性格标签</span><InlineEditor v-model="ch.traits" @save="save" /></div>
        </n-card>
      </div>
      <n-button dashed block @click="addCharacter" style="margin-top:12px">
        <template #icon><n-icon :size="14"><Plus /></n-icon></template>
        添加角色
      </n-button>
    </n-card>

    <!-- Step 5: 门禁自检 + 导出 -->
    <n-card v-if="currentStep === 4" size="medium" class="wb-card">
      <template #header>
        <n-space align="center" :size="8">
          <n-icon :size="18" color="var(--shuxia-accent)"><CheckCircle /></n-icon>
          <span class="wb-card-title">门禁自检</span>
        </n-space>
      </template>
      <n-space vertical :size="12">
        <div v-for="(check, i) in gateChecks" :key="i" class="wb-gate-item" :class="'wb-gate-' + (check.pass ? 'pass' : 'fail')">
          <n-icon :size="16" :color="check.pass ? 'var(--shuxia-success)' : 'var(--shuxia-error)'">
            <CheckCircle v-if="check.pass" /><AlertCircle v-else />
          </n-icon>
          <span>{{ check.label }}</span>
          <n-button v-if="!check.pass && check.stepIndex != null" text size="tiny" type="warning" @click="currentStep = check.stepIndex">去修复</n-button>
        </div>
      </n-space>

      <n-divider />
      <n-space vertical :size="10" v-if="allPass">
        <n-input v-model:value="worldName" placeholder="输入世界名称" size="large" />
        <n-button type="primary" size="large" block @click="exportWorld" :loading="exporting" :disabled="!worldName.trim()">
          <template #icon><n-icon :size="18"><Download /></n-icon></template>
          导出为亚文化包
        </n-button>
        <n-button v-if="exportedBlob && !exportedPackageId" type="success" size="large" block @click="importToLibrary" :loading="importing">
          <template #icon><n-icon :size="18"><Download /></n-icon></template>
          导入到包库
        </n-button>
        <n-button v-if="exportedPackageId" type="info" size="large" block @click="router.push(`/packages/${exportedPackageId}`)">
          查看已导入的包 →
        </n-button>
      </n-space>
      <n-alert v-else type="error" style="margin-top:12px">请先修复所有门禁检查项再导出。</n-alert>
    </n-card>

    <!-- Navigation -->
    <div class="wb-nav">
      <n-button v-if="currentStep > 0" @click="currentStep--" size="medium">上一步</n-button>
      <div class="wb-nav-spacer" />
      <n-button v-if="currentStep < 4" type="primary" @click="currentStep++" size="medium">下一步</n-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue"
import { useRouter } from "vue-router"
import {
  NButton, NIcon, NDivider, NText, NTag, NCard, NTable, NSpace,
  NInput, NAlert, useMessage
} from "naive-ui"
import {
  ArrowLeft, Plus, Trash2, Download, CheckCircle, AlertCircle,
  Shield, Atom, Globe, Users
} from "lucide-vue-next"
import { nanoid } from "nanoid"
import InlineEditor from "../../components/shared/InlineEditor.vue"
import { exportWorldBuilder } from "../../api/writing"
import api from "../../api/client"

const router = useRouter()
const message = useMessage()

const steps = [
  { key: "axioms", label: "宪法公理" },
  { key: "constants", label: "物理常量" },
  { key: "factions", label: "势力版图" },
  { key: "characters", label: "角色种子" },
  { key: "gate", label: "门禁自检" },
]

const currentStep = ref(0)
const worldName = ref("")
const exporting = ref(false)
const exportedBlob = ref<Blob | null>(null)
const exportedPackageId = ref<string | null>(null)
const importing = ref(false)

// ── Step 1: 宪法公理 ──
const axioms = ref([
  { id: nanoid(8), name: "", allows: "", forbids: "", severity: "hard" },
])
const severityOptions = [
  { label: "硬约束 (hard)", value: "hard" },
  { label: "软约束 (soft)", value: "soft" },
  { label: "风格建议 (style)", value: "style" },
]
function addAxiom() { axioms.value.push({ id: nanoid(8), name: "", allows: "", forbids: "", severity: "hard" }) }
function removeAxiom(i: number) { axioms.value.splice(i, 1) }

// ── Step 2: 物理常量 ──
const constants = ref([
  { id: nanoid(8), name: "", value: "", unit: "", description: "" },
])
function addConstant() { constants.value.push({ id: nanoid(8), name: "", value: "", unit: "", description: "" }) }
function removeConstant(i: number) { constants.value.splice(i, 1) }

// ── Step 3: 势力版图 ──
const factions = ref([
  { id: nanoid(8), name: "", type: "", territory: "", member_count: "", description: "" },
])
function addFaction() { factions.value.push({ id: nanoid(8), name: "", type: "", territory: "", member_count: "", description: "" }) }
function removeFaction(i: number) { factions.value.splice(i, 1) }

// ── Step 4: 角色种子 ──
const characters = ref([
  { id: nanoid(8), name: "", role: "", allowed_methods: "", forbidden_methods: "", traits: "" },
])
function addCharacter() { characters.value.push({ id: nanoid(8), name: "", role: "", allowed_methods: "", forbidden_methods: "", traits: "" }) }
function removeCharacter(i: number) { characters.value.splice(i, 1) }

// ── 门禁检查 ──
const gateChecks = computed(() => [
  {
    label: `至少 1 条公理（当前 ${axioms.value.filter(a => a.name.trim()).length} 条有效）`,
    pass: axioms.value.some(a => a.name.trim()),
    stepIndex: 0,
  },
  {
    label: `至少 1 个势力（当前 ${factions.value.filter(f => f.name.trim()).length} 个有效）`,
    pass: factions.value.some(f => f.name.trim()),
    stepIndex: 2,
  },
  {
    label: `至少 1 个角色（当前 ${characters.value.filter(c => c.name.trim()).length} 个有效）`,
    pass: characters.value.some(c => c.name.trim()),
    stepIndex: 3,
  },
  {
    label: "世界名称已填写",
    pass: worldName.value.trim().length > 0,
    stepIndex: null,
  },
])

const allPass = computed(() => gateChecks.value.every(c => c.pass))

// ── 导出 ──
async function exportWorld() {
  if (!allPass.value || exporting.value) return
  exportedBlob.value = null; exportedPackageId.value = null
  exporting.value = true
  try {
    const res = await exportWorldBuilder({
      name: worldName.value.trim(),
      axioms: axioms.value.filter(a => a.name.trim()).map(a => ({
        name: a.name, statement: `${a.allows} / ${a.forbids}`,
      })),
      constants: constants.value.filter(c => c.name.trim()).map(c => ({
        name: c.name, symbol: c.name, value: c.value, unit: c.unit,
      })),
      factions: factions.value.filter(f => f.name.trim()).map(f => ({
        name: f.name, goal: f.type || '', resources: f.territory || '',
      })),
      characters: characters.value.filter(c => c.name.trim()).map(c => ({
        name: c.name, role: c.role, methods: c.allowed_methods || '',
      })),
    }) as any
    const blob = res.data as Blob
    const url = URL.createObjectURL(blob)
    const a = document.createElement("a")
    a.href = url
    a.download = `${worldName.value.trim().replace(/\s+/g, "-").toLowerCase()}.zip`
    a.click()
    URL.revokeObjectURL(url)
    exportedBlob.value = blob
  } finally {
    exporting.value = false
  }
}
async function importToLibrary() {
  if (!exportedBlob.value || importing.value) return
  importing.value = true
  try {
    const formData = new FormData()
    formData.append("file", exportedBlob.value, `${worldName.value.trim().replace(/\s+/g, "-").toLowerCase()}.zip`)
    const res = await api.post("/packages/import/zip", formData)
    exportedPackageId.value = res.data.package?.id || null
    message.success("已导入到包库")
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || "导入失败")
  } finally {
    importing.value = false
  }
}

// ── 自动保存提示（ponytail: 本地状态即时生效，后端实际无需每次保存） ──
function save() { /* no-op: local state is the truth until export */ }
</script>

<style scoped>
.wb-root { max-width: 800px; margin: 0 auto; padding: 20px; }
.wb-head { display: flex; align-items: center; margin-bottom: 24px; }
.wb-steps { display: flex; gap: 8px; margin-bottom: 24px; }
.wb-step-item { display: flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 8px; cursor: pointer; font-size: 13px; transition: all .2s; background: var(--n-merged-border-color); }
.wb-step-item.active { background: var(--shuxia-accent); color: #fff; }
.wb-step-item.done { opacity: 0.7; }
.wb-step-num { width: 20px; height: 20px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 700; background: rgba(255,255,255,.2); }
.wb-card { margin-bottom: 20px; }
.wb-card-title { font-size: 15px; font-weight: 600; }
.wb-axiom-item { border: 1px solid var(--n-border-color); border-radius: 8px; padding: 12px; margin-bottom: 10px; }
.wb-axiom-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.wb-field-row { display: flex; align-items: center; gap: 8px; margin: 6px 0; }
.wb-field-label { width: 60px; flex-shrink: 0; font-size: 12px; color: var(--n-text-color-2); }
.wb-faction-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
.wb-faction-card { border: 1px solid var(--n-border-color); }
.wb-gate-item { display: flex; align-items: center; gap: 8px; padding: 6px 10px; border-radius: 6px; font-size: 13px; }
.wb-gate-pass { background: rgba(24, 160, 88, .08); }
.wb-gate-fail { background: rgba(208, 48, 80, .08); }
.wb-nav { display: flex; align-items: center; padding: 12px 0; }
.wb-nav-spacer { flex: 1; }
</style>
