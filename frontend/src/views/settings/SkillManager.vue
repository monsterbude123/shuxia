<!-- deprecated: v0.4 统一工作台完成后移除 -->
<template>
  <div class="sm-root">
    <!-- 头部操作 -->
    <div class="sm-toolbar">
      <n-button size="small" type="primary" @click="openCreate">
        <template #icon><n-icon :size="14"><Plus /></n-icon></template>
        新建 Skill
      </n-button>
      <n-text depth="3" class="sm-toolbar-hint">管理技能模板，定义 Prompt 模板与变量</n-text>
    </div>

    <!-- Skill 列表 -->
    <div v-if="loading" class="sm-center"><n-spin size="small" /></div>
    <template v-else>
      <div v-if="skills.length === 0" class="sm-center">
        <n-empty description="暂无 Skill" size="small" />
      </div>
      <div v-else class="sm-list">
        <div v-for="skill in skills" :key="skill.id" class="sm-row">
          <div class="sm-info">
            <div class="sm-name-row">
              <n-text depth="1" class="sm-name">{{ skill.name }}</n-text>
              <n-tag size="tiny" :type="skill.is_system ? 'info' : 'warning'" :bordered="false">
                {{ skill.is_system ? '系统' : '用户' }}
              </n-tag>
              <n-tag v-if="skill.category" size="tiny" :bordered="false">{{ skill.category }}</n-tag>
            </div>
            <n-text depth="3" class="sm-desc">{{ skill.description || '无描述' }}</n-text>
            <n-text v-if="skill.variables.length > 0" depth="3" class="sm-vars">
                变量：{{ formatVars(skill.variables) }}
              </n-text>
          </div>
          <div class="sm-actions">
            <n-switch :value="skill.enabled" size="small" @update:value="(v: boolean) => onToggle(skill, v)" />
            <n-button size="tiny" quaternary @click="openPreview(skill)">预览</n-button>
            <n-button size="tiny" quaternary @click="openEdit(skill)" :disabled="skill.is_system">
              <template #icon><n-icon :size="14"><Pencil /></n-icon></template>
            </n-button>
            <n-button size="tiny" quaternary type="error" @click="onRemove(skill)" :disabled="skill.is_system">
              <template #icon><n-icon :size="14"><Trash2 /></n-icon></template>
            </n-button>
          </div>
        </div>
      </div>
    </template>

    <!-- 编辑弹窗 -->
    <n-modal v-model:show="editorOpen" preset="card" :title="editorTitle" style="width:640px" :mask-closable="false">
      <n-form label-placement="top" size="small">
        <n-form-item label="名称" required>
          <n-input v-model:value="editForm.name" placeholder="Skill 名称" />
        </n-form-item>
        <n-form-item label="描述">
          <n-input v-model:value="editForm.description" placeholder="简短描述" />
        </n-form-item>
        <n-form-item label="分类">
          <n-input v-model:value="editForm.category" placeholder="如 writing / review / worldbuilding" />
        </n-form-item>
        <n-form-item label="Prompt 模板" required>
          <n-input
            v-model:value="editForm.prompt_template"
            type="textarea"
            placeholder="使用 {{varname}} 语法定义模板..."
            :autosize="{ minRows: 4, maxRows: 10 }"
          />
          <n-text depth="3" style="font-size:11px; margin-top:4px">
            变量用双花括号 变量名 格式，预览时可填入变量值查看渲染结果
          </n-text>
        </n-form-item>
        <n-form-item label="启用">
          <n-switch v-model:value="editForm.enabled" />
        </n-form-item>
      </n-form>
      <template #footer>
        <n-space justify="end">
          <n-button size="small" @click="editorOpen = false">取消</n-button>
          <n-button size="small" type="primary" @click="saveEditor" :disabled="!editForm.name.trim() || !editForm.prompt_template.trim()" :loading="saving">保存</n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- 预览弹窗 -->
    <n-modal v-model:show="previewOpen" preset="card" title="Preview 渲染后 Prompt" style="width:680px" :mask-closable="true">
      <template v-if="previewTarget">
        <n-text depth="3" style="display:block; margin-bottom:12px">
          Skill: <n-text type="info">{{ previewTarget.name }}</n-text>
        </n-text>
        <!-- 变量输入 -->
        <div v-if="previewTarget.variables.length > 0" class="sm-preview-vars">
          <n-form label-placement="left" label-width="100" size="small">
            <n-form-item v-for="v in previewTarget.variables" :key="v.name" :label="v.name">
              <n-input v-model:value="previewVarValues[v.name]" :placeholder="v.label || `输入 ${v.name}...`" />
            </n-form-item>
          </n-form>
        </div>
        <!-- 渲染结果 -->
        <div class="sm-preview-result">
          <n-text depth="2" class="sm-preview-label">渲染结果：</n-text>
          <div class="sm-preview-box">
            <pre>{{ renderedPreview }}</pre>
          </div>
        </div>
      </template>
      <template #footer>
        <n-space justify="end">
          <n-button size="small" @click="previewOpen = false">关闭</n-button>
          <n-button size="small" type="primary" @click="doServerPreview" :loading="previewing">服务端渲染</n-button>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { NIcon, useMessage } from 'naive-ui'
import { Plus, Pencil, Trash2 } from 'lucide-vue-next'
import {
  listSkills, createSkill, updateSkill, deleteSkill, previewSkill,
  type Skill, type SkillCreatePayload, type SkillUpdatePayload,
} from '../../api/skills'

const message = useMessage()

// ── 列表状态 ──
const skills = ref<Skill[]>([])
const loading = ref(false)

async function loadSkills() {
  loading.value = true
  try {
    const { data } = await listSkills()
    skills.value = data.skills
  } catch { /* 全局拦截器已处理 */ }
  finally { loading.value = false }
}

function formatVars(variables: { name: string }[]): string {
  return variables.map(v => '\u007B\u007B' + v.name + '\u007D\u007D').join(', ')
}

onMounted(loadSkills)

// ── 切换启用 ──
async function onToggle(skill: Skill, enabled: boolean) {
  try {
    await updateSkill(skill.id, { enabled })
    skill.enabled = enabled
  } catch { /* */ }
}

// ── 删除 ──
async function onRemove(skill: Skill) {
  if (skill.is_system) return
  try {
    await deleteSkill(skill.id)
    skills.value = skills.value.filter(s => s.id !== skill.id)
    message.success('已删除')
  } catch { /* */ }
}

// ── 编辑弹窗 ──
const editorOpen = ref(false)
const editingId = ref<string | null>(null)
const saving = ref(false)

const editForm = reactive<SkillCreatePayload>({
  name: '',
  description: '',
  category: '',
  prompt_template: '',
  enabled: true,
  variables: [],
})

const editorTitle = computed(() => (editingId.value ? '编辑 Skill' : '新建 Skill'))

function openCreate() {
  editingId.value = null
  Object.assign(editForm, { name: '', description: '', category: '', prompt_template: '', enabled: true, variables: [] })
  editorOpen.value = true
}

function openEdit(skill: Skill) {
  editingId.value = skill.id
  Object.assign(editForm, {
    name: skill.name,
    description: skill.description,
    category: skill.category,
    prompt_template: skill.prompt_template,
    enabled: skill.enabled,
    variables: skill.variables,
  })
  editorOpen.value = true
}

async function saveEditor() {
  saving.value = true
  try {
    if (editingId.value) {
      const { data } = await updateSkill(editingId.value, editForm as SkillUpdatePayload)
      const idx = skills.value.findIndex(s => s.id === data.id)
      if (idx !== -1) skills.value[idx] = data
    } else {
      const { data } = await createSkill(editForm)
      skills.value.push(data)
    }
    editorOpen.value = false
    message.success(editingId.value ? '已更新' : '已创建')
  } catch { /* */ }
  finally { saving.value = false }
}

// ── 预览 ──
const previewOpen = ref(false)
const previewTarget = ref<Skill | null>(null)
const previewVarValues = ref<Record<string, unknown>>({})
const previewing = ref(false)

function openPreview(skill: Skill) {
  previewTarget.value = skill
  const vals: Record<string, unknown> = {}
  for (const v of skill.variables) vals[v.name] = ''
  previewVarValues.value = vals
  previewOpen.value = true
}

/** 前端模板渲染（即时预览） */
const renderedPreview = computed(() => {
  const tpl = previewTarget.value?.prompt_template || ''
  return tpl.replace(/\{\{(\w+)\}\}/g, (_m, name: string) => {
    const v = previewVarValues.value[name]
    return v != null && v !== '' ? String(v) : `{{${name}}}`
  })
})

async function doServerPreview() {
  if (!previewTarget.value) return
  previewing.value = true
  try {
    const { data } = await previewSkill(previewTarget.value.id, {
      variables: previewVarValues.value,
    })
    // 服务端返回的 prompt 直接替换展示
    previewVarValues.value['_server'] = data.prompt
    message.success('服务端渲染完成')
  } catch { /* */ }
  finally { previewing.value = false }
}
</script>

<style scoped>
.sm-root {
  padding: 8px 0;
}
.sm-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  padding: 0 4px;
}
.sm-toolbar-hint {
  font-size: 11px;
}
.sm-center {
  display: flex;
  justify-content: center;
  padding: 20px 0;
}

/* ── 列表 ── */
.sm-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.sm-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  background: var(--shuxia-bg-elevated);
  border-radius: var(--shuxia-radius-sm);
  border: 1px solid var(--shuxia-border);
}
.sm-info {
  flex: 1;
  min-width: 0;
}
.sm-name-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 2px;
}
.sm-name {
  font-weight: 500;
  font-size: 13px;
}
.sm-desc {
  font-size: 11px;
}
.sm-vars {
  font-size: 10px;
  font-family: var(--shuxia-font-mono);
  color: var(--shuxia-text-muted);
}
.sm-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

/* ── 预览 ── */
.sm-preview-vars {
  margin-bottom: 12px;
  padding: 8px;
  background: var(--shuxia-bg-elevated);
  border-radius: var(--shuxia-radius-sm);
}
.sm-preview-result {
  margin-top: 12px;
}
.sm-preview-label {
  font-size: 12px;
  font-weight: 500;
  margin-bottom: 6px;
  display: block;
}
.sm-preview-box {
  background: var(--shuxia-bg-code);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm);
  padding: 10px 12px;
  max-height: 300px;
  overflow-y: auto;
}
.sm-preview-box pre {
  margin: 0;
  font-family: var(--shuxia-font-mono);
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  color: var(--shuxia-text-primary);
}
</style>
