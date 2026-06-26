<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { NTree, NSpin, NCard, NTag, NEmpty } from 'naive-ui'
import type { TreeOption } from 'naive-ui'
import { marked } from 'marked'
import { listPackages, type Package } from '@/api/packages'

const treeData = ref<TreeOption[]>([])
const docContent = ref('')
const docMeta = ref<Record<string, any>>({})
const loading = ref(false)
const treeLoading = ref(false)
const error = ref('')

function buildTree(packages: Package[]): TreeOption[] {
  return packages.map((pkg) => ({
    label: pkg.name,
    key: pkg.id,
    children: [
      {
        label: `📦 ${pkg.description || pkg.name} 文档`,
        key: `doc-${pkg.id}`,
        isLeaf: true,
      },
    ],
  }))
}

async function loadTree() {
  treeLoading.value = true
  error.value = ''
  try {
    const res = await listPackages()
    const packages = res.data?.packages || []
    if (packages.length > 0) {
      treeData.value = buildTree(packages)
    } else {
      treeData.value = buildMockTree()
    }
  } catch {
    treeData.value = buildMockTree()
  } finally {
    treeLoading.value = false
  }
}

function buildMockTree(): TreeOption[] {
  return [
    {
      label: '示例文档包',
      key: 'mock-pkg-1',
      children: [
        { label: '📖 快速入门', key: 'mock-doc-1', isLeaf: true },
        { label: '📖 API 参考', key: 'mock-doc-2', isLeaf: true },
      ],
    },
  ]
}

const mockContent: Record<string, { content: string; meta: Record<string, any> }> = {
  'mock-doc-1': {
    content: `# 快速入门\n\n欢迎使用 ShuXia 书侠引擎。\n\n## 核心概念\n\n- **亚文化包**：以亚文化为背景的创作素材包\n- **引擎规则**：强制约束创作方向的硬规则\n- **写作管线**：构思 → 大纲 → 初稿 → 修改 → 定稿\n\n## 快速开始\n\n1. 选择一个亚文化包\n2. 配置引擎规则\n3. 开始写作\n`,
    meta: { 字数: '~200', 创建时间: '2026-06-26', 标签: '入门, 指南' },
  },
  'mock-doc-2': {
    content: `# API 参考\n\n## 端点列表\n\n| 方法 | 路径 | 描述 |\n|------|------|------|\n| GET | /api/v1/packages | 获取所有包 |\n| GET | /api/v1/packages/:id | 获取单个包 |\n\n## 认证\n\n所有请求需携带 \`Authorization: Bearer <token>\` 头。\n`,
    meta: { 字数: '~150', 创建时间: '2026-06-26', 标签: 'API, 开发' },
  },
}

async function loadDoc(nodeId: string) {
  loading.value = true
  error.value = ''
  try {
    if (nodeId.startsWith('mock-')) {
      const mock = mockContent[nodeId]
      if (mock) {
        docContent.value = await marked.parse(mock.content)
        docMeta.value = mock.meta
      }
    } else if (nodeId.startsWith('doc-')) {
      const pkgId = nodeId.replace('doc-', '')
      // Try API, fallback to mock
      try {
        const { default: api } = await import('@/api/client')
        const res = await api.get(`/packages/${pkgId}/doc`)
        docContent.value = await marked.parse(res.data.content || '')
        docMeta.value = res.data.meta || {}
      } catch {
        const mock = mockContent['mock-doc-1']
        docContent.value = await marked.parse(mock.content)
        docMeta.value = { ...mock.meta, 来源: '离线缓存' }
      }
    }
  } catch (e: any) {
    error.value = e?.message || '加载文档失败'
    docContent.value = ''
    docMeta.value = {}
  } finally {
    loading.value = false
  }
}

function handleNodeSelect(keys: string[]) {
  if (keys.length > 0) {
    loadDoc(keys[0])
  }
}

onMounted(loadTree)
</script>

<template>
  <div class="doc-browser">
    <!-- 左侧：章节树 -->
    <aside class="doc-left">
      <div class="doc-left-header">📁 文档目录</div>
      <NSpin :show="treeLoading" class="doc-tree-wrap">
        <NTree
          v-if="treeData.length > 0"
          :data="treeData"
          :default-expand-all="true"
          block-line
          @update:selected-keys="handleNodeSelect"
        />
        <NEmpty v-else description="暂无文档" size="small" />
      </NSpin>
    </aside>

    <!-- 中间：Markdown 预览 -->
    <main class="doc-center">
      <NSpin :show="loading">
        <div v-if="error" class="doc-error">{{ error }}</div>
        <div
          v-else-if="docContent"
          class="doc-preview"
          v-html="docContent"
        />
        <NEmpty v-else description="选择左侧文档节点查看内容" size="small" class="doc-empty" />
      </NSpin>
    </main>

    <!-- 右侧：文档元数据 -->
    <aside class="doc-right">
      <NCard title="文档信息" size="small" class="doc-meta-card">
        <template v-if="Object.keys(docMeta).length > 0">
          <div v-for="(v, k) in docMeta" :key="k" class="doc-meta-row">
            <span class="doc-meta-key">{{ k }}</span>
            <span class="doc-meta-val">
              <NTag v-if="k === '标签'" v-for="tag in String(v).split(/[,，]/)" :key="tag" size="tiny" :bordered="false">
                {{ tag.trim() }}
              </NTag>
              <span v-else>{{ v }}</span>
            </span>
          </div>
        </template>
        <NEmpty v-else description="选择节点后显示" size="small" />
      </NCard>
    </aside>
  </div>
</template>

<style scoped>
.doc-browser {
  display: flex;
  height: 100%;
  min-height: 0;
}

.doc-left {
  width: 220px;
  flex-shrink: 0;
  border-right: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-surface);
  display: flex;
  flex-direction: column;
}

.doc-left-header {
  height: 32px;
  padding: 0 12px;
  display: flex;
  align-items: center;
  font-size: 12px;
  font-weight: 600;
  color: var(--shuxia-text-secondary);
  border-bottom: 1px solid var(--shuxia-divider);
  flex-shrink: 0;
}

.doc-tree-wrap {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.doc-center {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: var(--shuxia-bg-base);
}

.doc-error {
  padding: 16px;
  color: var(--shuxia-error);
  font-size: 13px;
}

.doc-preview {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px;
  line-height: 1.7;
  font-size: 14px;
}

.doc-preview :deep(h1) {
  font-size: 24px;
  margin-bottom: 16px;
  border-bottom: 1px solid var(--shuxia-border);
  padding-bottom: 8px;
}

.doc-preview :deep(h2) {
  font-size: 18px;
  margin-top: 24px;
  margin-bottom: 12px;
}

.doc-preview :deep(h3) {
  font-size: 15px;
  margin-top: 16px;
  margin-bottom: 8px;
}

.doc-preview :deep(p) {
  margin-bottom: 12px;
}

.doc-preview :deep(code) {
  background: var(--shuxia-bg-code);
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 13px;
  font-family: var(--shuxia-font-mono);
}

.doc-preview :deep(pre) {
  background: var(--shuxia-bg-code);
  padding: 12px 16px;
  border-radius: 6px;
  overflow-x: auto;
  margin-bottom: 12px;
}

.doc-preview :deep(pre code) {
  background: none;
  padding: 0;
}

.doc-preview :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin-bottom: 12px;
}

.doc-preview :deep(th),
.doc-preview :deep(td) {
  border: 1px solid var(--shuxia-border);
  padding: 8px 12px;
  text-align: left;
  font-size: 13px;
}

.doc-preview :deep(th) {
  background: var(--shuxia-bg-surface);
  font-weight: 600;
}

.doc-preview :deep(ul),
.doc-preview :deep(ol) {
  padding-left: 20px;
  margin-bottom: 12px;
}

.doc-preview :deep(li) {
  margin-bottom: 4px;
}

.doc-preview :deep(blockquote) {
  border-left: 3px solid var(--shuxia-accent);
  padding-left: 12px;
  margin-left: 0;
  color: var(--shuxia-text-secondary);
}

.doc-empty {
  margin-top: 40%;
}

.doc-right {
  width: 200px;
  flex-shrink: 0;
  border-left: 1px solid var(--shuxia-border);
  background: var(--shuxia-bg-surface);
  padding: 8px;
}

.doc-meta-card {
  height: 100%;
}

.doc-meta-card :deep(.n-card__content) {
  padding: 8px;
}

.doc-meta-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 6px 0;
  border-bottom: 1px solid var(--shuxia-divider);
}

.doc-meta-row:last-child {
  border-bottom: none;
}

.doc-meta-key {
  font-size: 11px;
  color: var(--shuxia-text-muted);
  font-weight: 500;
}

.doc-meta-val {
  font-size: 12px;
  color: var(--shuxia-text-primary);
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
</style>
