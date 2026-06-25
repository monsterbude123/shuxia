<template>
  <div class="ci-root">
    <!-- 顶部状态条 -->
    <div class="ci-status-bar">
      <n-text depth="3" class="ci-status-text">
        <template v-if="loading">⟳ 加载中...</template>
        <template v-else-if="error">⚠ {{ error }}</template>
        <template v-else-if="chapterNum && novelId">第 {{ chapterNum }} 章上下文</template>
        <template v-else>未选择章节</template>
      </n-text>
      <n-button size="tiny" quaternary @click="loadContext" :loading="loading" title="重新加载">↻</n-button>
    </div>

    <n-collapse :default-expanded-names="defaultExpanded" class="ci-collapse">
      <!-- 1. T0 硬约束 -->
      <n-collapse-item name="t0">
        <template #header>
          <span class="ci-section-title">T0 硬约束</span>
          <n-tag size="tiny" :bordered="false" round class="ci-count-tag">{{ t0Items.length }}</n-tag>
        </template>
        <template #header-extra>
          <n-button size="tiny" quaternary @click.stop="lockAllItems('t0')">{{ allT0Locked ? '解锁全部' : '锁定全部' }}</n-button>
        </template>
        <div class="ci-section-body">
          <div v-for="item in t0Items" :key="item.id" class="ci-item-row" :class="{ 'ci-item-row--removed': item.removed }">
            <span class="ci-lock-icon" :class="{ locked: item.locked }" @click="toggleLock(item)">{{ item.locked ? '🔒' : '🔓' }}</span>
            <n-text class="ci-item-text" :depth="item.removed ? 3 : undefined">{{ item.text }}</n-text>
            <n-button v-if="!item.removed" size="tiny" quaternary type="error" @click="toggleRemove(item)" class="ci-item-remove">✕</n-button>
            <n-text v-else depth="3" class="ci-removed-tag">已移除</n-text>
          </div>
          <n-text v-if="!t0Items.length" depth="3" class="ci-empty">无硬约束</n-text>
        </div>
      </n-collapse-item>

      <!-- 2. T1 触发角色 -->
      <n-collapse-item name="t1">
        <template #header>
          <span class="ci-section-title">T1 触发角色</span>
          <n-tag size="tiny" :bordered="false" round class="ci-count-tag">{{ t1Items.length }}</n-tag>
        </template>
        <template #header-extra>
          <n-button size="tiny" quaternary @click.stop="lockAllItems('t1')">{{ allT1Locked ? '解锁全部' : '锁定全部' }}</n-button>
        </template>
        <div class="ci-section-body">
          <div v-for="item in t1Items" :key="item.id" class="ci-item-row" :class="{ 'ci-item-row--removed': item.removed }">
            <span class="ci-lock-icon" :class="{ locked: item.locked }" @click="toggleLock(item)">{{ item.locked ? '🔒' : '🔓' }}</span>
            <n-text class="ci-item-text" :depth="item.removed ? 3 : undefined">{{ item.text }}</n-text>
            <n-button v-if="!item.removed" size="tiny" quaternary type="error" @click="toggleRemove(item)" class="ci-item-remove">✕</n-button>
            <n-text v-else depth="3" class="ci-removed-tag">已移除</n-text>
          </div>
          <n-text v-if="!t1Items.length" depth="3" class="ci-empty">无触发角色</n-text>
        </div>
      </n-collapse-item>

      <!-- 3. T2 语义检索 -->
      <n-collapse-item name="t2">
        <template #header>
          <span class="ci-section-title">T2 语义检索</span>
          <n-tag size="tiny" :bordered="false" round class="ci-count-tag">{{ t2Items.length }}</n-tag>
        </template>
        <template #header-extra>
          <n-button size="tiny" quaternary @click.stop="lockAllItems('t2')">{{ allT2Locked ? '解锁全部' : '锁定全部' }}</n-button>
        </template>
        <div class="ci-section-body">
          <div v-for="item in t2Items" :key="item.id" class="ci-item-row" :class="{ 'ci-item-row--removed': item.removed }">
            <span class="ci-lock-icon" :class="{ locked: item.locked }" @click="toggleLock(item)">{{ item.locked ? '🔒' : '🔓' }}</span>
            <n-text class="ci-item-text" :depth="item.removed ? 3 : undefined">{{ item.text }}</n-text>
            <n-button v-if="!item.removed" size="tiny" quaternary type="error" @click="toggleRemove(item)" class="ci-item-remove">✕</n-button>
            <n-text v-else depth="3" class="ci-removed-tag">已移除</n-text>
          </div>
          <n-text v-if="!t2Items.length" depth="3" class="ci-empty">无语义检索结果</n-text>
        </div>
      </n-collapse-item>

      <!-- 4. T3 本章伏笔 -->
      <n-collapse-item name="t3">
        <template #header>
          <span class="ci-section-title">T3 本章伏笔</span>
          <n-tag size="tiny" :bordered="false" round class="ci-count-tag">{{ t3Items.length }}</n-tag>
        </template>
        <template #header-extra>
          <n-button size="tiny" quaternary @click.stop="lockAllItems('t3')">{{ allT3Locked ? '解锁全部' : '锁定全部' }}</n-button>
        </template>
        <div class="ci-section-body">
          <div v-for="item in t3Items" :key="item.id" class="ci-item-row" :class="{ 'ci-item-row--removed': item.removed }">
            <span class="ci-lock-icon" :class="{ locked: item.locked }" @click="toggleLock(item)">{{ item.locked ? '🔒' : '🔓' }}</span>
            <n-text class="ci-item-text" :depth="item.removed ? 3 : undefined">{{ item.text }}</n-text>
            <n-button v-if="!item.removed" size="tiny" quaternary type="error" @click="toggleRemove(item)" class="ci-item-remove">✕</n-button>
            <n-text v-else depth="3" class="ci-removed-tag">已移除</n-text>
          </div>
          <n-text v-if="!t3Items.length" depth="3" class="ci-empty">无伏笔</n-text>
        </div>
      </n-collapse-item>

      <!-- 5. 角色信息（本章出场角色列表 + 档案链接） -->
      <n-collapse-item name="characters">
        <template #header>
          <span class="ci-section-title">角色信息</span>
          <n-tag size="tiny" :bordered="false" round class="ci-count-tag">{{ characters.length }}</n-tag>
        </template>
        <template #header-extra>
          <n-button size="tiny" quaternary @click.stop="lockAllCharacters">{{ allCharactersLocked ? '解锁全部' : '锁定全部' }}</n-button>
        </template>
        <div class="ci-section-body">
          <div v-for="char in characters" :key="char.id" class="ci-char-row">
            <span class="ci-lock-icon" :class="{ locked: char.locked }" @click="toggleCharLock(char)" :title="char.locked ? '已锁定' : '未锁定'">{{ char.locked ? '🔒' : '🔓' }}</span>
            <n-text class="ci-char-name">{{ char.name }}</n-text>
            <div class="ci-slider-wrap">
              <n-slider
                :model-value="char.weight"
                :min="0"
                :max="1"
                :step="0.1"
                :format-tooltip="(v: number) => v.toFixed(1)"
                @update:value="(v: number) => setCharWeight(char, v)"
              />
            </div>
            <n-text depth="3" class="ci-char-weight">{{ char.weight.toFixed(1) }}</n-text>
          </div>
          <n-text v-if="!characters.length" depth="3" class="ci-empty">本章无出场角色</n-text>
        </div>
      </n-collapse-item>

      <!-- 6. 规则（命中的 Global/Project/File 规则 + 临时注入） -->
      <n-collapse-item name="rules">
        <template #header>
          <span class="ci-section-title">规则</span>
          <n-tag size="tiny" :bordered="false" round class="ci-count-tag">{{ rules.length + injectedRules.length }}</n-tag>
        </template>
        <div class="ci-section-body">
          <div v-for="(rule, idx) in rules" :key="`rule-${idx}`" class="ci-rule-row">
            <n-tag size="tiny" :bordered="false" type="info" round>命中</n-tag>
            <n-text class="ci-rule-text">{{ rule }}</n-text>
          </div>
          <div v-for="(rule, idx) in injectedRules" :key="`inj-${idx}`" class="ci-rule-row ci-rule-row--injected">
            <n-tag size="tiny" :bordered="false" type="warning" round>注入</n-tag>
            <n-text class="ci-rule-text">{{ rule }}</n-text>
            <n-button size="tiny" quaternary type="error" @click="removeInjectedRule(idx)" class="ci-item-remove">✕</n-button>
          </div>
          <div v-if="newRuleExpanded" class="ci-rule-input">
            <n-input
              v-model:value="newRuleText"
              type="textarea"
              placeholder="输入临时规则..."
              size="small"
              :autosize="{ minRows: 2, maxRows: 4 }"
            />
            <div class="ci-rule-input-actions">
              <n-button size="tiny" type="primary" @click="onAddRule" :disabled="!newRuleText.trim()">添加</n-button>
              <n-button size="tiny" @click="newRuleExpanded = false">取消</n-button>
            </div>
          </div>
          <n-button v-else size="tiny" quaternary @click="newRuleExpanded = true" class="ci-add-rule-btn">+ 临时注入规则</n-button>
        </div>
      </n-collapse-item>

      <!-- 7. 维度（境界/势力/地理等标签） -->
      <n-collapse-item name="dimensions">
        <template #header>
          <span class="ci-section-title">维度</span>
          <n-tag size="tiny" :bordered="false" round class="ci-count-tag">{{ dimensions.length }}</n-tag>
        </template>
        <div class="ci-section-body">
          <div class="ci-dim-wrap">
            <n-tag v-for="dim in dimensions" :key="dim" size="small" round class="ci-dim-tag">{{ dim }}</n-tag>
            <n-text v-if="!dimensions.length" depth="3" class="ci-empty">无维度</n-text>
          </div>
        </div>
      </n-collapse-item>

      <!-- 8. 完整 Prompt 预览 -->
      <n-collapse-item name="prompt">
        <template #header>
          <span class="ci-section-title">完整 Prompt</span>
        </template>
        <template #header-extra>
          <n-button size="tiny" quaternary @click.stop="copyPrompt">复制</n-button>
        </template>
        <div class="ci-section-body">
          <div class="ci-prompt-box">{{ fullPrompt }}</div>
        </div>
      </n-collapse-item>
    </n-collapse>

    <!-- 底部操作栏 -->
    <div class="ci-footer">
      <n-button type="primary" size="small" block @click="onRegenerate" :disabled="!novelId || !chapterNum">
        <template #icon><span style="font-size:12px">▶</span></template>
        以当前上下文重新生成
      </n-button>
      <div class="ci-footer-row">
        <n-button size="small" block @click="onSaveConfig" :loading="saving" :disabled="!novelId || !chapterNum">💾 保存配置</n-button>
        <n-button size="small" block @click="onSaveSnapshot" :loading="saving" :disabled="!novelId">📸 快照</n-button>
      </div>
    </div>

    <!-- 快照对话框 -->
    <n-modal v-model:show="snapshotModalShow" preset="dialog" title="保存为上下文快照">
      <n-input v-model:value="snapshotLabel" placeholder="快照标签（如：第3章-高潮前夜）" />
      <template #action>
        <n-button @click="snapshotModalShow = false">取消</n-button>
        <n-button type="primary" @click="confirmSaveSnapshot" :loading="saving">保存</n-button>
      </template>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, toRef } from 'vue'
import { useContextInspector } from '../../composables/useContextInspector'
import { useToast } from '../../composables/useToast'

// ── Props ──
const props = defineProps<{
  novelId?: string
  chapterNum?: number
}>()

const emit = defineEmits<{
  (e: 'regenerate', payload: { novelId: string; chapterNum: number }): void
  (e: 'save-snapshot', payload: { snapshotId: string }): void
}>()

// ── Composable ──
const novelIdRef = toRef(props, 'novelId')
const chapterNumRef = toRef(props, 'chapterNum')
const {
  loading,
  saving,
  error,
  items,
  characters,
  rules,
  dimensions,
  injectedRules,
  fullPrompt,
  loadContext,
  saveConfig,
  saveSnapshot,
  toggleLock,
  toggleRemove,
  toggleCharLock,
  setCharWeight,
  addInjectedRule,
  removeInjectedRule,
  lockAllItems,
  lockAllCharacters,
} = useContextInspector({ novelId: novelIdRef, chapterNum: chapterNumRef })

const toast = useToast()

// ── 派生：按层级分组 ──
const t0Items = computed(() => items.value.filter(i => i.layer === 't0'))
const t1Items = computed(() => items.value.filter(i => i.layer === 't1'))
const t2Items = computed(() => items.value.filter(i => i.layer === 't2'))
const t3Items = computed(() => items.value.filter(i => i.layer === 't3'))

const allT0Locked = computed(() => t0Items.value.length > 0 && t0Items.value.every(i => i.locked))
const allT1Locked = computed(() => t1Items.value.length > 0 && t1Items.value.every(i => i.locked))
const allT2Locked = computed(() => t2Items.value.length > 0 && t2Items.value.every(i => i.locked))
const allT3Locked = computed(() => t3Items.value.length > 0 && t3Items.value.every(i => i.locked))
const allCharactersLocked = computed(() => characters.value.length > 0 && characters.value.every(c => c.locked))

// ── 默认展开 ──
const defaultExpanded = ['t0', 't1', 't2', 't3', 'characters', 'rules', 'dimensions', 'prompt']

// ── 临时规则注入 ──
const newRuleExpanded = ref(false)
const newRuleText = ref('')

function onAddRule() {
  const text = newRuleText.value.trim()
  if (!text) return
  addInjectedRule(text)
  newRuleText.value = ''
  newRuleExpanded.value = false
  toast.success('已注入规则')
}

// ── 复制 Prompt ──
async function copyPrompt() {
  try {
    await navigator.clipboard.writeText(fullPrompt.value)
    toast.success('Prompt 已复制')
  } catch {
    const ta = document.createElement('textarea')
    ta.value = fullPrompt.value
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
    toast.success('Prompt 已复制')
  }
}

// ── 底部操作 ──
function onRegenerate() {
  if (!props.novelId || !props.chapterNum) return
  emit('regenerate', { novelId: props.novelId, chapterNum: props.chapterNum })
}

async function onSaveConfig() {
  const ok = await saveConfig()
  if (ok) toast.success('配置已保存')
  else if (error.value) toast.error(error.value)
}

// ── 快照对话框 ──
const snapshotModalShow = ref(false)
const snapshotLabel = ref('')

function onSaveSnapshot() {
  snapshotLabel.value = `第${props.chapterNum || '?'}章快照 ${new Date().toLocaleString('zh-CN')}`
  snapshotModalShow.value = true
}

async function confirmSaveSnapshot() {
  const res = await saveSnapshot(snapshotLabel.value)
  if (res) {
    toast.success(`快照已保存：${res.snapshot_id}`)
    emit('save-snapshot', { snapshotId: res.snapshot_id })
    snapshotModalShow.value = false
  } else if (error.value) {
    toast.error(error.value)
  }
}
</script>

<style scoped>
/* ── 根容器 ── */
.ci-root {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-surface);
  flex-shrink: 0;
}

/* ── 顶部状态条 ── */
.ci-status-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 10px;
  border-bottom: 1px solid var(--shuxia-border);
  flex-shrink: 0;
}

.ci-status-text {
  font-size: 11px;
}

/* ── Collapse 区域 ── */
.ci-collapse {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

/* ── Section 标题 ── */
.ci-section-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
}

.ci-count-tag {
  margin-left: 6px;
}

/* ── Section body ── */
.ci-section-body {
  padding: 4px 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

/* ── 通用条目行（T0/T1/T2/T3） ── */
.ci-item-row {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 2px 0;
}

.ci-item-row--removed {
  opacity: 0.4;
}

.ci-item-text {
  font-size: 12px;
  line-height: 1.5;
  flex: 1;
  min-width: 0;
  word-break: break-word;
}

.ci-item-remove {
  flex-shrink: 0;
}

.ci-removed-tag {
  font-size: 10px;
  flex-shrink: 0;
}

.ci-empty {
  font-size: 11px;
  padding: 4px 0;
}

/* ── 锁定图标 ── */
.ci-lock-icon {
  cursor: pointer;
  font-size: 13px;
  opacity: 0.7;
  transition: opacity var(--shuxia-transition-fast);
  flex-shrink: 0;
  user-select: none;
}
.ci-lock-icon:hover { opacity: 1; }
.ci-lock-icon.locked { opacity: 1; }

/* ── 角色行 ── */
.ci-char-row {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 0;
}

.ci-char-name {
  font-size: 12px;
  flex-shrink: 0;
  min-width: 50px;
  max-width: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ci-slider-wrap {
  flex: 1;
  min-width: 0;
  padding: 0 4px;
}

.ci-char-weight {
  font-size: 11px;
  min-width: 28px;
  text-align: right;
  flex-shrink: 0;
}

/* ── 规则行 ── */
.ci-rule-row {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 2px 0;
}

.ci-rule-row--injected {
  background: var(--shuxia-bg-muted);
  padding: 4px 6px;
  border-radius: var(--shuxia-radius-sm);
}

.ci-rule-text {
  font-size: 12px;
  line-height: 1.5;
  flex: 1;
  min-width: 0;
  word-break: break-word;
}

/* ── 临时规则注入 ── */
.ci-rule-input {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 4px 0;
}

.ci-rule-input-actions {
  display: flex;
  gap: 6px;
  justify-content: flex-end;
}

.ci-add-rule-btn {
  margin-top: 2px;
}

/* ── 维度标签 ── */
.ci-dim-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: 4px 0;
}

.ci-dim-tag {
  font-size: 11px;
}

/* ── Prompt 文本框 ── */
.ci-prompt-box {
  font-size: 11px;
  font-family: var(--shuxia-font-mono);
  line-height: 1.6;
  color: var(--shuxia-text-secondary);
  background: var(--shuxia-bg-muted);
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm);
  padding: 10px;
  white-space: pre-wrap;
  max-height: 320px;
  overflow-y: auto;
}

/* ── 底部操作栏 ── */
.ci-footer {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px 12px;
  border-top: 1px solid var(--shuxia-border);
  flex-shrink: 0;
}

.ci-footer-row {
  display: flex;
  gap: 6px;
}

/* ── Deep 覆盖 naive-ui collapse 样式 ── */
:deep(.n-collapse-item__header) {
  padding: 6px 10px;
  font-size: 12px;
}

:deep(.n-collapse-item__content-inner) {
  padding: 4px 10px 8px;
}
</style>
