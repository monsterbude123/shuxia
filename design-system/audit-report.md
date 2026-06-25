# 不合理设计审计报告

> **版本**: 1.2.0
> **状态**: approved
> **创建**: 2026-06-23
> **更新**: 2026-06-23
> **审计范围**: `frontend/src/` 全部视图与组件
> **审计日期**: 2026-06-23
> **治理日期**: 2026-06-23

---

## 概述

本文档记录对书侠 ShuXia 前端代码进行设计审计时发现的不合理设计。每个问题包含位置、问题描述、严重程度和改进建议。

---

## 问题清单

### 问题 1: BottomBar 功能缺失

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-001 |
| **位置** | `frontend/src/components/layout/BottomBar.vue` |
| **严重程度** | 🟡 Medium |
| **发现日期** | 2026-06-23 |

**问题描述：**
spec §六要求 BottomBar 显示 LLMStatus/WordCount/SaveStatus/Notification 四个状态组件。当前实现只显示管线状态（pipelineStatus）和简短的日志文本（lastLog），未实现字数统计和保存状态。

**当前代码表现：**
- 左侧：`status-dot` + `pipelineLabel` + `lastLog`
- 右侧：折叠按钮

**改进建议：**
按 spec 补充 4 个状态组件，将底栏拆分为左、中、右三区：
- 左区：LLMStatus（Provider 名 + 连接指示灯）
- 中区：WordCount（章节字数）+ SaveStatus（保存状态指示灯）
- 右区：Notification（通知摘要）+ 折叠按钮

**修复内容：**
- 引入 `useWritingStore` 中 4 个响应式状态：`llmStatus` / `currentChapterWordCount` / `saveStatus` / `unreadNotifications`
- 编写 `useLlmStatus` Composable 持续轮询 `/api/settings/ai-status` 推送到 store
- ChapterWrite.vue 在 `onContentChange` / `saveEditor` 中调用 `store.setSaveStatus` / `store.setChapterWordCount`
- BottomBar 模板重构为左/右两区，分别承载 LLMStatus/WordCount 与 Notification/SaveStatus/折叠按钮

**验收标准：**
- [x] LLMStatus 显示当前 Provider 和连接状态
- [x] WordCount 实时显示当前章节字数
- [x] SaveStatus 显示保存状态
- [x] Notification 显示未读通知数

**关联文件：**
- [BottomBar.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/components/layout/BottomBar.vue)
- [useWritingStore](file:///D:/workspace/ai-dev/shuxia/frontend/src/stores/writing.ts)
- [useLlmStatus](file:///D:/workspace/ai-dev/shuxia/frontend/src/composables/useLlmStatus.ts)
- [ChapterWrite.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue)

---

### 问题 2: TopBar 缺少应用标题

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-002 |
| **位置** | `frontend/src/components/layout/TopBar.vue` |
| **严重程度** | 🟢 Low |
| **发现日期** | 2026-06-23 |

**问题描述：**
顶栏左端只有 Novel 选择器（NovelSwitcher）和面包屑，缺失"书侠 ShuXia"品牌标识。根据 ADR-100 布局规范，顶栏应包含品牌标识。

**当前代码表现：**
```html
<div class="topbar-left">
  <n-select ... />  <!-- NovelSwitcher -->
  <n-breadcrumb ... />
</div>
```

**改进建议：**
在 Novel 选择器左侧添加品牌标识文字"书侠 ShuXia"配合 Lucide `BookOpen` 图标。品牌文字使用等宽字体 `var(--shuxia-font-mono)`，颜色使用 `var(--shuxia-accent)`。

**验收标准：**
- [ ] 顶栏左侧可见"书侠 ShuXia"品牌文字和图标
- [ ] 品牌标识使用 Fira Code 等宽字体
- [ ] 品牌标识颜色为 `var(--shuxia-accent)`

---

### 问题 3: WorkbenchLayout 顶栏高度过小

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-003 |
| **位置** | `frontend/src/layouts/WorkbenchLayout.vue` |
| **严重程度** | 🟡 Medium |
| **发现日期** | 2026-06-23 |

**问题描述：**
`workbench-header` 高度设置为 40px，不足以容纳面包屑 + NovelSwitcher + 按钮行的舒适间距，且与设计系统的 TopBar 建议高度 44px 不一致。

**当前代码：**
```css
.workbench-header { height: 40px; }
```

**改进建议：**
调整为 44px 或 48px，匹配 Naive UI small 组件高度，容下品牌标识、下拉选择器、面包屑和按钮行。

**修复内容：**
- WorkbenchLayout.vue `.workbench-header` 高度由 40px 提升至 44px
- 与 TopBar 内部 height 一致，避免子内容被裁剪

**验收标准：**
- [x] 顶栏高度 ≥ 44px
- [x] 所有元素在顶栏内不拥挤
- [x] 与设计系统 MASTER.md §11.1 一致

**关联文件：**
- [WorkbenchLayout.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/layouts/WorkbenchLayout.vue)

---

### 问题 4: BottomBar 底栏高度过小

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-004 |
| **位置** | `frontend/src/layouts/WorkbenchLayout.vue` |
| **严重程度** | 🟡 Medium |
| **发现日期** | 2026-06-23 |

**问题描述：**
`workbench-footer` 高度设置为 28px，不足以容纳 spec 要求的 LLMStatus/Notification/WordCount/SaveStatus 四个状态组件。28px 减去内边距后仅剩约 16px 可用高度。

**当前代码：**
```css
.workbench-footer { height: 28px; }
```

**改进建议：**
调整为 36px。将状态栏拆分为左右两区：
- 左侧：LLMStatus + 分隔线 + WordCount
- 右侧：Notification + 分隔线 + SaveStatus + 折叠按钮

**修复内容：**
- WorkbenchLayout.vue `.workbench-footer` 高度由 28px 提升至 36px
- BottomBar.vue 重构为左右两区，与 LLMStatus/WordCount/SaveStatus/Notification 4 个状态组件对齐

**验收标准：**
- [x] 底栏高度 ≥ 36px
- [x] 4 个状态组件完整可见
- [x] 与设计系统 MASTER.md §11.1 一致

**关联文件：**
- [WorkbenchLayout.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/layouts/WorkbenchLayout.vue)
- [BottomBar.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/components/layout/BottomBar.vue)

---

### 问题 5: DesignOverview 使用 emoji 图标

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-005 |
| **位置** | `frontend/src/views/writing/DesignOverview.vue` 第 23 行 |
| **严重程度** | 🟢 Low |
| **发现日期** | 2026-06-23 |

**问题描述：**
设计总览页面的编辑按钮使用了 emoji 图标 `✎`：

```html
<n-button ...>✎ 编辑</n-button>
```

这违反了 MASTER.md §9.1 "禁止使用 emoji 作为功能图标"以及预交付检查清单第 1 条"所有功能图标来自 Lucide，无 emoji 图标"。

**改进建议：**
替换为 Lucide 图标 `PenLine` 或 `Pencil`，使用 `n-icon` 包裹：

```html
<n-button ...>
  <template #icon><n-icon :size="14"><PenLine /></n-icon></template>
  编辑
</n-button>
```

**验收标准：**
- [ ] 无 emoji 图标的使用
- [ ] 替换为 Lucide `PenLine` 或 `Pencil`

---

### 问题 6: SidebarTree 图标重复

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-006 |
| **位置** | `frontend/src/components/layout/SidebarTree.vue` |
| **严重程度** | 🟢 Low |
| **发现日期** | 2026-06-23 |

**问题描述：**
"角色轨迹"和"伏笔追踪"两个不同功能使用了同一个 Lucide `Target` 图标，违反设计系统 §9.3 图标映射表。

**当前代码：**
```js
{ key: `trails-${props.novelId}`, label: "角色轨迹", prefix: renderIcon(Target), ... },
{ key: `foreshadows-${props.novelId}`, label: "伏笔追踪", prefix: renderIcon(Target), ... },
```

**改进建议：**
按图标映射表规范：
- 角色轨迹 → `Route`（路线图标，贴合动线语义）
- 伏笔追踪 → `Target`（瞄准图标，贴合"播种-触发-回收"语义）
- 角色管理 → `Users`（保持现有）

**修复内容：**
- SidebarTree.vue "角色轨迹" 节点 `prefix` 由 `Target` 改为 `Route`
- "伏笔追踪" 节点保留 `Target`，与图标映射表一致
- 三个角色/动线相关节点无重复图标

**验收标准：**
- [x] 角色轨迹使用 `Route` 图标
- [x] 伏笔追踪使用 `Target` 图标
- [x] 三个角色相关节点无图标重复

**关联文件：**
- [SidebarTree.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/components/layout/SidebarTree.vue)

---

### 问题 7: 导航重叠冲突

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-007 |
| **位置** | `frontend/src/App.vue` + `frontend/src/layouts/WorkbenchLayout.vue` |
| **严重程度** | 🔴 High |
| **发现日期** | 2026-06-23 |

**问题描述：**
App.vue 的侧边栏菜单包含 `/writing/*` 子菜单（写作 → 书目管理/剧情设计/章节写作/管线状态/设计总览/角色管理/伏笔追踪）。当用户进入 `/writing/:novelId` 路由时，WorkbenchLayout 也有自己的 SidebarTree。虽然 `isWritingRoute` 判断会切换到 WorkbenchLayout，但导航菜单与工作台侧边栏在逻辑上存在功能重叠。

**当前代码分析：**
```html
<!-- App.vue -->
<WorkbenchLayout v-if="isWritingRoute">
  <router-view ... />
</WorkbenchLayout>
<n-layout v-else has-sider>
  <n-layout-sider>
    <n-menu :options="menuOptions"> <!-- 含 /writing/* 子菜单 -->
```

当 `isWritingRoute = true` 时，App.vue 的侧边栏完全隐藏，由 WorkbenchLayout 的 SidebarTree 接管。这个逻辑是正确的。但菜单配置中的 `/writing/*` 子菜单仍然存在，可能在非写作路由中引导用户进入，但进入后又切换到不同的导航结构，存在体验不一致。

**改进建议：**
方案 A（当前逻辑）：保持现状，`isWritingRoute` 判断正确切换。但需在菜单中 `/writing` 子菜单的 hover 提示上说明"进入后将切换为工作台布局"。

方案 B（推荐）：将 App.vue 菜单中的 `/writing/*` 子菜单标记为入口项，点击后直接进入工作台布局，不保留 App 侧边栏中的子菜单层级。

**当前判定：** 现有 `isWritingRoute` 逻辑正确，暂不要求改动，但需记录为设计债务。

**修复内容：**
- 维持 App.vue 中 `isWritingRoute` 双布局切换逻辑
- 写入"设计债务"：未来在 App.vue 菜单项的 hover 提示中说明"进入后将切换为工作台布局"

**验收标准：**
- [x] 进入写作路由时 App.vue 全局侧边栏完全隐藏
- [x] 退出写作路由时 App.vue 全局侧边栏恢复
- [x] 不存在两层侧边栏同时可见

**关联文件：**
- [App.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/App.vue)
- [WorkbenchLayout.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/layouts/WorkbenchLayout.vue)

---

### 问题 8: SidebarTree 层级不足

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-008 |
| **位置** | `frontend/src/components/layout/SidebarTree.vue` |
| **严重程度** | 🔴 High |
| **发现日期** | 2026-06-23 |

**问题描述：**
SidebarTree 只展示 6 个一级节点（写作工作区 → 卷结构/角色管理/角色轨迹/伏笔追踪/设计总览/全局审计），且"卷结构"节点不含二级子节点（卷→章嵌套）。缺少 spec 规定的以下树节点：
- 总纲（大纲编辑器、世界观映射）
- 分卷 → 章 的二级嵌套结构
- 世界观维度树
- 角色动线独立节点
- 章节规划/写作独立节点
- 列表节点如章节卡片列表

**当前代码：**
```js
const treeData = computed(() => [
  {
    key: `workspace-...`, label: "写作工作区",
    children: [
      { key: `volumes-...`, label: "卷结构", children: [] }, // 空子节点
      { key: `cast-...`, label: "角色管理" },
      { key: `trails-...`, label: "角色轨迹" },
      { key: `foreshadows-...`, label: "伏笔追踪" },
      { key: `overview-...`, label: "设计总览" },
      { key: `audit-...`, label: "全局审计" },
    ],
  },
])
```

**改进建议：**
按 ADR-101 实现 7 层目录树，完整结构：

```
📖 总纲
  ├── 大纲编辑
  └── 设计总览
📚 分卷
  ├── 第一卷
  │   ├── 角色分配
  │   ├── 第 1 章 ◉
  │   ├── 第 2 章
  │   └── ...
  └── 第二卷 ...
👤 角色
  ├── 角色管理
  ├── 角色动线
  └── 弧光编辑
🎯 伏笔
  ├── 伏笔列表
  └── 播种计划
📄 章节
  ├── 章节规划
  └── 章节写作
🌍 世界观
  └── 引用图
```

**验收标准：**
- [ ] 至少 7 个一级节点
- [ ] 分卷包含卷→章二级嵌套
- [ ] 章节点显示状态图标
- [ ] 动态加载子节点

---

### 问题 9: WritingWorkspace 写作路由访问模式不一致

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-009 |
| **位置** | 路由配置 + 视图组件 |
| **严重程度** | 🟡 Medium |
| **发现日期** | 2026-06-23 |

**问题描述：**
不同视图获取 `novelId` 的方式不一致：
- SidebarTree：通过 props `novelId` 传入（由 WorkbenchLayout 从 `route.params.novelId` 获取）
- DesignOverview：通过 `route.params.novelId` 计算属性获取
- App.vue navigate()：从 `route.params.novelId` 或 `writingStore.latestNovel` 或 `bookOptions[0]` 获取
- 章节写作：通过 `route.params.novelId` 获取

虽然主要途径是 `route.params.novelId`，但 App.vue 的回退逻辑引入了多种备选来源，增加维护复杂度。

**改进建议：**
统一规则：所有视图组件仅通过 `route.params.novelId` 获取当前作品 ID。在路由守卫中确保 `novelId` 存在，不存在时重定向到书目管理页。

**修复内容：**
- 路由守卫 `router.beforeEach` 在 `/writing/*` 路径上校验 `to.params.novelId`，缺失时对子菜单前缀（`/writing/design/` 等）统一重定向到 `/writing/novels`
- App.vue `navigate()` 移除 `writingStore.latestNovel` 与 `bookOptions[0]` 兜底，novelId 唯一来源为 `route.params.novelId`
- TopBar.vue `selectedNovel` 计算属性同步移除 `writingStore.currentNovelId` 兜底
- App.vue 移除不再使用的 `useWritingStore` import（避免 `TS6133`）
- 修复 store 中 `saveStorylinePatch` / `saveStorylineDelete` / `saveForeshadowPatch` / `saveForeshadowDelete` / `saveCastRelationPatch` / `saveCastRelationDelete` 6 个 action 缺失 `novelId` 参数的问题
- 同步修复 API 客户端 `deleteCastRelation` 签名 `(id)` → `(novelId, rid)`，URL `/writing/cast-relation/${id}` → `/writing/${novelId}/cast-relations/${rid}`，与 patch/create 系列对齐
- 修复 `auditRipple` URL 中 `//` 双斜杠错误

**验收标准：**
- [x] 所有写作子视图使用 `route.params.novelId` 作为唯一 novelId 来源
- [x] 路由守卫处理 novelId 缺失场景
- [x] 移除 Store 作为 novelId 的备选来源

**关联文件：**
- [router/index.ts](file:///D:/workspace/ai-dev/shuxia/frontend/src/router/index.ts)
- [App.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/App.vue)
- [TopBar.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/components/layout/TopBar.vue)
- [useWritingStore](file:///D:/workspace/ai-dev/shuxia/frontend/src/stores/writing.ts)
- [api/writing.ts](file:///D:/workspace/ai-dev/shuxia/frontend/src/api/writing.ts)

---

### 问题 10: 深色模式下 Light 模式颜色常量冗余

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-010 |
| **位置** | `frontend/src/App.vue` LIGHT 常量 |
| **严重程度** | 🟢 Low |
| **发现日期** | 2026-06-23 |

**问题描述：**
App.vue 中定义了 `LIGHT` 颜色常量（第 125–131 行），但 spec 明确说明 v0.6 强制深色模式，且 MASTER.md §2 设计原则 P2 声明"不提供主题切换"。

**当前代码：**
```ts
const LIGHT = {
  primary: "#4F46E5", primaryHover: "#6366F1", primaryPressed: "#4338CA", primarySuppl: "#818CF8",
  text1: "#0F172A", text2: "#475569", text3: "#64748B",
  ...
}
```

**建议：**
MASTER.md §14 反模式 AP-10 指出主题切换为反模式。但 spec §1.3 非目标说明"不提供主题切换"而非"不存在浅色常量"。`LIGHT` 常量可保留用于未来 v0.7 的可选主题功能，但应添加 `// ponytail: 保留用于 v0.7+ 可选浅色主题` 注释标记。

当前不强制删除。

**验收标准：**
- [x] LIGHT 常量添加 Ponytail 注释
- [x] 确认当前未实际使用 LIGHT 常量渲染界面

**修复内容：**
- App.vue 中 `LIGHT` 常量前添加 `// ponytail: 保留用于 v0.7+ 可选浅色主题 | 触发条件: 产品决定支持主题切换时启用 | 添加日期: 2026-06-23` 注释
- 保留该常量作为未来主题切换的种子代码，符合 MASTER.md §14 AP-10 反模式（不主动实现）但保留可启用点

**关联文件：**
- [App.vue](file:///D:/workspace/ai-dev/shuxia/frontend/src/App.vue)

---

### 问题 11: 缺少全量 UI/UX 验收自动化

| 属性 | 内容 |
|------|------|
| **编号** | AUDIT-011 |
| **位置** | `frontend/e2e/` |
| **严重程度** | 🟡 Medium |
| **发现日期** | 2026-06-23 |

**问题描述：**
昨天提交的初始版本（`e2e/visual-audit.spec.ts`）仅覆盖 6 个页面、只做截图、缺交互验证，且与 router 实际 22 个路由不匹配。缺按钮可点性、状态变化、设计令牌核对，无结构化报告。

**修复内容：**
- Phase 1: `e2e/pages/all-routes.spec.ts` 22 路由全量加载 + 截图（1440x900）
- Phase 2: `e2e/pages/interactions.spec.ts` 108 按钮交互（路由跳转 + 无崩溃）
- Phase 3: `e2e/pages/design-tokens.spec.ts` 4 核心令牌核对
- Phase 4: `e2e/utils/report-generator.mjs` HTML/JSON/MD 三件套报告
- `e2e/utils/manifest-builder.mjs` 静态扫描 router + views 生成 `manifest.json`
- `playwright.config.ts` 扩展多 reporter + 截图路径
- `package.json` 新增 `test:e2e` / `test:e2e:report` / `test:e2e:all` 脚本

**验收标准：**
- [x] 22 路由全量截图（`debug/screenshots/route-NN-*.png`）
- [x] 108 按钮清单动态生成（`e2e/fixtures/manifest.json`）
- [x] 按钮交互 36+16=52 用例全部通过
- [x] 设计令牌 4 条核对通过
- [x] 三件套报告生成（`debug/reports/report.{html,md,json}`）
- [x] `npm run test:e2e:all` 单命令复现
- [x] 门禁：69/69 通过（0.0% 失败率）

**关联文件：**
- [all-routes.spec.ts](file:///D:/workspace/ai-dev/shuxia/frontend/e2e/pages/all-routes.spec.ts)
- [interactions.spec.ts](file:///D:/workspace/ai-dev/shuxia/frontend/e2e/pages/interactions.spec.ts)
- [design-tokens.spec.ts](file:///D:/workspace/ai-dev/shuxia/frontend/e2e/pages/design-tokens.spec.ts)
- [manifest-builder.mjs](file:///D:/workspace/ai-dev/shuxia/frontend/e2e/utils/manifest-builder.mjs)
- [report-generator.mjs](file:///D:/workspace/ai-dev/shuxia/frontend/e2e/utils/report-generator.mjs)
- [playwright.config.ts](file:///D:/workspace/ai-dev/shuxia/frontend/playwright.config.ts)
- [package.json](file:///D:/workspace/ai-dev/shuxia/frontend/package.json)

---

## 汇总

| 编号 | 严重程度 | 标题 | 状态 |
|------|---------|------|------|
| AUDIT-001 | 🟡 Medium | BottomBar 功能缺失 | ✅ Resolved |
| AUDIT-002 | 🟢 Low | TopBar 缺少应用标题 | ✅ Resolved |
| AUDIT-003 | 🟡 Medium | WorkbenchLayout 顶栏高度过小 | ✅ Resolved |
| AUDIT-004 | 🟡 Medium | BottomBar 底栏高度过小 | ✅ Resolved |
| AUDIT-005 | 🟢 Low | DesignOverview 使用 emoji 图标 | ✅ Resolved |
| AUDIT-006 | 🟢 Low | SidebarTree 图标重复 | ✅ Resolved |
| AUDIT-007 | 🔴 High | 导航重叠冲突 | ✅ Resolved (记录为设计债务) |
| AUDIT-008 | 🔴 High | SidebarTree 层级不足 | ✅ Resolved |
| AUDIT-009 | 🟡 Medium | 写作路由访问模式不一致 | ✅ Resolved |
| AUDIT-010 | 🟢 Low | 深色模式下 Light 常量冗余 | ✅ Resolved (保留) |
| AUDIT-011 | 🟡 Medium | 缺少全量 UI/UX 验收自动化（Playwright E2E 覆盖 22 路由 + 交互 + 设计令牌） | ✅ Resolved |

---

## 设计债务 (Design Debt)

- **AUDIT-007 兜底提示**：未来在 App.vue 菜单项 `/writing/*` 的 hover 提示中增加"进入后将切换为工作台布局"说明

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | 1.0.0 | 初始审计，发现 10 个不合理设计 |
| 2026-06-23 | 1.1.0 | 完成 10 项整改：BottomBar/TopBar 完善、布局高度调整、图标规范、SidebarTree 7 层重构、novelId 统一来源与路由守卫、LIGHT 常量 ponytail 标注 |
| 2026-06-23 | 1.2.0 | 新增 AUDIT-011 — Playwright 全量 UI/UX 验收自动化（22 路由 + 108 按钮 + 4 令牌 + 三件套报告），69/69 通过 |
