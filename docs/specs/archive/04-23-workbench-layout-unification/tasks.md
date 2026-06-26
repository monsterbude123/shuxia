# Tasks — 工作台双模式切换：便利模式 / 专家模式

> **关联**: [proposal.md](./proposal.md) | **创建**: 2026-06-25
> **里程碑**: M1 文件清理 → M2 模式切换 → M3 便利模式预设 → M4 全量验收

---

## 依赖关系图

```
M1 (文件清理)
 └── M2 (模式切换)
      ├── M3 (便利模式预设) ─╮
      └─────────────────────── M4 (全量验收)
```

- M2 依赖 M1：删除旧 layout 后路由/App.vue 无残留引用才能正确接入新模式切换
- M3 依赖 M2：`useWorkbenchMode` composable + Switch 控件就绪后便利模式才有"便利"标签
- M4 依赖 M1+M2+M3：全量验收覆盖所有里程碑

---

## M1 文件清理

> **目标**：`rg` 零残留 + `vue-tsc --noEmit` 0 error + `npm run build` 成功
> **覆盖 Spec**: [mock-removal](specs/mock-removal/spec.md) L0-003 ~ L0-007

### 1.1 删除 `WorkbenchLayout.vue`

- [x] **[S]** 删除文件 `frontend/src/layouts/WorkbenchLayout.vue`
  - 验证：`Test-Path frontend/src/layouts/WorkbenchLayout.vue` → `False`
  - 覆盖：L0-003 Scenario 1

### 1.2 删除 `WorkbenchLayoutTrae.vue`

- [x] **[S]** 删除文件 `frontend/src/layouts/WorkbenchLayoutTrae.vue`
  - 验证：`Test-Path frontend/src/layouts/WorkbenchLayoutTrae.vue` → `False`
  - 覆盖：L0-004 Scenario 1

### 1.3 删除 `WorkbenchTraeLeftPanel.vue`

- [x] **[S]** 删除文件 `frontend/src/components/workbench/WorkbenchTraeLeftPanel.vue`
  - 验证：`rg "WorkbenchTraeLeftPanel" frontend/src/` → 空
  - 覆盖：L0-005 Scenario 1-2

### 1.4 清理 `App.vue` 旧 layout 引用

- [x] **[M]** 修改 `frontend/src/App.vue`
  - 移除 `import WorkbenchLayout from "./layouts/WorkbenchLayout.vue"`
  - 移除模板中 `<WorkbenchLayout v-if="isWritingRoute">` 条件渲染，替换为 `<router-view />` 或 `WorkbenchLayoutUnified` 路由驱动的等价视图
  - 验证：`rg "WorkbenchLayout" frontend/src/App.vue` → 空
  - 覆盖：L0-003 Scenario 2-3

### 1.5 清理路由表

- [x] **[M]** 修改 `frontend/src/router/index.ts`
  - 删除 `path: '/workbench-trae'` 的路由注册（含 redirect）
  - 如有 `/workbench` alias，确认其指向 `/writing/novels`（M2 处理，此处仅确保不指向已删除文件）
  - 验证：`rg "workbench-trae|WorkbenchLayoutTrae" frontend/src/router/` → 空
  - 覆盖：L0-004 Scenario 2

### 1.6 验证：全局零残留 + 构建通过

- [x] **[M]** 执行全量验证
  - `rg "WorkbenchLayout\.vue" frontend/src/` → 空
  - `rg "WorkbenchLayoutTrae" frontend/src/` → 空
  - `rg "mockPipelineNodes|mockStreamEvents|mockTasks|mockMessages|mockMarkdownLines" frontend/src/` → 空
  - `npm run typecheck`（即 `vue-tsc --noEmit`）→ 退出码 0
  - `npm run build` → 退出码 0
  - 覆盖：L0-006 Scenario 1-4、L0-003 Scenario 4、L0-004 Scenario 3

### 1.7 重新生成 E2E manifest

- [x] **[S]** `npm run test:e2e:manifest`
  - 验证：生成的路由清单不包含 `WorkbenchLayout.vue` 或 `WorkbenchLayoutTrae.vue` 引用
  - 覆盖：L0-006 Scenario 5

---

## M2 模式切换

> **目标**：Switch 可见、切换即时、localStorage 持久化、路由正确加载对应视图
> **覆盖 Spec**: [layout-switching](specs/layout-switching/spec.md) L4-207 + [route-refactoring](specs/route-refactoring/spec.md) L4-209 ~ L4-214

### 2.1 创建 `useWorkbenchMode` composable

- [x] **[M]** 新建 `frontend/src/composables/useWorkbenchMode.ts`
  - `currentMode: Ref<'convenience' | 'expert'>`，初始化读取 `localStorage.shuxia-workbench-mode`
  - 若 key 不存在或值无效 → 默认 `'convenience'`
  - 若存在旧 key `shuxia-workbench-layout` → 迁移到 `shuxia-workbench-mode`，删除旧值
  - `toggleMode()`：切换值 → 写 localStorage → 触发路由跳转
  - `setMode(mode)`：直接设置值 → 写 localStorage → 触发路由跳转
  - 覆盖：L4-207 Scenario 1-2、L4-209 Scenario 1-2、L4-214（旧 key 迁移风险缓解）

### 2.2 创建 `WorkbenchModeSwitch.vue` toggle 组件

- [x] **[M]** 新建 `frontend/src/components/workbench/WorkbenchModeSwitch.vue`
  - 渲染 Toggle/Switch 控件，左侧标签"便利模式"，右侧标签"专家模式"
  - 使用 `useWorkbenchMode()` composable
  - 当前模式高亮/滑块位置正确
  - 仅在 `isWorkbenchRoute` 为 true 时显示（TopBar 右侧区域），首页 `/`、`/writing/novels`（列表页）等不渲染
  - 覆盖：L4-207 Scenario 3、L4-214 Scenario 1-2、L4-218 Scenario 1-4

### 2.3 修改路由：`/writing/:novelId` 根据 mode 加载对应 view

- [x] **[L]** 修改 `frontend/src/router/index.ts`
  - `/writing/:novelId` 路由组件改为根据 `localStorage.shuxia-workbench-mode` 动态加载：
    - `'convenience'` → 便利模式视图（编辑器+AgentChat 增强版）
    - `'expert'` → `WorkbenchLayoutUnified.vue`
  - `/writing/:novelId/home` 新增路由，渲染 `WritingWorkspaceView.vue`（卡片入口页）
  - 旧 `/writing/:novelId` 不再渲染卡片入口页
  - `/workbench` 别名重定向到 `/writing/novels`
  - 路由守卫适配：`/writing/:novelId/home` 不被 "home" 非数值 novelId 误拦截
  - 覆盖：L4-209 Scenario 1-3、L4-210 Scenario 1-2、L4-211 Scenario 1-3、L4-212 Scenario 1-3

### 2.4 修改首页「进入工作台 →」按钮跳转目标

- [x] **[S]** 修改 `frontend/src/views/HomeView.vue`（或等效首页组件）
  - CTA 按钮跳转到 `/writing/novels`（便利模式默认视图）
  - 无论用户之前是否设置过偏好，首页按钮统一指向便利模式入口
  - 覆盖：L4-213 Scenario 1

### 2.5 验证：模式切换全链路

- [x] **[M]** 执行端到端验证
  - 首次访问（无 localStorage）→ 默认便利模式
  - Switch 控件可见，显示"便利模式"
  - 拨动 Switch → 切换到专家模式，localStorage 写入 `"expert"`
  - 刷新页面 → 保持专家模式
  - 再切回便利模式 → localStorage 写入 `"convenience"`
  - novelId 在切换前后保持不变
  - 覆盖：L4-207 Scenario 1-5、L4-218 Scenario 3-4

---

## M3 便利模式预设

> **目标**：5 个模板可见、点击填入提示词、发送正常工作、底栏信息正确
> **覆盖 Spec**: [convenience-mode](specs/convenience-mode/spec.md) L4-215 ~ L4-218 + [data-layer-unification](specs/data-layer-unification/spec.md) L2-105, L3-151

### 3.1 创建 `presetTemplates` 常量

- [x] **[S]** 新建 `frontend/src/constants/presetTemplates.ts`（或等效常量文件）
  - 包含 5 个 `{ label, prompt }` 条目：
    - "继续写下一段"
    - "检查伏笔"
    - "润色文笔"
    - "扩写场景"
    - "生成对话"
  - 纯前端 JSON 常量，不依赖后端 API
  - 覆盖：L4-215 Scenario 1、L4-215 Scenario 3

### 3.2 创建 `PresetTemplates.vue` 组件

- [x] **[M]** 新建 `frontend/src/components/chat/PresetTemplates.vue`
  - 水平卡片列表，每个卡片显示 `label`
  - 点击卡片 → emit `select` 事件，携带 `prompt` 文本
  - 卡片样式简洁，不遮挡输入框区域
  - 覆盖：L4-215 Scenario 2、L4-215 Scenario 4

### 3.3 嵌入便利模式 Chat 面板 + 数据接入

- [x] **[L]** 修改便利模式 Chat 面板视图
  - 顶部嵌入 `PresetTemplates` 组件，点击后填入提示词到输入框
  - 编辑器内容从 `tabStore` + 后端 API 加载（非硬编码）
  - AgentChat 消息从 `taskPanelStore` 关联的真实 Chat API 渲染
  - 伏笔警告从 `/api/foreshadowing/{novel_id}/warnings` 获取
  - 接入 `taskPanelStore`（任务列表/创建/删除）
  - 接入 `tabStore`（编辑器 Tab/活跃 Tab）
  - 接入 `useModelRouter()`（模型切换）
  - 底栏包含：字数统计、伏笔警告、重复词警告、保存状态
  - 底栏不含：DAG Builder、ModeTab、管线面板、终端面板入口
  - 覆盖：L4-215 Scenario 1-4、L4-217 Scenario 1-3、L2-105 Scenario 1-6、L3-151 Scenario 1-3

### 3.4 验证：便利模式预设 + 数据接入

- [x] **[M]** 执行便利模式全链路验证
  - 5 个模板卡片可见，文字正确
  - 点击任一模板 → 输入框出现对应 prompt，发送按钮 enabled
  - 手动输入任意提示词仍可正常发送
  - `@agent` / `/skill` 引导文案可见
  - 编辑器内容来自真实 API（非硬编码 mock）
  - 伏笔警告来自真实 API
  - 底栏字数统计实时更新
  - 模式切换后数据不丢失
  - 覆盖：L4-215、L4-217、L2-105、L3-151（全部 Scenario）
  - **外部依赖**：后端 API 需正常运行（`/api/foreshadowing/`、`/api/writing/`）

---

## M4 全量验收

> **目标**：typecheck 0 + build 0 + E2E 通过 + vision-audit 通过 + DOC SYNC
> **覆盖**：全部 Spec 验收场景

### 4.1 静态检查

- [x] **[S]** `npm run typecheck`（`vue-tsc --noEmit`）→ 退出码 0
- [x] **[S]** `npm run build` → 退出码 0，构建产物不含已删除 layout chunk

### 4.2 E2E 测试

- [x] **[M]** `npm run test:e2e` → 所有路由加载测试通过
  - 确认 `/workbench-trae` 不存在（已删除）
  - 确认 `/writing/:novelId` 双模式路由正常加载
  - 确认 `/writing/:novelId/home` 卡片入口页正常
  - **外部依赖**：后端需运行，测试小说需存在于数据库中

### 4.3 vision-acceptance（视觉验收）

- [x] **[L]** 按 `视觉验收.md` 三阶段验收
  - Phase 1 页面级：首页 + `/writing/novels`（便利模式）+ `/workbench-unified`（专家模式）+ `/writing/:novelId/home`（卡片入口）
  - Phase 2 交互级：Switch 切换 → 确认视图变化 / 模板卡片点击 → 确认输入框填入 / 首页 CTA 点击 → 确认跳转
  - Phase 3 边界态：便利模式空态（无小说时）、localStorage 清空后首次访问、旧 key `shuxia-workbench-layout` 迁移
  - **外部依赖**：Qwen3-VL-8B-Instruct 模型部署可用（`.env.vision` 配置）、后端运行中

### 4.4 DOC SYNC

- [x] **[M]** 扫描变更涉及模块，更新对应文档
  - ~~`docs/modules/interfaces.md` — 路由变更、双模式入口~~ **撤回**：interfaces.md 是后端 API 文档（含 `interfaces/api/v1/writing.py`），04-23 改动全在前端，不属于该文档范围
  - `docs/modules/engine.md` → 已新增"工作台双模式数据层"章节（v0.7，2026-06-26）
  - 新建 `docs/modules/workbench-layout.md`（v0.7，2026-06-26；未使用 `convenience-mode.md` 是因为双模式统一在 `workbench-layout.md` 描述更连贯）
  - 覆盖 L4-207 / L4-209 ~ L4-218
  - **依赖**：前三阶段全部完成后再执行

> **注脚（2026-06-26 doc-updater 补充）**：原 4.4 任务勾上时未真做 `engine.md` / `workbench-layout.md` 更新（`interfaces.md` 是后端文档本来就不该改）。本次 doc-updater 任务专门修补此虚假完成，4.4 状态保持 `[x]`，但实际文档同步工作由 A.1 / A.2 子步骤承担。

---

## 工作量汇总

| 里程碑 | S | M | L | 合计 |
|--------|---|---|---|------|
| M1 文件清理 | 3 | 3 | 0 | 6 |
| M2 模式切换 | 1 | 3 | 1 | 5 |
| M3 便利模式预设 | 1 | 2 | 1 | 4 |
| M4 全量验收 | 2 | 2 | 1 | 5 |
| **总计** | **7** | **10** | **3** | **20** |

> S=简单（纯删除/单文件常量）、M=中等（涉及多文件协调）、L=复杂（路由改造/视图级变更/全量走查）

---

## 外部依赖清单

| 依赖 | 影响任务 | 说明 |
|------|---------|------|
| 后端 API 运行中 | 3.3, 3.4, 4.2 | 便利模式数据接入 + E2E 测试需要后端提供真实端点 |
| Qwen3-VL-8B-Instruct 部署 | 4.3 | vision-acceptance 视觉审查需要 |
| 测试小说数据 | 4.2 | E2E 测试需要至少一部小说存在于数据库中 |
| `.env.vision` 配置 | 4.3 | Qwen3-VL API 地址和密钥 |
