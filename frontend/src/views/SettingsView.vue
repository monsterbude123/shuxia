<template>
  <div class="page">
    <div class="page-head">
      <div class="head-left">
        <h2>设置</h2>
        <n-text depth="3">外观主题、数据目录与应用信息</n-text>
      </div>
    </div>

    <n-space vertical :size="20" style="margin-top:20px">
      <!-- 外观 -->
      <n-card segmented size="medium" class="settings-card">
        <template #header>
          <n-space align="center" :size="8">
            <n-icon :size="20" color="var(--shuxia-accent)"><PaletteIcon /></n-icon>
            <span class="card-title">外观</span>
          </n-space>
        </template>
        <n-space vertical :size="16">
          <div>
            <n-text depth="2" class="sec-label">主题模式</n-text>
            <n-text depth="3" class="sec-desc">选择界面配色方案</n-text>
            <n-radio-group :value="ui.theme" @update:value="ui.setTheme" name="theme" style="margin-top: 10px">
              <n-space :size="12">
                <n-radio value="light">☀ 浅色</n-radio>
                <n-radio value="dark">🌙 深色</n-radio>
                <n-radio value="system">💻 跟随系统</n-radio>
                <n-radio value="anchor">⚓ 暗金·锚点</n-radio>
              </n-space>
            </n-radio-group>
          </div>
          <n-divider style="margin:4px 0" />
          <div>
            <n-text depth="2" class="sec-label">字体大小</n-text>
            <n-text depth="3" class="sec-desc">调整全局字体显示比例</n-text>
            <n-radio-group :value="ui.fontSize" @update:value="ui.setFontSize" name="fontSize" style="margin-top: 10px">
              <n-space :size="12">
                <n-radio value="small">小 (13px)</n-radio>
                <n-radio value="normal">中 (14px)</n-radio>
                <n-radio value="large">大 (16px)</n-radio>
              </n-space>
            </n-radio-group>
          </div>
        </n-space>
      </n-card>

      <!-- 数据目录 -->
      <n-card segmented size="medium" class="settings-card">
        <template #header>
          <n-space align="center" :size="8">
            <n-icon :size="20" color="var(--shuxia-accent)"><FolderIcon /></n-icon>
            <span class="card-title">数据目录</span>
          </n-space>
        </template>
        <n-text depth="3" class="sec-desc" style="margin-bottom:10px; display:block">
          亚文化包存储位置。更改后已有数据将自动迁移至新路径。
        </n-text>
        <n-space align="center">
          <n-input-group>
            <n-input v-model:value="dataDir" placeholder="输入数据目录路径" style="flex:1" />
            <n-button type="primary" @click="saveDataDir" :loading="saving">
              <template #icon><n-icon :size="16"><SaveIcon /></n-icon></template>
              保存
            </n-button>
          </n-input-group>
        </n-space>
        <n-text v-if="saveResult" :type="saveResult.success ? 'success' : 'error'" depth="2" style="margin-top:10px; display:block">
          {{ saveResult.message }}
        </n-text>
      </n-card>

      <!-- AI 配置 -->
      <n-card segmented size="medium" class="settings-card">
        <template #header>
          <n-space align="center" :size="8">
            <n-icon :size="20" color="var(--shuxia-accent)"><CpuIcon /></n-icon>
            <span class="card-title">AI 配置</span>
            <n-tag v-if="aiConfigured" type="success" size="small" :bordered="false">全部已配置</n-tag>
            <n-tag v-else type="error" size="small" :bordered="false">待配置</n-tag>
          </n-space>
        </template>
        <n-text depth="3" class="sec-desc" style="margin-bottom:12px; display:block">
          优先级：数据库 > 环境变量。API Key 仅显示前 4 位。
        </n-text>
        <n-table :single-line="false" size="small" class="ai-table">
          <thead>
            <tr>
              <th>配置项</th>
              <th>来源</th>
              <th>当前值</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in aiItems" :key="item.key">
              <td class="td-label">{{ item.label }}</td>
              <td>
                <n-tag size="tiny" :type="item.source === 'database' ? 'info' : item.source === 'env' ? 'warning' : 'default'" :bordered="false">
                  {{ item.source === 'database' ? '数据库' : item.source === 'env' ? '环境变量' : '未设置' }}
                </n-tag>
              </td>
              <td>
                <n-text :depth="item.configured ? 2 : 3" class="td-val">{{ item.display_value || '—' }}</n-text>
              </td>
              <td>
                <n-tag size="tiny" :type="item.configured ? 'success' : 'error'" :bordered="false">
                  {{ item.configured ? '已配置' : '未配置' }}
                </n-tag>
              </td>
            </tr>
          </tbody>
        </n-table>
        <n-divider style="margin:12px 0" />
        <n-space align="center">
          <n-button size="small" quaternary @click="showAiEdit = !showAiEdit">
            {{ showAiEdit ? '收起编辑' : '编辑配置' }}
          </n-button>
          <n-button size="small" :loading="aiTesting" @click="testAiConnection">
            <template #icon><n-icon :size="14"><ActivityIcon /></n-icon></template>
            测试连接
          </n-button>
        </n-space>
        <n-alert v-if="aiTestResult" :type="aiTestOk ? 'success' : 'warning'" size="small" style="margin-top:10px" :bordered="false">
          <n-space vertical :size="4">
            <n-text :type="aiTestResult.llm_ok ? 'success' : 'error'">
              大模型：{{ aiTestResult.llm_message }}
            </n-text>
            <n-text :type="aiTestResult.embedding_ok ? 'success' : 'error'">
              Embedding：{{ aiTestResult.embedding_message }}
            </n-text>
          </n-space>
        </n-alert>
        <n-space v-if="showAiEdit" vertical :size="12" style="margin-top:12px">
          <n-input v-model:value="aiForm.llm_api_key" placeholder="LLM API Key" />
          <n-input v-model:value="aiForm.llm_base_url" placeholder="LLM Base URL" />
          <n-input v-model:value="aiForm.llm_model" placeholder="LLM Model" />
          <n-input v-model:value="aiForm.embedding_api_key" placeholder="Embedding API Key" />
          <n-input v-model:value="aiForm.embedding_base_url" placeholder="Embedding Base URL" />
          <n-input v-model:value="aiForm.embedding_model" placeholder="Embedding Model" />
          <n-button type="primary" size="small" @click="saveAiConfig" :loading="aiSaving">
            <template #icon><n-icon :size="14"><SaveIcon /></n-icon></template>
            保存到数据库
          </n-button>
          <n-text v-if="aiSaveMsg" :type="aiSaveOk ? 'success' : 'error'" depth="2">{{ aiSaveMsg }}</n-text>
        </n-space>
      </n-card>

            <!-- 评分配置 -->
      <n-card segmented size="medium" class="settings-card">
        <template #header>
          <n-space align="center" :size="8">
            <n-icon :size="20" color="var(--shuxia-accent)"><Target /></n-icon>
            <span class="card-title">评分配置</span>
          </n-space>
        </template>
        <n-text depth="3" class="sec-desc" style="margin-bottom:12px; display:block">
          控制写作评估的评分阈值。修改后新评估立即生效。
        </n-text>
        <n-grid cols="3" x-gap="16" y-gap="12">
          <n-gi>
            <n-text depth="2" class="sec-label">六维通过阈值</n-text>
            <n-input-number v-model:value="scoreThresholds.evaluatePass" :min="0" :max="100" :step="5" style="width:100%">
              <template #suffix>分</template>
            </n-input-number>
            <n-text depth="3" style="font-size:10px">默认 70。维度低于此分数将被标记为 FAIL。</n-text>
          </n-gi>
          <n-gi>
            <n-text depth="2" class="sec-label">修正轮次上限</n-text>
            <n-input-number v-model:value="scoreThresholds.revisionMax" :min="1" :max="20" :step="1" style="width:100%">
              <template #suffix>轮</template>
            </n-input-number>
            <n-text depth="3" style="font-size:10px">默认 5。达到上限后转为人工介入。</n-text>
          </n-gi>
          <n-gi>
            <n-text depth="2" class="sec-label">伏笔回收率门禁</n-text>
            <n-input-number v-model:value="scoreThresholds.foreshadowRate" :min="0" :max="100" :step="5" style="width:100%">
              <template #suffix>%</template>
            </n-input-number>
            <n-text depth="3" style="font-size:10px">默认 90%。低于此比例将触发警告。</n-text>
          </n-gi>
        </n-grid>
        <n-button size="small" type="primary" @click="saveScoreThresholds" :loading="scoreSaving" style="margin-top:12px">
          <template #icon><n-icon :size="14"><Save /></n-icon></template>
          保存
        </n-button>
        <n-text v-if="scoreSaveMsg" :type="scoreSaveOk ? 'success' : 'error'" depth="2" style="margin-left:10px">{{ scoreSaveMsg }}</n-text>
      </n-card>

      <!-- 世界观设定 -->
      <n-card segmented size="medium" class="settings-card">
        <template #header>
          <n-space align="center" :size="8">
            <n-icon :size="20" color="var(--shuxia-accent)"><GlobeIcon /></n-icon>
            <span class="card-title">世界观设定</span>
          </n-space>
        </template>
        <n-text depth="3" class="sec-desc" style="margin-bottom:10px; display:block">
          编辑已创建 Novel 的宪法公理、文风约定和世界观信息。
        </n-text>
        <n-space align="center" style="margin-bottom:12px">
          <n-select v-model:value="worldNovelId" :options="novelOptions" placeholder="选择一个 Novel" style="width:260px" filterable />
          <n-button size="small" @click="worldNovelId && loadWorldContext(worldNovelId)" :loading="worldLoading" :disabled="!worldNovelId">加载</n-button>
        </n-space>
        <div v-if="worldNovelId">
          <n-text depth="2" class="sec-label">禁忌词 / 宪法公理（每行一条）</n-text>
          <n-input v-model:value="worldForm.taboos" type="textarea" :autosize="{ minRows: 3, maxRows: 8 }" placeholder="每行一条禁忌规则" style="margin-bottom:10px" />
          <n-text depth="2" class="sec-label">文风约定 (JSON)</n-text>
          <n-input v-model:value="worldForm.style" type="textarea" :autosize="{ minRows: 3, maxRows: 8 }" placeholder='{"tone": "严肃", "pov": "第三人称"}' style="margin-bottom:10px;font-family:monospace;font-size:12px" />
          <n-text depth="2" class="sec-label">世界观信息 (JSON)</n-text>
          <n-input v-model:value="worldForm.worldInfo" type="textarea" :autosize="{ minRows: 3, maxRows: 12 }" placeholder='{"faction": [{"title": "万象宗", "summary": "..."}]}' style="margin-bottom:10px;font-family:monospace;font-size:12px" />
          <n-button type="primary" size="small" @click="saveWorldSettings" :loading="worldSaving">
            <template #icon><n-icon :size="14"><SaveIcon /></n-icon></template>
            保存
          </n-button>
          <n-text v-if="worldSaveMsg" :type="worldSaveOk ? 'success' : 'error'" depth="2" style="margin-left:10px">{{ worldSaveMsg }}</n-text>
        </div>
      </n-card>

      <!-- 关于 -->
      <n-card segmented size="medium" class="settings-card">
        <template #header>
          <n-space align="center" :size="8">
            <n-icon :size="20" color="var(--shuxia-accent)"><InfoIcon /></n-icon>
            <span class="card-title">关于</span>
          </n-space>
        </template>
        <n-descriptions label-placement="left" :column="1" size="small" class="about-desc">
          <n-descriptions-item label="产品">
            <n-text strong>书侠 ShuXia</n-text>
            <n-tag size="small" :bordered="false" type="info" style="margin-left:8px">{{ appStore.versionLabel }}</n-tag>
          </n-descriptions-item>
          <n-descriptions-item label="前端">
            <n-text depth="2">Vue 3 + Naive UI + Pinia + TypeScript</n-text>
          </n-descriptions-item>
          <n-descriptions-item label="后端">
            <n-text depth="2">Python FastAPI + SQLite + LangGraph</n-text>
          </n-descriptions-item>
          <n-descriptions-item label="引擎">
            <n-text depth="2">写作管线 · 章节编排 · 知识图谱</n-text>
          </n-descriptions-item>
        </n-descriptions>
      </n-card>
    </n-space>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch, computed } from 'vue'
import { NIcon } from 'naive-ui'
import { Palette, FolderOpen, Save, Info, Cpu, Globe, Target, Activity } from 'lucide-vue-next'
import { useUIStore } from '../stores/ui'
import { useAppStore } from '../stores/app'
import api from '../api/client'
import * as writingApi from '../api/writing'

const PaletteIcon = Palette
const FolderIcon = FolderOpen
const SaveIcon = Save
const InfoIcon = Info
const CpuIcon = Cpu
const GlobeIcon = Globe
const ActivityIcon = Activity

interface AiTestResult {
  llm_ok: boolean
  llm_message: string
  embedding_ok: boolean
  embedding_message: string
}

const ui = useUIStore()
const appStore = useAppStore()
const dataDir = ref('')
const saving = ref(false)
const saveResult = ref<{ success: boolean; message: string } | null>(null)

async function loadDataDir() {
  try {
    const resp = await api.get("/settings")
    if (resp.data?.data_dir) dataDir.value = resp.data.data_dir
  } catch { /* silent */ }
}

async function saveDataDir() {
  if (!dataDir.value.trim()) { saveResult.value = { success: false, message: "请输入有效路径" }; return }
  saving.value = true
  saveResult.value = null
  try {
    await api.patch("/settings", { data_dir: dataDir.value })
    saveResult.value = { success: true, message: "已保存" }
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    saveResult.value = { success: false, message: err.response?.data?.detail || "保存失败" }
  } finally { saving.value = false }
}

// ── AI 配置 ──
interface AiStatusItem {
  key: string; env_key: string; label: string
  configured: boolean; source: string; display_value: string
}
const aiItems = ref<AiStatusItem[]>([])
const aiConfigured = ref(false)
const showAiEdit = ref(false)
const aiSaving = ref(false)
const aiSaveOk = ref(false)
const aiSaveMsg = ref('')
const aiTesting = ref(false)
const aiTestResult = ref<AiTestResult | null>(null)
const aiTestOk = computed(() => {
  if (!aiTestResult.value) return false
  return aiTestResult.value.llm_ok && aiTestResult.value.embedding_ok
})
const aiForm = reactive({
  llm_api_key: '', llm_base_url: '', llm_model: '',
  embedding_api_key: '', embedding_base_url: '', embedding_model: '',
})

async function loadAiStatus() {
  try {
    const resp = await api.get("/settings/ai-status")
    aiItems.value = resp.data?.items || []
    aiConfigured.value = resp.data?.all_configured || false
  } catch { /* silent */ }
}

async function saveAiConfig() {
  aiSaving.value = true; aiSaveMsg.value = ''
  try {
    await api.patch("/settings", { ...aiForm })
    aiSaveOk.value = true; aiSaveMsg.value = '已保存到数据库'
    await loadAiStatus()
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    aiSaveOk.value = false; aiSaveMsg.value = err.response?.data?.detail || '保存失败'
  } finally { aiSaving.value = false }
}

async function testAiConnection() {
  aiTesting.value = true
  aiTestResult.value = null
  try {
    const { data } = await api.post('/settings/ai-test')
    aiTestResult.value = data
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    aiTestResult.value = {
      llm_ok: false,
      llm_message: err.response?.data?.detail || '请求失败',
      embedding_ok: false,
      embedding_message: '请求失败',
    }
  } finally { aiTesting.value = false }
}

// ── 世界观设定 ──
const worldNovelId = ref<string | null>(null)
const worldLoading = ref(false)
const worldSaving = ref(false)
const worldSaveOk = ref(false)
// ── 评分配置 ──
const scoreThresholds = reactive({
  evaluatePass: 70,
  revisionMax: 5,
  foreshadowRate: 90,
})
const scoreSaving = ref(false)
const scoreSaveOk = ref(false)
const scoreSaveMsg = ref('')

async function saveScoreThresholds() {
  scoreSaving.value = true
  try {
    await api.patch('/settings', {
      evaluate_pass_threshold: String(scoreThresholds.evaluatePass),
      revision_max: String(scoreThresholds.revisionMax),
      foreshadow_rate_gate: String(scoreThresholds.foreshadowRate),
    })
    scoreSaveOk.value = true
    scoreSaveMsg.value = '评分配置已保存'
  } catch (e: any) {
    scoreSaveOk.value = false
    scoreSaveMsg.value = e?.response?.data?.detail || '保存失败'
  } finally { scoreSaving.value = false }
}

const worldSaveMsg = ref('')
const novelOptions = ref<{ label: string; value: string }[]>([])
const worldForm = reactive({ taboos: '', style: '', worldInfo: '' })

async function loadNovelOptions() {
  try { const r = await writingApi.listNovels(); novelOptions.value = (r.data.novels || []).map((n: any) => ({ label: n.title, value: n.id })) }
  catch { /* ignore */ }
}

async function loadWorldContext(novelId: string) {
  worldLoading.value = true; worldSaveMsg.value = ''
  try {
    const { data } = await writingApi.getNovelContext(novelId)
    const taboos = data.taboos
    worldForm.taboos = Array.isArray(taboos) ? taboos.join('\n') : (typeof taboos === 'string' ? taboos : '')
    worldForm.style = typeof data.style_convention === 'object' ? JSON.stringify(data.style_convention, null, 2) : (data.style_convention || '{}')
    worldForm.worldInfo = typeof data.world_info === 'object' ? JSON.stringify(data.world_info, null, 2) : (data.world_info || '{}')
  } catch { worldSaveMsg.value = '加载失败' }
  finally { worldLoading.value = false }
}

async function saveWorldSettings() {
  if (!worldNovelId.value) return
  worldSaving.value = true; worldSaveMsg.value = ''
  try {
    let taboosArr: any = []
    try { taboosArr = worldForm.taboos.trim() ? JSON.parse(worldForm.taboos) : [] } catch { taboosArr = worldForm.taboos.split('\n').filter(Boolean) }
    let styleObj: any = {}
    try { styleObj = worldForm.style.trim() ? JSON.parse(worldForm.style) : {} } catch { styleObj = { raw: worldForm.style } }
    let worldObj: any = {}
    try { worldObj = worldForm.worldInfo.trim() ? JSON.parse(worldForm.worldInfo) : {} } catch { worldObj = { raw: worldForm.worldInfo } }
    await api.patch('/writing/novels/' + worldNovelId.value, {
      taboos: taboosArr,
      style_convention: styleObj,
      world_info: worldObj,
    })
    worldSaveOk.value = true; worldSaveMsg.value = '已保存'
  } catch (e: any) { worldSaveOk.value = false; worldSaveMsg.value = e?.response?.data?.detail || '保存失败' }
  finally { worldSaving.value = false }
}

watch(worldNovelId, (id) => { if (id) loadWorldContext(id) })
onMounted(() => { loadDataDir(); loadAiStatus(); loadNovelOptions() })
</script>

<style scoped>
.page { padding: var(--shuxia-space-xl); max-width: 720px; margin: 0 auto; }
.page-head { margin-bottom: 4px; display: flex; align-items: flex-end; justify-content: space-between; }
.head-left h2 { margin: 0 0 4px; font-family: var(--shuxia-font-heading); font-size: 24px; }
.card-title { font-weight: 600; font-size: 14px; color: var(--shuxia-text-primary); }
.sec-label { font-size: 13px; font-weight: 500; }
.sec-desc { font-size: 12px; display: block; margin-top: 2px; }
.settings-card {
  transition: transform var(--shuxia-transition-fast), box-shadow var(--shuxia-transition-fast);
  border: 1px solid var(--shuxia-border);
}
.settings-card:hover { transform: translateY(-1px); box-shadow: var(--shuxia-shadow-md); }
.about-desc :deep(.n-descriptions-table-header) { width: 60px; }
</style>
