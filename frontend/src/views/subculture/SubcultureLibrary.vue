<template>
  <div class="subculture-layout">
    <!-- ── 顶栏 (P8.3 — SubcultureTopBar，替代原 swiss-header) ── -->
    <SubcultureTopBar class="grid-topbar" @navigate-import="goImport" />

    <!-- ── chip 行 (P3 — FilterChips，替代左栏包/分类树) ── -->
    <FilterChips class="grid-chips" :items="items" />

    <!-- ── 中栏：KPI 卡列表 + 批量浮动栏 (P4.3 + P7.2 + P8.1) ── -->
    <main data-testid="center-panel" class="subculture-center">
      <!-- 加载 -->
      <div v-if="loading" class="center-loading"><n-spin size="small" /></div>

      <!-- P7.2 空态：库全空 → EmptyStateGuide variant="empty-library"（spec L4-214 scenario "首次使用空库"） -->
      <EmptyStateGuide
        v-else-if="isEmptyLibrary"
        variant="empty-library"
        @navigate-import="goImport"
      />

      <!-- P7.2 空态：筛选/搜索无结果 → EmptyStateGuide variant="no-result"（spec L4-214 scenario "筛选无结果"） -->
      <EmptyStateGuide
        v-else-if="filteredItems.length === 0"
        variant="no-result"
        :filter-summary="filterSummary"
        @clear-filter="onClearFilter"
        @navigate-import="goImport"
      />

      <!-- 正常列表（EntryKpiList 替代原 entry-row 渲染，P4.3 + P8.1） -->
      <template v-else>
        <div class="center-count">
          <n-text depth="3">找到 {{ filteredItems.length }} 个匹配</n-text>
          <n-text v-if="selectedIds.length > 0" type="info">
            · 已选 {{ selectedIds.length }} 项
          </n-text>
        </div>

        <EntryKpiList
          data-testid="entry-list"
          :entries="filteredItems"
          :selected-id="librarySelectedEntryId"
          :selectable="true"
          :package-name-map="packageNameMap"
          @click="onSelectEntry"
          @toggle-select="onToggleSelect"
          @filter-package="onFilterPackage"
        />

        <!-- ── P4.5 底部浮动栏：批量删除/改 tag/改分类 (D6, spec scenario 9) ── -->
        <Transition name="floating-bar">
          <div
            v-if="selectedIds.length > 0"
            data-testid="floating-bar"
            class="floating-bar"
          >
            <div class="floating-bar__left">
              <n-text type="info" class="floating-bar__count">
                已选 {{ selectedIds.length }} 项
              </n-text>
            </div>
            <div class="floating-bar__actions">
              <n-popconfirm @positive-click="onBatchDelete">
                <template #trigger>
                  <n-button size="small" type="error" ghost>
                    <template #icon><n-icon :size="14"><Trash2 /></n-icon></template>
                    批量删除
                  </n-button>
                </template>
                确定删除选中的 {{ selectedIds.length }} 个条目？此操作不可撤销。
              </n-popconfirm>

              <n-button size="small" @click="batchTagModalOpen = true">
                <template #icon><n-icon :size="14"><Tag /></n-icon></template>
                改 tag
              </n-button>

              <n-button size="small" @click="batchCategoryModalOpen = true">
                <template #icon><n-icon :size="14"><FolderInput /></n-icon></template>
                移动分类
              </n-button>
            </div>
          </div>
        </Transition>
      </template>

      <!-- 批量改 tag 模态框 -->
      <n-modal v-model:show="batchTagModalOpen" preset="card" title="批量改 tag" style="width:480px">
        <n-form label-placement="top" size="small">
          <n-form-item label="操作">
            <n-radio-group v-model:value="batchTagMode">
              <n-radio value="add">追加 tag</n-radio>
              <n-radio value="remove">移除 tag</n-radio>
            </n-radio-group>
          </n-form-item>
          <n-form-item label="Tags">
            <n-dynamic-tags v-model:value="batchTagInput" />
          </n-form-item>
        </n-form>
        <template #footer>
          <n-space justify="end">
            <n-button size="small" @click="batchTagModalOpen = false">取消</n-button>
            <n-button size="small" type="primary" :loading="batchSaving" @click="onBatchTag">
              应用到 {{ selectedIds.length }} 项
            </n-button>
          </n-space>
        </template>
      </n-modal>

      <!-- 批量移动分类模态框 -->
      <n-modal v-model:show="batchCategoryModalOpen" preset="card" title="移动分类" style="width:480px">
        <n-form label-placement="top" size="small">
          <n-form-item label="目标分类">
            <n-select v-model:value="batchCategoryValue" :options="typeOptions" placeholder="选择新分类" />
          </n-form-item>
        </n-form>
        <template #footer>
          <n-space justify="end">
            <n-button size="small" @click="batchCategoryModalOpen = false">取消</n-button>
            <n-button size="small" type="primary" :loading="batchSaving" @click="onBatchCategory">
              移动 {{ selectedIds.length }} 项
            </n-button>
          </n-space>
        </template>
      </n-modal>
    </main>

    <!-- ── 右栏：EmptyStateGuide / ParseDiffPanel (P5.2 + P7.2 + P8.1) ── -->
    <aside data-testid="right-panel" class="subculture-right">
      <!-- P7.2 空态：未选中条目 → EmptyStateGuide variant="unselected"（spec L4-214 scenario "未选中条目显示引导卡"）
           空库时不渲染右栏引导卡（避免双引导卡冲突，spec scenario "首次使用空库"） -->
      <EmptyStateGuide
        v-if="!selectedEntry && !isEmptyLibrary"
        variant="unselected"
        @navigate-import="goImport"
        @new-entry="openCreate"
        @navigate-package="onNavigateToPackage"
      />

      <!-- 详情面板（选中条目，spec L4-211 scenario "选中条目渲染 split-view"） -->
      <div v-else-if="selectedEntry" data-testid="entry-detail" class="right-detail">
        <!-- 头部：名称 + 类型 tag -->
        <div class="right-detail__head">
          <n-text depth="1" class="right-detail__name">{{ selectedEntry.name }}</n-text>
          <n-tag
            size="small"
            :bordered="false"
            :type="typeTagType(selectedEntry.type)"
          >
            {{ typeLabel(selectedEntry.type) }}
          </n-tag>
        </div>

        <!-- tags -->
        <div v-if="selectedEntry.tags && selectedEntry.tags.length > 0" class="right-detail__tags">
          <n-tag
            v-for="tag in selectedEntry.tags"
            :key="tag"
            size="tiny"
            :bordered="false"
            type="info"
          >{{ tag }}</n-tag>
        </div>

        <!-- source_doc_file 显示 -->
        <div v-if="selectedEntry.source_doc_file" class="right-detail__source">
          <n-icon :size="12"><FileText /></n-icon>
          <n-text depth="3" class="right-detail__source-file">
            {{ selectedEntry.source_doc_file }}
          </n-text>
        </div>

        <!-- ParseDiffPanel 子面板（D5 复用组件，Props/Emits 契约不变） -->
        <div class="right-detail__diff">
          <ParseDiffPanel
            :entry-id="selectedEntry.id"
            :source-file="selectedEntry.source_doc_file || null"
            :parsed-content="selectedEntryParsed"
            @navigate-to-file="onNavigateToSource"
            @reparse-doc="onReparseDoc"
            @navigate-to-library="onNavigateToLibrary"
          />
        </div>

        <!-- 底部按钮组（spec scenario 7-8） -->
        <div class="right-detail__actions">
          <n-button size="small" @click="onEditCurrent">
            <template #icon><n-icon :size="14"><Edit /></n-icon></template>
            编辑
          </n-button>
          <n-button
            v-if="selectedEntry.source_doc_file"
            size="small"
            type="primary"
            @click="onViewSource"
          >
            <template #icon><n-icon :size="14"><ExternalLink /></n-icon></template>
            查看原文
          </n-button>
          <n-popconfirm @positive-click="onRemoveSelected">
            <template #trigger>
              <n-button size="small" type="error" ghost>
                <template #icon><n-icon :size="14"><Trash2 /></n-icon></template>
                删除
              </n-button>
            </template>
            确定删除此条目？此操作不可撤销。
          </n-popconfirm>
        </div>
      </div>
    </aside>

    <!-- ════════════════════════════════════════════════════════════════
         P4.6/P8.1 n-drawer 移动端降级 (D9, spec scenario 10)
         视口 < 1024px：右栏 → drawer(right)
         左 drawer 已删除（左栏树已迁移为顶部 chip 行，P8.1）
         ════════════════════════════════════════════════════════════════ -->
    <n-drawer v-model:show="rightDrawerOpen" placement="right" :width="360">
      <n-drawer-content title="详情" closable>
        <div v-if="!selectedEntry" class="right-empty">
          <n-text depth="3">未选择条目</n-text>
        </div>
        <div v-else data-testid="entry-detail-mobile" class="right-detail">
          <div class="right-detail__head">
            <n-text depth="1" class="right-detail__name">{{ selectedEntry.name }}</n-text>
            <n-tag size="small" :bordered="false" :type="typeTagType(selectedEntry.type)">
              {{ typeLabel(selectedEntry.type) }}
            </n-tag>
          </div>
          <div v-if="selectedEntry.tags && selectedEntry.tags.length > 0" class="right-detail__tags">
            <n-tag v-for="tag in selectedEntry.tags" :key="tag" size="tiny" :bordered="false" type="info">{{ tag }}</n-tag>
          </div>
          <div v-if="selectedEntry.source_doc_file" class="right-detail__source">
            <n-icon :size="12"><FileText /></n-icon>
            <n-text depth="3" class="right-detail__source-file">{{ selectedEntry.source_doc_file }}</n-text>
          </div>
          <div class="right-detail__actions">
            <n-button size="small" @click="onEditCurrent">
              <template #icon><n-icon :size="14"><Edit /></n-icon></template>
              编辑
            </n-button>
            <n-button
              v-if="selectedEntry.source_doc_file"
              size="small"
              type="primary"
              @click="onViewSource"
            >
              查看原文
            </n-button>
          </div>
        </div>
      </n-drawer-content>
    </n-drawer>

    <!-- ── 编辑器弹窗（保留：原地编辑模式切换由 P4.4 实现，此处保留 n-modal 兜底） ── -->
    <n-modal v-model:show="editorOpen" preset="card" :title="editorTitle" style="width:640px" :mask-closable="false">
      <n-form label-placement="top" size="small">
        <n-form-item label="类型" required>
          <n-select v-model:value="editorForm.type" :options="typeOptions" />
        </n-form-item>
        <n-form-item label="名称" required>
          <n-input v-model:value="editorForm.name" placeholder="条目名称（最多 32 字符）" :maxlength="32" show-count />
        </n-form-item>
        <n-form-item label="内容条目 (entries)">
          <div v-for="(entry, ei) in editorForm.entries" :key="ei" class="entry-edit-row">
            <n-input-group>
              <n-input v-model:value="entry.key" placeholder="Key" style="width:30%" />
              <n-input v-model:value="entry.value" placeholder="Value" style="width:50%" />
              <n-button size="tiny" quaternary type="error" @click="editorForm.entries.splice(ei, 1)">✕</n-button>
            </n-input-group>
          </div>
          <n-button size="tiny" quaternary @click="editorForm.entries.push({ key: '', value: '' })">+ 添加条目</n-button>
        </n-form-item>
        <n-form-item label="标签 (Tags)">
          <n-dynamic-tags v-model:value="editorForm.tags" />
        </n-form-item>
      </n-form>
      <template #footer>
        <n-space justify="end">
          <n-button size="small" @click="editorOpen = false">取消</n-button>
          <n-button size="small" type="primary" @click="saveItem" :disabled="!editorForm.name.trim() || !editorForm.type" :loading="saving">
            <template #icon><n-icon :size="14"><Save /></n-icon></template>
            保存
          </n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- ── 从亚文化包提取弹窗（保留：入口收敛到命令面板/空态引导卡） ── -->
    <n-modal v-model:show="importModalOpen" preset="card" title="从亚文化包提取" style="width:720px" :mask-closable="false">
      <!-- 步骤 1：选包 -->
      <template v-if="importStep === 0">
        <n-text depth="3" style="display:block; margin-bottom:12px">选择要提取的亚文化包：</n-text>
        <div v-if="importPackagesLoading" style="text-align:center; padding:20px"><n-spin size="small" /></div>
        <n-list v-else hoverable clickable>
          <n-list-item v-for="pkg in availablePackages" :key="pkg.id" @click="selectedPackageId = pkg.id" :class="{ 'selected-pkg': selectedPackageId === pkg.id }">
            <template #prefix>
              <n-icon :size="18" color="var(--shuxia-accent)"><PackageIcon /></n-icon>
            </template>
            <n-thing :title="pkg.name" :description="pkg.description || '无描述'" />
          </n-list-item>
        </n-list>
        <n-empty v-if="!importPackagesLoading && availablePackages.length === 0" description="无可用亚文化包" size="small" />
      </template>

      <!-- 步骤 2：预览提取结果 -->
      <template v-if="importStep === 1">
        <n-text depth="2" style="display:block; margin-bottom:8px">
          预览提取结果 — <n-text type="info">{{ selectedPkgName }}</n-text>
        </n-text>
        <n-table :single-line="false" size="small">
          <thead>
            <tr>
              <th>分类</th>
              <th>名称</th>
              <th>Tags</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in extractedItems" :key="item.id">
              <td>
                <n-tag size="tiny" :bordered="false" :type="typeTagType(item.type)">{{ typeLabel(item.type) }}</n-tag>
              </td>
              <td><n-text depth="1" style="font-size:12px">{{ item.name }}</n-text></td>
              <td>
                <n-space :size="2">
                  <n-tag v-for="t in item.tags" :key="t" size="tiny" :bordered="false">{{ t }}</n-tag>
                </n-space>
              </td>
            </tr>
          </tbody>
        </n-table>
      </template>

      <template #footer>
        <div class="import-footer">
          <n-space justify="space-between" align="center">
            <n-button v-if="importStep === 1" @click="importStep = 0">返回选包</n-button>
            <n-space>
              <n-button @click="importModalOpen = false">取消</n-button>
              <n-button v-if="importStep === 0" type="primary" :disabled="!selectedPackageId" @click="doExtract" :loading="extracting">
                预览提取结果
              </n-button>
              <n-button v-if="importStep === 1" type="primary" @click="confirmImport" :loading="importing">
                <template #icon><n-icon :size="14"><Check /></n-icon></template>
                确认导入 ({{ extractedItems.length }} 条)
              </n-button>
            </n-space>
          </n-space>
          <n-text v-if="importStep === 0 && !selectedPackageId" depth="3" class="pkg-hint">请先选择亚文化包</n-text>
        </div>
      </template>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
/**
 * SubcultureLibrary.vue — Command Center 两栏重构 (P8, spec L4-211)
 *
 * D7: CSS Grid 6fr/6fr 两栏布局（中:KPI 条目列表 / 右:详情与解析对比）
 * D8: URL query 状态同步（?package=&entry=&tab=&source_doc_file=&type=&view=&q=）
 * D9: 移动端 n-drawer 降级（< 1024px 右栏改为抽屉）
 *
 * P8 重构：删除 Swiss 三栏 + 双搜索框 + 左栏树（已迁移为顶部 chip 行）
 * P7 接入：EmptyStateGuide 三 variant 替代纯文字空态
 *
 * 关联 spec: subculture-master-detail-diff scenario 1-5
 * 关联决策: design.md D7/D8/D9
 */
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { NIcon, useMessage } from 'naive-ui'
import { Plus, Trash2, Save, Check, Upload, Search, FileText, Edit, ExternalLink, Tag, FolderInput } from 'lucide-vue-next'
import { Package as PackageIcon } from 'lucide-vue-next'
import {
  listSubcultureItems, createSubcultureItem, updateSubcultureItem, deleteSubcultureItem,
  extractFromPackage, type SubcultureLibraryItem, type SubcultureType,
} from '../../api/subcultureLibrary'
import { listPackages } from '../../api/packages'
import type { Package } from '../../api/packages'
import { useSubcultureLibrary } from '../../stores/subcultureLibrary'
import { useCommandRegistryStore } from '../../stores/commandRegistry'
import ParseDiffPanel from './components/ParseDiffPanel.vue'
import SubcultureTopBar from './components/SubcultureTopBar.vue'
import FilterChips from './components/FilterChips.vue'
import EntryKpiList from './components/EntryKpiList.vue'
import EmptyStateGuide from './components/EmptyStateGuide.vue'

const message = useMessage()
const router = useRouter()

// ── D8: URL query 状态同步（package / entry / source_doc_file / type / view / q） ──
// P8: setTab 不再使用（原 activeTab 双重筛选已改为 store selectedType 单选语义）
const {
  selectedPackageId: librarySelectedPackageId,
  selectedEntryId: librarySelectedEntryId,
  selectedType,
  sourceDocFileFilter,
  entryQuery,
  setPackage,
  setEntry,
  setSourceDocFile,
  setType,
  setEntryQuery,
} = useSubcultureLibrary()

// ── D1: 命令面板注册表（P2.4 业务页注册） ──
const commandRegistry = useCommandRegistryStore()

// ── D9: 移动端 drawer 开关状态（仅右栏，左栏树已删除） ──
const rightDrawerOpen = ref(false)

// ── 类型定义 ──
const tabs = [
  { key: 'terminology' as SubcultureType, label: '术语' },
  { key: 'meme' as SubcultureType, label: '梗' },
  { key: 'style' as SubcultureType, label: '风格' },
  { key: 'reference' as SubcultureType, label: '参考作品' },
  { key: 'preference' as SubcultureType, label: '圈层偏好' },
]

const typeOptions = tabs.map(t => ({ label: t.label, value: t.key }))

function typeLabel(t: string): string {
  const found = tabs.find(x => x.key === t)
  return found?.label || t
}

function typeTagType(t: string): 'info' | 'success' | 'warning' | 'error' | 'default' {
  switch (t) {
    case 'terminology': return 'info'
    case 'meme': return 'success'
    case 'style': return 'warning'
    case 'reference': return 'error'
    default: return 'default'
  }
}

// ── 列表状态 ──
const items = ref<SubcultureLibraryItem[]>([])
const loading = ref(false)

// ── 包列表（用于 packageNameMap 构建，EntryKpiCard 显示包名徽章，spec L4-212） ──
const packages = ref<Package[]>([])

const packageNameMap = computed(() => {
  const map: Record<string, string> = {}
  for (const p of packages.value) {
    map[p.id] = p.name
  }
  return map
})

async function loadPackages() {
  try {
    const { data } = await listPackages()
    packages.value = data.packages || []
  } catch { /* */ }
}

async function loadItems() {
  loading.value = true
  try {
    const { data } = await listSubcultureItems()
    items.value = data.items || []
  } catch { /* */ }
  finally { loading.value = false }
}

onMounted(() => {
  loadItems()
  loadPackages()
  // spec L4-210 scenario "组件挂载位置" / "跨路由切换面板状态隔离"（D1, P2.4）
  commandRegistry.register([
    {
      id: 'sc-go-library',
      label: '亚文化库',
      category: '跳转',
      keywords: ['亚文化', '库', 'library', 'subculture'],
      icon: PackageIcon,
      action: () => router.push('/subculture-library'),
    },
    {
      id: 'sc-go-import',
      label: '导入新包',
      category: '跳转',
      keywords: ['导入', '新包', 'import', '上传'],
      icon: Upload,
      action: () => router.push('/import'),
    },
    {
      id: 'sc-search-entries',
      label: '搜索亚文化条目',
      category: '搜索',
      keywords: ['搜索', '条目', 'search', '亚文化'],
      icon: Search,
      action: () => {
        // P8 后中栏搜索框已删除，搜索通过命令面板 + URL ?q= 实现（spec L4-210 + L4-211）
      },
    },
    {
      id: 'sc-new-entry',
      label: '新建条目',
      category: '操作',
      keywords: ['新建', '条目', 'create', '新增'],
      icon: Plus,
      action: () => openCreate(),
    },
  ])
})

onUnmounted(() => {
  commandRegistry.unregister(['sc-go-library', 'sc-go-import', 'sc-search-entries', 'sc-new-entry'])
})

// ponytail: U08 修复 — 过滤"测试数据循环拼接"产生的乱码条目名
// 触发条件: 若生产数据库中残留旧测试数据，再次出现时考虑升级为后端导入时校验
const GARBLED_NAME_PATTERN = /^[一二三四五六七八九十]+$/

/** 中栏条目过滤：按 selectedPackageId + selectedType + sourceDocFileFilter + entryQuery 四维筛选
 *  P8 重构：原 activeTab 双重筛选改为 store selectedType（P3 chip 行单选语义） */
const filteredItems = computed(() => {
  let list = items.value
  // 按包筛选（FilterChips 内部调 setPackage 写 URL）
  if (librarySelectedPackageId.value) {
    list = list.filter(i => i.source_package_id === librarySelectedPackageId.value)
  }
  // 按类型筛选（null = 全部，spec L4-213 chip 行单选语义）
  if (selectedType.value) {
    list = list.filter(i => i.type === selectedType.value)
  }
  // 按来源文档筛选（spec L4-213 反向跳转预筛选）
  if (sourceDocFileFilter.value) {
    list = list.filter(i => i.source_doc_file === sourceDocFileFilter.value)
  }
  // 按搜索关键词筛选（spec L4-210 搜索亚文化条目带关键词跳转）
  if (entryQuery.value) {
    const q = entryQuery.value.toLowerCase()
    list = list.filter(item => {
      if ((item.name || '').toLowerCase().includes(q)) return true
      if (item.tags && item.tags.some(t => t.toLowerCase().includes(q))) return true
      const entries = item.content?.entries || []
      return entries.some(e =>
        (e.key || '').toLowerCase().includes(q) ||
        (e.value || '').toLowerCase().includes(q),
      )
    })
  }
  return list.filter(i => !(i.name && GARBLED_NAME_PATTERN.test(i.name)))
})

// ── P7.2 空态判定 ──

/** 库全空：items 无任何条目（spec L4-214 scenario "首次使用空库"） */
const isEmptyLibrary = computed(() => items.value.length === 0)

/** no-result variant 的筛选摘要（spec L4-214 scenario "筛选无结果"） */
const filterSummary = computed(() => {
  const summary: { package?: string; type?: string; q?: string } = {}
  if (librarySelectedPackageId.value) {
    const pkg = packages.value.find(p => p.id === librarySelectedPackageId.value)
    summary.package = pkg?.name || librarySelectedPackageId.value
  }
  if (selectedType.value) {
    summary.type = typeLabel(selectedType.value)
  }
  if (entryQuery.value) {
    summary.q = entryQuery.value
  }
  return summary
})

/** 清除所有筛选（spec L4-214 scenario "清除筛选恢复列表"） */
function onClearFilter() {
  setPackage(null)
  setType(null)
  setSourceDocFile(null)
  setEntryQuery(null)
}

/** EmptyStateGuide navigate-package 事件：跳转到指定包的库筛选视图 */
function onNavigateToPackage(packageId: string) {
  setPackage(packageId)
}

/** EntryKpiList filter-package 事件：点击来源包徽章触发包筛选 */
function onFilterPackage(packageId: string) {
  setPackage(packageId)
}

// ── 中栏：批量选择（P4.3，EntryKpiList selectable 模式） ──
const selectedIds = ref<string[]>([])

/** 点击 entry：更新 URL query.entry（D8），右栏显示详情（spec scenario 7-8：SHALL NOT 弹模态框）。
 *  移动端（D9）：触发右 drawer 显示详情。 */
function onSelectEntry(item: SubcultureLibraryItem) {
  setEntry(item.id)
  if (typeof window !== 'undefined' && window.innerWidth < 1024) {
    rightDrawerOpen.value = true
  }
}

/** 复选框切换：增删 selectedIds（EntryKpiList toggle-select 事件） */
function onToggleSelect(item: SubcultureLibraryItem) {
  const id = item.id
  const idx = selectedIds.value.indexOf(id)
  if (idx === -1) {
    selectedIds.value.push(id)
  } else {
    selectedIds.value.splice(idx, 1)
  }
}

// ── 右栏：entry 详情 + source 链接（P4.4） ──

const selectedEntry = computed<SubcultureLibraryItem | null>(() => {
  const id = librarySelectedEntryId.value
  if (!id) return null
  return items.value.find(i => i.id === id) || null
})

const selectedEntryParsed = computed(() => {
  const entry = selectedEntry.value
  if (!entry) return null
  const firstEntry = entry.content?.entries?.[0]
  return {
    title: entry.name,
    category: entry.type,
    description: firstEntry?.value || '',
    load_triggers: entry.tags || [],
  }
})

function onViewSource() {
  const entry = selectedEntry.value
  if (!entry || !entry.source_doc_file) return
  const url = `/packages/${entry.source_package_id}/docs/${encodeURIComponent(entry.source_doc_file)}`
  window.open(url, '_blank')
}

function onNavigateToSource(file: string) {
  const entry = selectedEntry.value
  if (!entry || !file) return
  const url = `/packages/${entry.source_package_id}/docs/${encodeURIComponent(file)}`
  window.open(url, '_blank')
}

function onReparseDoc(_file: string) {
  const entry = selectedEntry.value
  if (!entry?.source_package_id) return
  router.push(`/packages/${entry.source_package_id}`)
}

function onNavigateToLibrary(file: string) {
  if (!file) return
  setSourceDocFile(file)
}

function onEditCurrent() {
  const entry = selectedEntry.value
  if (entry) openEdit(entry)
}

async function onRemoveSelected() {
  const entry = selectedEntry.value
  if (!entry) return
  await onRemove(entry.id)
  setEntry(null)
}

// ── P4.5 底部浮动栏：批量操作 (D6, spec scenario 9) ──

const batchTagModalOpen = ref(false)
const batchCategoryModalOpen = ref(false)
const batchTagMode = ref<'add' | 'remove'>('add')
const batchTagInput = ref<string[]>([])
const batchCategoryValue = ref<SubcultureType | null>(null)
const batchSaving = ref(false)

async function onBatchDelete() {
  if (selectedIds.value.length === 0) return
  batchSaving.value = true
  try {
    const ids = [...selectedIds.value]
    await Promise.all(ids.map(id => deleteSubcultureItem(id)))
    items.value = items.value.filter(i => !ids.includes(i.id))
    selectedIds.value = []
    message.success(`已删除 ${ids.length} 项`)
  } catch { /* */ }
  finally { batchSaving.value = false }
}

async function onBatchTag() {
  if (selectedIds.value.length === 0 || batchTagInput.value.length === 0) return
  batchSaving.value = true
  try {
    const ids = [...selectedIds.value]
    const tags = [...batchTagInput.value]
    await Promise.all(ids.map(async id => {
      const item = items.value.find(i => i.id === id)
      if (!item) return
      let newTags: string[]
      if (batchTagMode.value === 'add') {
        newTags = Array.from(new Set([...item.tags, ...tags]))
      } else {
        newTags = item.tags.filter(t => !tags.includes(t))
      }
      const { data } = await updateSubcultureItem(id, { tags: newTags })
      const idx = items.value.findIndex(i => i.id === data.id)
      if (idx !== -1) items.value[idx] = data
    }))
    message.success(`已${batchTagMode.value === 'add' ? '追加' : '移除'} tag 到 ${ids.length} 项`)
    batchTagModalOpen.value = false
    batchTagInput.value = []
  } catch { /* */ }
  finally { batchSaving.value = false }
}

async function onBatchCategory() {
  if (selectedIds.value.length === 0 || !batchCategoryValue.value) return
  batchSaving.value = true
  try {
    const ids = [...selectedIds.value]
    const newType = batchCategoryValue.value
    await Promise.all(ids.map(async id => {
      const { data } = await updateSubcultureItem(id, { type: newType })
      const idx = items.value.findIndex(i => i.id === data.id)
      if (idx !== -1) items.value[idx] = data
    }))
    message.success(`已移动 ${ids.length} 项到 ${typeLabel(newType)}`)
    batchCategoryModalOpen.value = false
    batchCategoryValue.value = null
  } catch { /* */ }
  finally { batchSaving.value = false }
}

async function onRemove(id: string) {
  try {
    await deleteSubcultureItem(id)
    items.value = items.value.filter(i => i.id !== id)
    message.success('已删除')
  } catch { /* */ }
}

// ── 编辑弹窗 ──
const editorOpen = ref(false)
const editingId = ref<string | null>(null)
const saving = ref(false)

interface EditorForm {
  type: SubcultureType | null
  name: string
  entries: Array<{ key: string; value: string }>
  tags: string[]
}

const editorForm = reactive<EditorForm>({
  type: null,
  name: '',
  entries: [],
  tags: [],
})

const editorTitle = computed(() => (editingId.value ? '编辑条目' : '新建条目'))

function openCreate() {
  editingId.value = null
  Object.assign(editorForm, {
    type: (selectedType.value as SubcultureType) || 'terminology',
    name: '',
    entries: [],
    tags: [],
  })
  editorOpen.value = true
}

function openEdit(item: SubcultureLibraryItem) {
  editingId.value = item.id
  Object.assign(editorForm, {
    type: item.type,
    name: item.name,
    entries: item.content?.entries?.map(e => ({ key: e.key, value: e.value })) || [],
    tags: [...item.tags],
  })
  editorOpen.value = true
}

async function saveItem() {
  if (!editorForm.type || !editorForm.name.trim()) return
  saving.value = true
  try {
    const payload = {
      type: editorForm.type,
      name: editorForm.name.trim(),
      content: { entries: editorForm.entries.filter(e => e.key.trim() || e.value.trim()) },
      tags: editorForm.tags,
    }
    if (editingId.value) {
      const { data } = await updateSubcultureItem(editingId.value, payload)
      const idx = items.value.findIndex(i => i.id === data.id)
      if (idx !== -1) items.value[idx] = data
      message.success('已更新')
    } else {
      const { data } = await createSubcultureItem(payload)
      items.value.unshift(data)
      message.success('已创建')
    }
    editorOpen.value = false
  } catch { /* */ }
  finally { saving.value = false }
}

// ── 顶栏 CTA：跳转到 /import 页面（D7 串行流程入口） ──
function goImport() {
  router.push('/import')
}

// ── 从包提取 ──
const importModalOpen = ref(false)
const importStep = ref(0)
const selectedPackageId = ref<string | null>(null)
const extracting = ref(false)
const importing = ref(false)
const importPackagesLoading = ref(false)
const availablePackages = ref<Package[]>([])
const extractedItems = ref<SubcultureLibraryItem[]>([])

const selectedPkgName = computed(() => {
  const pkg: { name: string } | undefined = availablePackages.value.find((p: typeof availablePackages.value[number]) => p.id === selectedPackageId.value)
  return pkg?.name || ''
})

// ponytail: openImportPack / loadPackagesForImport 已删除（P8 入口收敛到命令面板 + 空态引导卡）
// 触发条件: 若恢复"从亚文化包提取"页内弹窗入口，重新引入 openImportPack + loadPackagesForImport
// 保留 importModalOpen/importStep/availablePackages/doExtract/confirmImport 等状态与模板，
// 模板仍可通过其他途径（如未来命令面板操作项）触发，避免大范围删除模板风险。

async function doExtract() {
  if (!selectedPackageId.value) return
  extracting.value = true
  try {
    const { data } = await extractFromPackage({ package_id: selectedPackageId.value })
    extractedItems.value = data.items || []
    importStep.value = 1
    message.success(`提取到 ${extractedItems.value.length} 个条目`)
  } catch { /* */ }
  finally { extracting.value = false }
}

async function confirmImport() {
  if (extractedItems.value.length === 0) return
  importing.value = true
  try {
    // 提取结果已由后端入库，重新加载列表
    await loadItems()
    message.success(`成功导入 ${extractedItems.value.length} 个条目`)
  } catch { /* */ }
  finally {
    importing.value = false
    importModalOpen.value = false
  }
}
</script>

<style scoped>
/* ════════════════════════════════════════════════════════════════
   P8 D7: Command Center CSS Grid 两栏布局
   grid-template-columns: 6fr 6fr（中:KPI 条目列表 / 右:详情与解析对比）
   推翻原 Swiss 三栏 2fr/6fr/4fr（spec L4-211 scenario "进入库页默认两栏"）
   ════════════════════════════════════════════════════════════════ */
.subculture-layout {
  display: grid;
  grid-template-columns: 6fr 6fr;
  grid-template-rows: 52px auto 1fr;
  grid-template-areas:
    "topbar  topbar"
    "chips   chips"
    "center  right";
  height: 100vh;
  overflow: hidden;
  background: var(--shuxia-bg-base);
}

/* grid-area 分配（子组件根元素 + 中右栏） */
.grid-topbar { grid-area: topbar; }
.grid-chips { grid-area: chips; }

/* ── 中栏 ── */
.subculture-center {
  grid-area: center;
  background: var(--shuxia-bg-surface);
  overflow-y: auto;
  min-height: 0;
  padding: 12px;
  display: flex;
  flex-direction: column;
  position: relative;
}

/* ── 右栏 ── */
.subculture-right {
  grid-area: right;
  background: var(--shuxia-bg-surface);
  overflow-y: auto;
  min-height: 0;
  border-left: 1px solid var(--shuxia-border);
  display: flex;
  flex-direction: column;
}

/* ── 中栏计数 ── */
.center-count {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  font-family: var(--shuxia-font-mono);
  margin-bottom: 8px;
  flex-shrink: 0;
}

.center-loading {
  display: flex;
  justify-content: center;
  padding: 40px 0;
}

/* ── 右栏详情 ── */
.right-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  padding: 32px 16px;
}

.right-detail {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 16px;
  gap: 12px;
}

.right-detail__head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.right-detail__name {
  font-size: 16px;
  font-weight: 600;
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.right-detail__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  flex-shrink: 0;
}

.right-detail__source {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: var(--shuxia-bg-elevated);
  border-radius: var(--shuxia-radius-sm);
  font-size: 12px;
  flex-shrink: 0;
}

.right-detail__source-file {
  font-family: var(--shuxia-font-mono);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.right-detail__diff {
  flex: 1;
  min-height: 200px;
  overflow: hidden;
  border: 1px solid var(--shuxia-border);
  border-radius: var(--shuxia-radius-sm);
}

.right-detail__actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
  padding-top: 8px;
  border-top: 1px solid var(--shuxia-divider);
}

/* ── P4.5 底部浮动栏：批量操作 (D6, spec scenario 9)
   position: sticky + bottom: 0：列表保持滚动位置不跳动
   transition 200ms ease-out：滑入/滑出动画 ── */
.floating-bar {
  position: sticky;
  bottom: 0;
  left: 0;
  right: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  background: var(--shuxia-bg-elevated);
  border-top: 1px solid var(--shuxia-border);
  box-shadow: var(--shuxia-shadow-md);
  z-index: 10;
  transition: transform 200ms ease-out, opacity 200ms ease-out;
}

.floating-bar__count {
  font-size: 13px;
  font-weight: 500;
  font-family: var(--shuxia-font-mono);
}

.floating-bar__actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.floating-bar-enter-active,
.floating-bar-leave-active {
  transition: transform 200ms ease-out, opacity 200ms ease-out;
}

.floating-bar-enter-from,
.floating-bar-leave-to {
  transform: translateY(100%);
  opacity: 0;
}

/* ── 编辑器 ── */
.entry-edit-row {
  margin-bottom: 6px;
}

/* ── 选包高亮 ── */
:deep(.selected-pkg) {
  background: var(--shuxia-accent-soft);
}

.import-footer {
  display: flex;
  flex-direction: column;
  gap: var(--shuxia-space-xs);
}

.pkg-hint {
  font-size: 12px;
  display: block;
}

/* ════════════════════════════════════════════════════════════════
   P8 D9: 移动端降级 — @media (max-width: 1023px)
   - grid-template-columns: 1fr（中栏全屏）
   - 右栏 display: none（移到 n-drawer 承载）
   - 左栏树已删除（P8.1），不再需要左 drawer
   ════════════════════════════════════════════════════════════════ */
@media (max-width: 1023px) {
  .subculture-layout {
    grid-template-columns: 1fr;
    grid-template-areas:
      "topbar"
      "chips"
      "center";
  }

  .subculture-right {
    display: none;
  }

  .subculture-center {
    padding: 8px;
  }
}
</style>
