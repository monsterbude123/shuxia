<template>
  <div class="model-settings">
    <h1 class="page-title">模型配置</h1>

    <n-spin v-if="loading" size="medium" class="loading-spin" />

    <div v-else-if="errorMsg" class="error-state">
      <p class="error-text">{{ errorMsg }}</p>
      <n-button type="primary" @click="loadModels">重试</n-button>
    </div>

    <div v-else-if="models.length === 0" class="empty-state">
      <p>暂无模型配置</p>
    </div>

    <template v-else>
      <n-space vertical :size="16">
        <n-card
          v-for="model in models"
          :key="model.id"
          :class="['model-card', { 'model-card--default': model.is_default }]"
        >
          <div class="model-card-header">
            <div class="model-info">
              <span class="model-name">{{ model.name }}</span>
              <n-tag size="small" :bordered="false">{{ model.provider }}</n-tag>
              <n-tag v-if="model.is_default" size="small" type="info" :bordered="false">默认</n-tag>
            </div>
            <n-space :size="8">
              <n-button
                size="small"
                :loading="testing[model.id]"
                @click="testModel(model)"
              >
                测试连接
              </n-button>
              <n-button
                v-if="!model.is_default"
                size="small"
                secondary
                @click="setDefault(model.id)"
              >
                设为默认
              </n-button>
            </n-space>
          </div>
          <div class="model-card-body">
            <n-input
              :type="showKeys[model.id] ? 'text' : 'password'"
              :value="apiKeys[model.id] || ''"
              :placeholder="model.has_api_key ? '••••••••（已设置）' : '输入 API Key'"
              clearable
              @update:value="(v: string) => apiKeys[model.id] = v"
            >
              <template #suffix>
                <n-button
                  text
                  size="tiny"
                  @click="showKeys[model.id] = !showKeys[model.id]"
                >
                  {{ showKeys[model.id] ? '隐藏' : '显示' }}
                </n-button>
              </template>
            </n-input>
          </div>
          <div v-if="testResults[model.id]" class="model-test-result" :class="testResults[model.id]!.success ? 'result-success' : 'result-fail'">
            {{ testResults[model.id]!.success ? '✓ 连接成功' : '✗ 连接失败: ' + (testResults[model.id]!.error || '未知错误') }}
          </div>
        </n-card>
      </n-space>

      <div class="save-bar">
        <n-button type="primary" :loading="saving" @click="saveAll">
          保存全部
        </n-button>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { NButton, NInput, NSpin, NCard, NSpace, NTag } from 'naive-ui'
import api from '@/api/client'

interface ModelInfo {
  id: string
  name: string
  provider: string
  has_api_key: boolean
  base_url: string
  is_default: boolean
}

interface TestResult {
  success: boolean
  error?: string
}

const models = ref<ModelInfo[]>([])
const loading = ref(true)
const errorMsg = ref('')
const apiKeys = ref<Record<string, string>>({})
const testing = ref<Record<string, boolean>>({})
const saving = ref(false)
const showKeys = ref<Record<string, boolean>>({})
const testResults = ref<Record<string, TestResult>>({})

async function loadModels() {
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await api.get<ModelInfo[]>('/v1/settings/models')
    models.value = res.data
  } catch {
    errorMsg.value = '加载模型配置失败'
  } finally {
    loading.value = false
  }
}

async function testModel(model: ModelInfo) {
  testing.value[model.id] = true
  testResults.value[model.id] = undefined as unknown as TestResult
  try {
    await api.post('/v1/settings/models/test', {
      model_id: model.id,
      api_key: apiKeys.value[model.id] || '',
    })
    testResults.value[model.id] = { success: true }
  } catch (err: unknown) {
    const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message
      || (err as { message?: string })?.message
      || '连接失败'
    testResults.value[model.id] = { success: false, error: msg }
  } finally {
    testing.value[model.id] = false
  }
}

async function setDefault(modelId: string) {
  try {
    await api.put(`/v1/settings/models/${modelId}`, { is_default: true })
    await loadModels()
  } catch {
    // 全局错误处理器已处理
  }
}

async function saveAll() {
  saving.value = true
  try {
    for (const model of models.value) {
      const key = apiKeys.value[model.id]
      if (key !== undefined && key !== '') {
        await api.put(`/v1/settings/models/${model.id}`, { api_key: key })
      }
    }
    await loadModels()
  } finally {
    saving.value = false
  }
}

onMounted(loadModels)
</script>

<style scoped>
.model-settings {
  max-width: 800px;
  margin: 0 auto;
  padding: 24px;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 24px;
  color: var(--shuxia-text-primary);
}

.loading-spin {
  display: flex;
  justify-content: center;
  padding: 60px 0;
}

.error-state,
.empty-state {
  text-align: center;
  padding: 60px 0;
  color: var(--shuxia-text-muted);
}

.error-text {
  color: var(--shuxia-error);
  margin-bottom: 12px;
}

.model-card {
  border: 1px solid var(--shuxia-border);
  transition: border-color var(--shuxia-transition-fast);
}

.model-card--default {
  border-color: var(--shuxia-accent);
  background: var(--shuxia-accent-soft);
}

.model-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.model-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.model-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--shuxia-text-primary);
}

.model-card-body {
  margin-bottom: 4px;
}

.model-test-result {
  margin-top: 8px;
  font-size: 12px;
  padding: 4px 8px;
  border-radius: var(--shuxia-radius-xs);
}

.result-success {
  color: var(--shuxia-success);
  background: color-mix(in srgb, var(--shuxia-success) 10%, transparent);
}

.result-fail {
  color: var(--shuxia-error);
  background: color-mix(in srgb, var(--shuxia-error) 10%, transparent);
}

.save-bar {
  margin-top: 24px;
  display: flex;
  justify-content: flex-end;
}
</style>
