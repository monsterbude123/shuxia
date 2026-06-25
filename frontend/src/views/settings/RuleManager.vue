<!-- deprecated: v0.4 统一工作台完成后移除 -->
<template>
  <div class="page">
    <div class="page-head">
      <div class="head-left">
        <h2>规则管理</h2>
        <n-text depth="3">分层规则体系：Global → Project → File → Inline</n-text>
      </div>
    </div>

    <!-- Tabs -->
    <n-tabs
      v-model:value="activeTab"
      type="line"
      size="medium"
      class="rm-tabs"
      @update:value="onTabChange"
    >
      <n-tab-pane name="global" tab="Global">
        <template #tab>
          <div class="rm-tab-label">
            Global
            <n-tag size="tiny" :bordered="false" type="default" class="rm-tab-count">{{ globalRules.length }}</n-tag>
          </div>
        </template>
        <!-- Global: 只读 -->
        <n-data-table
          :columns="globalColumns"
          :data="globalRules"
          :single-line="false"
          size="small"
          striped
        />
        <n-empty v-if="globalRules.length === 0" description="无全局规则" size="small" class="rm-empty" />
      </n-tab-pane>

      <n-tab-pane name="project" tab="Project">
        <template #tab>
          <div class="rm-tab-label">
            Project
            <n-tag size="tiny" :bordered="false" type="info" class="rm-tab-count">{{ projectRules.length }}</n-tag>
          </div>
        </template>
        <!-- Project: CRUD -->
        <div class="rm-toolbar">
          <n-button size="small" type="primary" @click="openCreateDialog('project')">
            <template #icon><n-icon :size="14"><Plus /></n-icon></template>
            新增规则
          </n-button>
          <n-text depth="3" class="rm-toolbar-hint">与 Global 同名规则会触发冲突警告</n-text>
        </div>
        <n-data-table
          :columns="projectColumns"
          :data="projectRules"
          :single-line="false"
          size="small"
          striped
          :max-height="420"
          virtual-scroll
        />
        <n-empty v-if="projectRules.length === 0" description="无项目规则" size="small" class="rm-empty" />
      </n-tab-pane>

      <n-tab-pane name="file" tab="File">
        <template #tab>
          <div class="rm-tab-label">
            File
            <n-tag size="tiny" :bordered="false" type="warning" class="rm-tab-count">{{ fileRules.length }}</n-tag>
          </div>
        </template>
        <div class="rm-toolbar">
          <n-button size="small" type="primary" @click="openCreateDialog('file')">
            <template #icon><n-icon :size="14"><Plus /></n-icon></template>
            新增规则
          </n-button>
        </div>
        <n-data-table
          :columns="fileColumns"
          :data="fileRules"
          :single-line="false"
          size="small"
          striped
          :max-height="420"
          virtual-scroll
        />
        <n-empty v-if="fileRules.length === 0" description="无文件规则" size="small" class="rm-empty" />
      </n-tab-pane>

      <n-tab-pane name="inline" tab="Inline">
        <template #tab>
          <div class="rm-tab-label">
            Inline
            <n-tag size="tiny" :bordered="false" type="error" class="rm-tab-count">{{ inlineRules.length }}</n-tag>
          </div>
        </template>
        <n-alert type="info" :bordered="false" class="rm-inline-hint">
          <n-text depth="2">
            内联规则使用方式：在编辑器中<strong>选中段落</strong> → <strong>右键</strong> → <strong>添加内联规则</strong>。
            该规则仅对当前选中区域生效，不会持久化到文件。
          </n-text>
        </n-alert>
        <n-data-table
          :columns="inlineColumns"
          :data="inlineRules"
          :single-line="false"
          size="small"
          striped
        />
        <n-empty v-if="inlineRules.length === 0" description="无内联规则" size="small" class="rm-empty" />
      </n-tab-pane>
    </n-tabs>

    <!-- 编辑/新建弹窗 -->
    <n-modal
      v-model:show="dialogVisible"
      :title="dialogTitle"
      preset="card"
      style="width:520px"
      :mask-closable="false"
    >
      <n-form label-placement="left" label-width="80" size="small">
        <n-form-item label="标签" required>
          <n-input v-model:value="editForm.label" placeholder="规则名称..." />
        </n-form-item>
        <n-form-item label="内容" required>
          <n-input
            v-model:value="editForm.content"
            type="textarea"
            placeholder="规则内容..."
            :autosize="{ minRows: 3, maxRows: 8 }"
          />
        </n-form-item>
        <n-form-item label="启用">
          <n-switch v-model:value="editForm.enabled" />
        </n-form-item>
        <!-- File 特有：文件路径 -->
        <n-form-item v-if="editForm.level === 'file'" label="绑定文件">
          <n-input v-model:value="editForm.filePath" placeholder="选择或输入文件路径..." />
        </n-form-item>
      </n-form>
      <template #footer>
        <n-space justify="end">
          <n-button size="small" @click="dialogVisible = false">取消</n-button>
          <n-button size="small" type="primary" @click="saveRule" :disabled="!editForm.label.trim() || !editForm.content.trim()">保存</n-button>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, h } from 'vue'
import { Plus } from 'lucide-vue-next'
import { NIcon } from 'naive-ui'

// ============================================================
// Interfaces
// ============================================================

interface Rule {
  id: string
  label: string
  content: string
  enabled: boolean
  level: 'global' | 'project' | 'file' | 'inline'
  filePath?: string
}

interface EditForm {
  id: string
  label: string
  content: string
  enabled: boolean
  level: 'global' | 'project' | 'file' | 'inline'
  filePath: string
}

// ============================================================
// Mock 数据
// ============================================================

const globalRules = ref<Rule[]>([
  { id: 'g1', label: '文风约束', content: '所有生成文本必须使用第三人称，保持硬核严肃风格', enabled: true, level: 'global' },
  { id: 'g2', label: '分级禁制', content: '不得出现R18内容；暴力描写须保持克制', enabled: true, level: 'global' },
  { id: 'g3', label: '世界观一致性', content: '所有设定须与世界观宪法对齐，冲突需标记', enabled: true, level: 'global' },
])

const projectRules = ref<Rule[]>([
  { id: 'p1', label: '文风约束', content: '当前项目使用轻快文风，允许少量口语化表达', enabled: true, level: 'project' },
  { id: 'p2', label: '伏笔追踪', content: '每章必须至少呼应或推进1个已有伏笔', enabled: true, level: 'project' },
  { id: 'p3', label: '角色登场', content: '主角每章至少出场一次；配角每3章至少出场一次', enabled: false, level: 'project' },
  { id: 'p4', label: '章节字数', content: '每章正文字数控制在3000-6000字之间', enabled: true, level: 'project' },
])

const fileRules = ref<Rule[]>([
  { id: 'f1', label: '大纲结构', content: '本章须包含开篇-发展-高潮-收尾四段结构', enabled: true, level: 'file', filePath: 'novels/斗破苍穹/vol_02/ch_12.md' },
  { id: 'f2', label: '角色登场列表', content: '本章出场角色：萧炎、药老、云山', enabled: true, level: 'file', filePath: 'novels/斗破苍穹/vol_02/ch_12.md' },
])

const inlineRules = ref<Rule[]>([
  { id: 'i1', label: '临时情绪限定', content: '本段对话须体现萧炎愤怒中带着克制的语调', enabled: true, level: 'inline' },
  { id: 'i2', label: '视角约束', content: '仅从萧炎视角叙事，不切换', enabled: true, level: 'inline' },
])

// ============================================================
// Tab 状态
// ============================================================

const activeTab = ref<string>('global')

function onTabChange() {
  // 切换 tab 时无额外操作
}

// ============================================================
// 冲突检测
// ============================================================

function hasConflict(projectRule: Rule): boolean {
  return globalRules.value.some(g => g.label === projectRule.label)
}

// ============================================================
// 启用/禁用切换
// ============================================================

function toggleRule(rule: Rule) {
  rule.enabled = !rule.enabled
}

function toggleRuleGlobal(id: string) {
  const rule = globalRules.value.find(r => r.id === id)
  if (rule) rule.enabled = !rule.enabled
}

// ============================================================
// 删除
// ============================================================

function deleteRule(id: string, rules: Rule[]) {
  const idx = rules.findIndex(r => r.id === id)
  if (idx !== -1) rules.splice(idx, 1)
}

// ============================================================
// 编辑弹窗
// ============================================================

const dialogVisible = ref(false)
const dialogTitle = ref('')
const dialogMode = ref<'create' | 'edit'>('create')

const editForm = reactive<EditForm>({
  id: '',
  label: '',
  content: '',
  enabled: true,
  level: 'project',
  filePath: '',
})

function openCreateDialog(level: 'project' | 'file') {
  dialogMode.value = 'create'
  dialogTitle.value = level === 'project' ? '新增 Project 规则' : '新增 File 规则'
  editForm.id = ''
  editForm.label = ''
  editForm.content = ''
  editForm.enabled = true
  editForm.level = level
  editForm.filePath = ''
  dialogVisible.value = true
}

function openEditDialog(rule: Rule) {
  dialogMode.value = 'edit'
  dialogTitle.value = `编辑规则 — ${rule.label}`
  editForm.id = rule.id
  editForm.label = rule.label
  editForm.content = rule.content
  editForm.enabled = rule.enabled
  editForm.level = rule.level
  editForm.filePath = rule.filePath || ''
  dialogVisible.value = true
}

function saveRule() {
  const level = editForm.level
  const rules =
    level === 'project' ? projectRules :
    level === 'file' ? fileRules :
    null
  if (!rules) return

  if (dialogMode.value === 'create') {
    rules.value.push({
      id: `${level[0]}${Date.now()}`,
      label: editForm.label.trim(),
      content: editForm.content.trim(),
      enabled: editForm.enabled,
      level,
      filePath: editForm.filePath || undefined,
    })
  } else {
    const existing = rules.value.find(r => r.id === editForm.id)
    if (existing) {
      existing.label = editForm.label.trim()
      existing.content = editForm.content.trim()
      existing.enabled = editForm.enabled
      if (level === 'file') existing.filePath = editForm.filePath
    }
  }

  dialogVisible.value = false
}

// ============================================================
// 列定义
// ============================================================

const globalColumns = [
  {
    title: '标签',
    key: 'label',
    width: 140,
    ellipsis: { tooltip: true },
  },
  {
    title: '内容',
    key: 'content',
    ellipsis: { tooltip: true },
  },
  {
    title: '状态',
    key: 'enabled',
    width: 80,
    render: (row: Rule) => {
      return h('div', { class: 'rm-cell-switch' }, [
        h(NIcon, {
          size: 12,
          color: 'var(--shuxia-text-muted)',
          style: { opacity: 0.5, cursor: 'pointer' },
          onClick: () => toggleRuleGlobal(row.id),
        }, { default: () => row.enabled ? '✓' : '✗' }),
      ])
    },
  },
]

const projectColumns = [
  {
    title: '标签',
    key: 'label',
    width: 140,
    ellipsis: { tooltip: true },
    render: (row: Rule) => {
      const conflict = hasConflict(row)
      return h('div', { class: 'rm-cell-label' }, [
        conflict ? h('span', { class: 'rm-conflict-icon', title: '与 Global 规则同名冲突' }, '⚠ ') : null,
        h('span', null, row.label),
      ])
    },
  },
  {
    title: '内容',
    key: 'content',
    ellipsis: { tooltip: true },
  },
  {
    title: '启用',
    key: 'enabled',
    width: 70,
    render: (row: Rule) => {
      return h('div', { class: 'rm-cell-switch' }, [
        h(NIcon, {
          size: 12,
          color: row.enabled ? 'var(--shuxia-success)' : 'var(--shuxia-text-muted)',
          style: { cursor: 'pointer' },
          onClick: () => toggleRule(row),
        }, { default: () => row.enabled ? '✓' : '✗' }),
      ])
    },
  },
  {
    title: '',
    key: 'actions',
    width: 80,
    render: (row: Rule) => {
      return h('div', { class: 'rm-cell-actions' }, [
        h('button', {
          class: 'rm-action-btn',
          onClick: () => openEditDialog(row),
        }, '编辑'),
        h('button', {
          class: 'rm-action-btn rm-action-btn--danger',
          onClick: () => deleteRule(row.id, projectRules.value),
        }, '删除'),
      ])
    },
  },
]

const fileColumns = [
  {
    title: '标签',
    key: 'label',
    width: 140,
    ellipsis: { tooltip: true },
  },
  {
    title: '内容',
    key: 'content',
    ellipsis: { tooltip: true },
  },
  {
    title: '绑定文件',
    key: 'filePath',
    width: 200,
    ellipsis: { tooltip: true },
  },
  {
    title: '启用',
    key: 'enabled',
    width: 70,
    render: (row: Rule) => {
      return h('div', { class: 'rm-cell-switch' }, [
        h(NIcon, {
          size: 12,
          color: row.enabled ? 'var(--shuxia-success)' : 'var(--shuxia-text-muted)',
          style: { cursor: 'pointer' },
          onClick: () => toggleRule(row),
        }, { default: () => row.enabled ? '✓' : '✗' }),
      ])
    },
  },
  {
    title: '',
    key: 'actions',
    width: 80,
    render: (row: Rule) => {
      return h('div', { class: 'rm-cell-actions' }, [
        h('button', {
          class: 'rm-action-btn',
          onClick: () => openEditDialog(row),
        }, '编辑'),
        h('button', {
          class: 'rm-action-btn rm-action-btn--danger',
          onClick: () => deleteRule(row.id, fileRules.value),
        }, '删除'),
      ])
    },
  },
]

const inlineColumns = [
  {
    title: '标签',
    key: 'label',
    width: 140,
    ellipsis: { tooltip: true },
  },
  {
    title: '内容',
    key: 'content',
    ellipsis: { tooltip: true },
  },
  {
    title: '启用',
    key: 'enabled',
    width: 70,
    render: (row: Rule) => {
      return h('div', { class: 'rm-cell-switch' }, [
        h(NIcon, {
          size: 12,
          color: row.enabled ? 'var(--shuxia-success)' : 'var(--shuxia-text-muted)',
          style: { cursor: 'pointer' },
          onClick: () => toggleRule(row),
        }, { default: () => row.enabled ? '✓' : '✗' }),
      ])
    },
  },
]
</script>

<style scoped>
.page { padding: var(--shuxia-space-xl); max-width: 860px; margin: 0 auto; }
.page-head { margin-bottom: 16px; display: flex; align-items: flex-end; justify-content: space-between; }
.head-left h2 { margin: 0 0 4px; font-family: var(--shuxia-font-heading); font-size: 24px; }

.rm-tabs {
  margin-top: 8px;
}

.rm-tab-label {
  display: flex;
  align-items: center;
  gap: 6px;
}

.rm-tab-count {
  font-size: 10px;
}

.rm-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.rm-toolbar-hint {
  font-size: 11px;
}

.rm-empty {
  margin-top: 20px;
}

/* ── Inline hint ── */
.rm-inline-hint {
  margin-bottom: 12px;
}

/* ── Conflict icon ── */
.rm-conflict-icon {
  color: var(--shuxia-warning);
  margin-right: 2px;
  cursor: help;
}

/* ── Cell actions ── */
.rm-cell-actions {
  display: flex;
  gap: 6px;
}

.rm-action-btn {
  padding: 1px 8px;
  font-size: 11px;
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-xs);
  background: transparent;
  color: var(--shuxia-text-secondary);
  cursor: pointer;
  transition: all var(--shuxia-transition-fast);
}

.rm-action-btn:hover {
  background: var(--shuxia-bg-hover);
  color: var(--shuxia-text-primary);
}

.rm-action-btn--danger:hover {
  background: var(--shuxia-error-soft);
  color: var(--shuxia-error);
  border-color: var(--shuxia-error);
}

.rm-cell-switch {
  display: flex;
  justify-content: center;
  align-items: center;
}

.rm-cell-label {
  display: flex;
  align-items: center;
}

/* ── Table rows ── */
:deep(.rm-conflict-icon) {
  color: var(--shuxia-warning);
}
</style>
