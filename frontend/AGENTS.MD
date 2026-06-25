# Frontend — Codex 子目录指令

> 继承项目根 `AGENTS.md`。本文件聚焦 Vue 3 + TypeScript 前端专属规则。

---

## 技术栈约束

- Vue 3.5 `<script setup>` + TypeScript（strict mode）
- Vite 8，Naive UI 2.44，ECharts 6 + vue-echarts 8
- Pinia 3（setup store 写法），axios（已封装）
- marked 18 + highlight.js 11
- 禁止引入额外 UI 库（如 Element Plus / Ant Design Vue），所有组件用 Naive UI
- 禁止引入额外状态库（如 Vuex），所有状态用 Pinia
- 禁止引入额外 HTTP 库（如 fetch wrapper），统一走 `api/client.ts`

---

## 目录规则

```
src/
├── api/           ← 所有 HTTP 调用，禁止 views 直接 fetch
├── stores/        ← Pinia store，禁止 views 直接改全局状态
├── views/         ← 页面级组件，对应路由
├── components/    ← 复用组件（如有需要新建）
├── support/       ← 工具函数（feedback、error 处理）
├── router/        ← 路由配置
└── main.ts        ← 入口
```

**禁止**：
- views 直接调 `axios` / `fetch`
- views 内部 `import` stores 之外的全局状态
- components 调 API（components 只接收 props 抛 events）
- 在 `main.ts` 之外注册全局组件 / 全局指令

---

## 组件写法

### `<script setup>` + TypeScript（强制）

```vue
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { NButton, NCard } from 'naive-ui'
import type { Package } from '@/api/types'

interface Props {
  pkg: Package
  showActions?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  showActions: true,
})

const emit = defineEmits<{
  (e: 'refresh'): void
  (e: 'delete', id: string): void
}>()

const loading = ref(false)
const displayName = computed(() => props.pkg.name || '未命名')

async function handleDelete() {
  emit('delete', props.pkg.id)
}
</script>
```

**禁止**：
- Options API（`export default { data() ... }`）
- 不带 `lang="ts"` 的 `<script setup>`
- `any` 类型（必须显式 `unknown` 或具体类型）
- `// @ts-ignore`（如必须用，注释说明原因）

### 命名

- 组件文件：`PascalCase.vue`（如 `PackageCard.vue`）
- 视图文件：`XxxView.vue`（如 `HomeView.vue`）
- 组件名：与文件名一致
- Props/Events：camelCase 声明，kebab-case 模板中使用

---

## API 调用规则

### 统一走 `api/client.ts`

```typescript
// ✅ 正确
import { api } from '@/api/client'
import type { Package } from '@/api/types'

async function loadPackages() {
  const res = await api.get<Package[]>('/api/packages')
  return res.data
}

// ❌ 错误：直接 axios
import axios from 'axios'
const res = await axios.get('/api/packages')  // 禁止

// ❌ 错误：直接 fetch
const res = await fetch('/api/packages')  // 禁止
```

### 错误处理（书侠 0.2.0 已落地）

- **不要在每个调用点写 try/catch + notification**。`client.ts` 的响应拦截器已统一处理。
- 仅当业务需要"静默失败"或"自定义重试"时，才在调用点 catch，并传 `silentGlobalFeedback: true`：

```typescript
await api.get('/api/health', { silentGlobalFeedback: true })
```

- 业务逻辑需要根据错误码分支时，catch 后**只处理业务分支**，不要重复弹通知：

```typescript
try {
  await api.post('/import/zip', formData)
} catch (err) {
  if (err.response?.data?.code === 'IMPORT_ERROR') {
    // 仅业务分支处理，不要 message.error()
    showCustomImportError(err.response.data.details)
  } else {
    throw err  // 抛回去让全局拦截器处理
  }
}
```

---

## Pinia Store 规则

### Setup Store 写法（强制）

```typescript
// stores/packages.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Package } from '@/api/types'
import { packagesApi } from '@/api/packages'

export const usePackagesStore = defineStore('packages', () => {
  const items = ref<Package[]>([])
  const loading = ref(false)
  const searchQuery = ref('')

  const filtered = computed(() =>
    items.value.filter(p =>
      p.name.toLowerCase().includes(searchQuery.value.toLowerCase())
    )
  )

  async function load() {
    loading.value = true
    try {
      items.value = await packagesApi.list()
    } finally {
      loading.value = false
    }
  }

  return { items, loading, searchQuery, filtered, load }
})
```

**禁止**：
- Options Store 写法（`defineStore('id', { state, actions })`）
- 在 store 内调用 `useNotification()` / `useMessage()`（store 不应感知 UI）
- 多个 store 互相 import 造成循环依赖（用 lazy import 或在组件层编排）

---

## ECharts 引用图渲染规则（书侠性能敏感点）

### 数据规模假设

- 小包：< 50 文档，全量渲染
- 中包：50-200 文档，全量渲染 + 物理引擎迭代数减少
- 大包：> 200 文档，必须分页/采样，禁止一次性塞 ECharts

### 实现要点

```typescript
// GraphView.vue
const MAX_NODES_FULL_RENDER = 200

const chartOptions = computed(() => {
  const nodes = graphData.value.nodes
  const edges = graphData.value.edges

  // 大包采样
  const renderNodes = nodes.length > MAX_NODES_FULL_RENDER
    ? sampleNodes(nodes, MAX_NODES_FULL_RENDER)
    : nodes

  return {
    series: [{
      type: 'graph',
      layout: 'force',
      force: {
        repulsion: nodes.length > 100 ? 80 : 200,  // 节点越多斥力越小
        edgeLength: nodes.length > 100 ? 30 : 80,
        animationDuration: 0,  // 大图关闭动画
      },
      data: renderNodes,
      links: edges,
      // ...
    }]
  }
})
```

### 断裂引用可视化

- 正常引用：实线
- 断裂引用：红色虚线 + 目标节点显示为"?"占位
- 自引用：紫色环
- 循环引用：橙色高亮整条链

### 测试

- E2E 用 Playwright 验证 100/300/500 节点场景下页面不卡死
- 单元测试验证采样算法的确定性（同输入 → 同输出）

---

## 全局错误反馈（书侠 0.2.0 已落地，必须遵守）

### 已注册的捕获点

1. `app.config.errorHandler` — Vue 组件运行时错误
2. `unhandledrejection` — 未处理 Promise 拒绝
3. `client.ts` 响应拦截器 — API 错误

### 处理链

```
错误发生
  ↓
是否传 silentGlobalFeedback？
  ├─ 是 → 静默，由调用点自己处理
  └─ 否 → feedbackNotifier 通知
            ↓
          去重：相同接口+状态码 N 秒内只提示一次
            ↓
          聚合：并发的多个失败合并为一条
            ↓
          Naive UI notification 弹出（含 method/url/status/message）
```

### 禁止

- 在组件内 `console.error` 后吞错（必须让全局处理器看到）
- 在 `client.ts` 之外的地方写 axios 拦截器
- 重复弹通知（用 `feedbackNotifier` 的去重 API，不要直接调 `notification.error`）

---

## 路由规则

### 路由定义（`router/index.ts`）

```typescript
const routes: RouteRecordRaw[] = [
  { path: '/', component: () => import('@/views/HomeView.vue') },
  { path: '/packages/:id', component: () => import('@/views/PackageDetailView.vue') },
  { path: '/packages/:id/docs/:docId', component: () => import('@/views/DocViewerView.vue') },
  { path: '/packages/:id/graph', component: () => import('@/views/GraphView.vue') },
  { path: '/import', component: () => import('@/views/ImportView.vue') },
  { path: '/settings', component: () => import('@/views/SettingsView.vue') },
]
```

**规则**：
- 全部用懒加载 `() => import(...)`
- 路径用 kebab-case，组件名用 PascalCase
- 路由参数：`:id` / `:docId`，禁止 `:package_id` 这种下划线风格

---

## 测试要求

### E2E（Playwright）

- `e2e/smoke.spec.ts` 已有 7 个用例，新增功能必须加对应用例
- `e2e/pages/all-routes.spec.ts` Phase 1 — 22 路由全量加载 + 截图
- `e2e/pages/interactions.spec.ts` Phase 2 — 按钮交互（路由跳转 + 无崩溃）
- `e2e/pages/design-tokens.spec.ts` Phase 3 — 设计令牌核对
- 每个 view 至少 1 个"页面能加载 + 关键元素可见"用例
- API 联通用例：mock 后端 / 直连后端二选一，不要混用

### E2E 命令

```bash
# 全套（生成 manifest → 运行 → 报告）
npm run test:e2e:all

# 单独步骤
npm run test:e2e:manifest   # 扫描路由/按钮/令牌
npm run test:e2e            # 跑全套 Playwright 测试
npm run test:e2e:report     # 生成 HTML/JSON/MD 三件套报告

# 分 Phase 运行
npx playwright test --grep "@phase-1"   # 仅路由加载
npx playwright test --grep "@phase-2"   # 仅按钮交互
npx playwright test --grep "@phase-3"   # 仅设计令牌
```

### 截图与报告

- 截图目录：`debug/screenshots/`（按 `route-NN-ViewName` / `interact-NNN-*` 命名）
- 报告目录：`debug/reports/`（`report.html` / `report.md` / `report.json`）
- 门禁：失败率 > 5% → 退出码 1
- Playwright 原生报告：`npx playwright show-report`

### Vision Audit（Qwen3-VL 视觉验收）

```bash
# 仅 Vision 审计（需先跑 test:e2e 生成截图）
npm run test:e2e:vision

# 全套：E2E + 报告 + Vision 审计
npm run test:e2e:vision-full

# 单张调试
node e2e/utils/vision-audit.mjs --single debug/screenshots/route-01-HomeView.png
```

- 配置：项目根目录 `.env.vision`（复制自 `.trae/skills/vision-audit/.env.vision.example`）
- 模型：Qwen3-VL-8B-Instruct
- 脚本：`.trae/skills/vision-audit/scripts/vision-audit.{mjs,py}`

### 类型检查

- `npm run typecheck` 必须 0 错误（vue-tsc strict）
- 不允许 `// @ts-ignore` 不带注释
- 不允许 `as any`，用 `as unknown as Xxx` 并注释原因

---

## 样式规则

- 用 Naive UI 的主题变量（`n-config-provider`），禁止硬编码颜色
- 自定义样式用 `<style scoped>`，全局样式集中到 `src/styles/`
- 响应式：移动端最小尺寸 900px（Tauri 窗口最小 900x600），不需要做手机适配
- 中文排版：`line-height: 1.7`，`letter-spacing: 0.02em`（适合长文阅读）

---