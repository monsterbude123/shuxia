<template>
  <div class="page">
    <div class="page-head">
      <h2>导入亚文化包</h2>
      <n-text depth="3">支持 ZIP 包和文件夹导入，兼容 PlotPilot manifest.yaml 格式</n-text>
    </div>

    <n-tabs type="segment" v-model:value="importMode" class="import-tabs" animated>
      <n-tab-pane name="zip" tab="ZIP 导入" />
      <n-tab-pane name="folder" tab="文件夹导入" />
    </n-tabs>

    <!-- ZIP 导入 -->
    <div v-if="importMode === 'zip'" class="import-area">
      <n-upload
        :multiple="false"
        accept=".zip"
        :show-file-list="false"
        @change="handleZipSelect"
      >
        <n-upload-dragger class="upload-dragger" :class="{ 'has-file': zipFileName }">
          <div class="dragger-inner">
            <div class="dragger-icon">
              <n-icon :size="48" :color="zipFileName ? 'var(--shuxia-success)' : 'var(--shuxia-accent)'">
                <UploadIcon />
              </n-icon>
            </div>
            <template v-if="!zipFileName">
              <p class="dragger-title">点击或拖拽 .zip 文件到此处</p>
              <p class="dragger-hint">支持 PlotPilot 亚文化包格式（含 manifest.yaml）</p>
            </template>
            <template v-else>
              <p class="dragger-title" style="color:var(--shuxia-success)">{{ zipFileName }}</p>
              <p class="dragger-hint">文件已选择，点击「确认导入」按钮继续</p>
            </template>
          </div>
        </n-upload-dragger>
      </n-upload>

      <n-card v-if="preview" class="preview-card" title="预览">
        <template #header-extra>
          <n-tag v-if="preview.is_duplicate" type="warning" size="small" :bordered="false" round>已存在</n-tag>
        </template>
        <n-descriptions label-placement="left" :column="2" size="small">
          <n-descriptions-item label="名称">{{ preview.name }}</n-descriptions-item>
          <n-descriptions-item label="版本">v{{ preview.version }}</n-descriptions-item>
          <n-descriptions-item label="文档数">{{ preview.entries_count }}</n-descriptions-item>
          <n-descriptions-item label="描述">{{ preview.description || '无描述' }}</n-descriptions-item>
        </n-descriptions>
        <n-alert v-if="preview.is_duplicate" type="warning" style="margin: 10px 0" :show-icon="false">
          该包已存在，导入将覆盖已有版本。
        </n-alert>
        <n-button type="primary" @click="doImport" :loading="importing" block round>
          <template #icon><n-icon :size="16"><PackagePlusIcon /></n-icon></template>
          确认导入
        </n-button>
      </n-card>
    </div>

    <!-- 文件夹导入 -->
    <div v-if="importMode === 'folder'" class="import-area">
      <n-card title="文件夹导入" size="medium" class="folder-card">
        <n-space vertical size="medium">
          <n-form-item label="文件夹路径" required>
            <n-input
              v-model:value="folderPath"
              placeholder="例如: D:\workspace\worldbuilding\"
              size="large"
              clearable
            />
          </n-form-item>
          <n-form-item label="包名（可选）">
            <n-input v-model:value="folderName" placeholder="留空使用文件夹名" clearable />
          </n-form-item>
          <n-button type="primary" @click="doFolderImport" :loading="importing" :disabled="!folderPath.trim()" block round size="large">
            <template #icon><n-icon :size="16"><FolderPlusIcon /></n-icon></template>
            导入文件夹
          </n-button>
        </n-space>
      </n-card>
    </div>

    <!-- 串行流程进行中提示（D7：extract 期间） -->
    <n-alert
      v-if="extracting"
      type="info"
      style="margin-top: 16px"
      :show-icon="true"
    >
      正在解析文档并提取到亚文化库...
    </n-alert>

    <!-- 导入结果：成功 / 含 details 的错误 / 纯 message 错误 -->
    <n-alert v-if="importResult?.success" type="success" style="margin-top: 16px" closable @close="importResult = null">
      {{ importResult.message || "导入成功" }}
    </n-alert>

    <div v-if="importResult && !importResult.success" style="margin-top: 16px">
      <n-collapse v-if="errorDetails.length > 0">
        <n-collapse-item title="导入失败详情 ({{ errorDetails.length }} 项)" name="import-errors">
          <n-space vertical :size="12">
            <n-card v-for="(d, i) in errorDetails" :key="i" size="small" :bordered="true">
              <n-descriptions label-placement="top" :column="2" size="small">
                <n-descriptions-item v-if="d.file" label="文件">{{ d.file }}</n-descriptions-item>
                <n-descriptions-item v-if="d.field" label="字段">{{ d.field }}</n-descriptions-item>
                <n-descriptions-item v-if="d.issue" label="问题" :span="2">{{ d.issue }}</n-descriptions-item>
                <n-descriptions-item v-if="d.message && !d.issue" label="信息" :span="2">{{ d.message }}</n-descriptions-item>
                <n-descriptions-item v-if="d.suggestion" label="建议" :span="2">{{ d.suggestion }}</n-descriptions-item>
                <n-descriptions-item v-if="d.type" label="类型">{{ d.type }}</n-descriptions-item>
              </n-descriptions>
            </n-card>
          </n-space>
        </n-collapse-item>
      </n-collapse>
      <n-alert v-else type="error" closable @close="importResult = null">
        {{ importResult.message || "导入失败" }}
      </n-alert>

      <!-- 失败重试按钮（spec scenario 6：网络错误 → 错误提示 + 重试按钮） -->
      <n-button
        v-if="canRetry"
        type="warning"
        style="margin-top: 12px"
        @click="onRetry"
        :loading="importing"
      >
        <template #icon><n-icon :size="16"><RetryIcon /></n-icon></template>
        重试
      </n-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from "vue"
import { useRouter } from "vue-router"
import { Upload, PackagePlus, FolderPlus, RotateCcw } from "lucide-vue-next"
import { useMessage } from "naive-ui"
import api from "../api/client"
import { extractFromPackage } from "../api/subcultureLibrary"
import { getApiErrorMessage, getApiErrorDetails } from "../api/error"
import { useCommandRegistryStore } from "../stores/commandRegistry"
import type { UploadFileInfo } from "naive-ui"

const router = useRouter()
const message = useMessage()
const UploadIcon = Upload
const PackagePlusIcon = PackagePlus
const FolderPlusIcon = FolderPlus
const RetryIcon = RotateCcw
// ── D1: 命令面板注册表（P2.4 业务页注册） ──
const commandRegistry = useCommandRegistryStore()

const importMode = ref("zip")
const preview = ref<any>(null)
const importing = ref(false)
const extracting = ref(false)
const importResult = ref<any>(null)
const errorDetails = ref<Array<Record<string, unknown>>>([])
const folderPath = ref("")
const folderName = ref("")
const zipFile = ref<File | null>(null)
const zipFileName = ref("")

/** 最近一次失败的操作（用于重试） */
const lastFailedAction = ref<"zip" | "folder" | null>(null)

/** 是否可重试（import 失败时显示重试按钮，spec scenario 6） */
const canRetry = ref(false)

async function handleZipSelect(options: { file: UploadFileInfo; fileList: UploadFileInfo[] }) {
  importResult.value = null
  preview.value = null
  zipFileName.value = ""
  zipFile.value = options.file.file || null
  if (!zipFile.value) return

  if (!zipFile.value.name.toLowerCase().endsWith(".zip")) {
    importResult.value = { success: false, message: "请选择 .zip 文件" }
    return
  }

  zipFileName.value = zipFile.value.name
  const formData = new FormData()
  formData.append("file", zipFile.value)

  try {
    const res = await api.post("/packages/import/preview", formData)
    preview.value = res.data
  } catch (e: unknown) {
    errorDetails.value = getApiErrorDetails(e) || []
    importResult.value = { success: false, message: getApiErrorMessage(e) }
  }
}

/**
 * D7 串行流程核心：import → extract → 跳库
 * 失败回退：extract 失败 → 跳 /packages/{id}（spec scenario 4）
 * 幂等：created_count=0 → 仍跳库 + "库中已有该包的条目"（spec scenario 5）
 */
async function doImport() {
  if (!zipFile.value) return
  importing.value = true
  canRetry.value = false
  const formData = new FormData()
  formData.append("file", zipFile.value)
  try {
    // 1. import
    const res = await api.post("/packages/import/zip", formData)
    const pkgId = res.data?.package?.id
    if (!pkgId) {
      // 包未创建成功 → 视为失败，不调 extract，不跳转
      importResult.value = { success: false, message: "导入成功但未返回包 ID" }
      return
    }
    // 2. extract（D7 串行：import 成功后立即触发 extract）
    extracting.value = true
    try {
      const extractRes = await extractFromPackage({ package_id: pkgId })
      const created = extractRes.data?.count ?? 0
      // 3. 跳库（spec scenario 1-2）
      importResult.value = {
        success: true,
        message: created > 0
          ? `导入成功，已提取 ${created} 个条目`
          : "导入成功，库中已有该包的条目",
      }
      if (created > 0) {
        message.success(`导入成功，已提取 ${created} 个条目`)
      } else {
        message.info("导入成功，库中已有该包的条目")
      }
      router.push(`/subculture-library?package=${pkgId}`)
    } catch (extractErr: unknown) {
      // extract 失败 → 回退到包详情（spec scenario 4）
      message.warning("导入成功但提取失败，可手动在包详情页触发")
      importResult.value = {
        success: false,
        message: "导入成功但提取失败，可手动在包详情页触发",
      }
      router.push(`/packages/${pkgId}`)
    } finally {
      extracting.value = false
    }
  } catch (e: unknown) {
    // import 失败 → 不调 extract，不跳转（spec scenario 3）
    errorDetails.value = getApiErrorDetails(e) || []
    importResult.value = { success: false, message: getApiErrorMessage(e) }
    lastFailedAction.value = "zip"
    canRetry.value = true
  } finally {
    importing.value = false
  }
}

/**
 * 文件夹导入走与 ZIP 相同的串行流程（spec scenario 2）
 */
async function doFolderImport() {
  if (!folderPath.value) return
  importing.value = true
  canRetry.value = false
  const formData = new FormData()
  formData.append("folder_path", folderPath.value)
  if (folderName.value) formData.append("name", folderName.value)
  try {
    // 1. import
    const res = await api.post("/packages/import/folder", formData)
    const pkgId = res.data?.package?.id
    if (!pkgId) {
      importResult.value = { success: false, message: "导入成功但未返回包 ID" }
      return
    }
    // 2. extract（D7 串行）
    extracting.value = true
    try {
      const extractRes = await extractFromPackage({ package_id: pkgId })
      const created = extractRes.data?.count ?? 0
      // 3. 跳库（与 ZIP 模式一致）
      importResult.value = {
        success: true,
        message: created > 0
          ? `导入成功，已提取 ${created} 个条目`
          : "导入成功，库中已有该包的条目",
      }
      if (created > 0) {
        message.success(`导入成功，已提取 ${created} 个条目`)
      } else {
        message.info("导入成功，库中已有该包的条目")
      }
      router.push(`/subculture-library?package=${pkgId}`)
    } catch (extractErr: unknown) {
      // extract 失败 → 回退到包详情（spec scenario 4）
      message.warning("导入成功但提取失败，可手动在包详情页触发")
      importResult.value = {
        success: false,
        message: "导入成功但提取失败，可手动在包详情页触发",
      }
      router.push(`/packages/${pkgId}`)
    } finally {
      extracting.value = false
    }
  } catch (e: unknown) {
    // import 失败 → 不调 extract，不跳转（spec scenario 3）
    errorDetails.value = getApiErrorDetails(e) || []
    importResult.value = { success: false, message: getApiErrorMessage(e) }
    lastFailedAction.value = "folder"
    canRetry.value = true
  } finally {
    importing.value = false
  }
}

/** 重试按钮：重新触发最近一次失败的导入流程（spec scenario 6） */
function onRetry() {
  if (lastFailedAction.value === "zip") {
    doImport()
  } else if (lastFailedAction.value === "folder") {
    doFolderImport()
  }
}

// spec L4-210 scenario "组件挂载位置" / "在导入页触发选择文件导入"（D1, P2.4）
// 导入页 onMounted 注册 1 项命令，onUnmounted 注销
onMounted(() => {
  commandRegistry.register([
    {
      id: 'import-select-file',
      label: '选择文件导入',
      category: '操作',
      keywords: ['选择', '文件', '导入', 'select', 'file', 'import'],
      icon: Upload,
      action: () => {
        // 触发 n-upload 内部隐藏的 <input type="file"> 点击
        const el = document.querySelector<HTMLInputElement>('.upload-dragger input[type="file"]')
        if (el) el.click()
      },
    },
  ])
})

onUnmounted(() => {
  // spec L4-210 scenario "组件挂载位置"（D1）— 路由切走时注销命令项
  commandRegistry.unregister(['import-select-file'])
})
</script>

<style scoped>
.page { padding: var(--shuxia-space-xl); max-width: 720px; margin: 0 auto; }
.page-head { margin-bottom: 20px; }
.page-head h2 { margin: 0 0 4px; font-family: var(--shuxia-font-heading); font-size: 24px; }
.import-tabs { margin-bottom: 20px; }
.import-area { margin-top: 8px; }
.upload-dragger {
  min-height: 200px; display: flex; align-items: center; justify-content: center;
  border: 2px dashed var(--shuxia-border); border-radius: var(--shuxia-radius-lg);
  transition: all var(--shuxia-transition-base); cursor: pointer;
}
.upload-dragger:hover { border-color: var(--shuxia-accent); background: var(--shuxia-accent-soft); }
.upload-dragger.has-file { border-color: var(--shuxia-success); border-style: solid; }
.dragger-inner { text-align: center; padding: 32px; }
.dragger-icon { margin-bottom: 12px; }
.dragger-title { font-size: 16px; font-weight: 500; color: var(--shuxia-text-primary); margin: 0 0 8px 0; }
.dragger-hint { font-size: 13px; color: var(--shuxia-text-muted); margin: 0; }
.preview-card { margin-top: 20px; border: 1px solid var(--shuxia-accent-border); }
.folder-card { border: 1px solid var(--shuxia-border); }
</style>
