# Design: 07-01-ux-architecture-refactor

> 编写日期: 2026-06-26
> 状态: draft → review → approved
> 关联 proposal: [proposal.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/proposal.md)
> 本轮决策编号: D1-D8（4 个已 approved 沿用 proposal + 4 个本轮衍生）
> 关联 spec: L1-100 / L2-110~113 / L2-130 / L2-140 / L2-141 / L2-150 / L2-160 / L3-120（11 spec）
> 合并自: 无（前序无相关变更）

---

## 0. 决策摘要（D1-D8 全景）

| 编号 | 决策 | 状态 | 关联 spec |
|------|------|------|-----------|
| D1 | P0-P4 阶段入口仅工作台内 | ✅ approved（proposal） | L2-130 |
| D2 | 6 大 group（home / subculture / writing / workbench / novels / settings） | ✅ approved（proposal） | L1-100 |
| D3 | 章节删除走 FastAPI `@router.delete` | ✅ approved（proposal） | L2-111 |
| D4 | 枚举候选矩阵本 spec 内实现 | ✅ approved（proposal） | L2-141 |
| D5 | sidebar group 折叠状态用 `sessionStorage` 持久化 | 🆕 本轮决策 | L1-100 |
| D6 | `useRouteResolver` 导出为 function composable（vue3 风格） | 🆕 本轮决策 | L1-100 |
| D7 | StageProgress 数据源复用 `api_pipeline_state`（不新增端点） | 🆕 本轮决策 | L2-130 |
| D8 | EnginePanel 走独立路由 `/writing/:novelId/engines`，GlobalAuditView 保留 | 🆕 本轮决策 | L2-140 |

---

## 1. 上下文与目标

### Why

proposal §Why 已基于 gitnexus + Grep + Read 完整验证了 7 项真实缺口：
1. 侧栏 5 项扁平无 group（25 路由零 `meta.group`）
2. `navigate` 函数 17 MAP + `onBookPicked` 同份 MAP 重复（DRY 违反 + dead code）
3. 真实 CRUD 缺口 4 项：卷宗列表 / 章节删除 / 世界构建已构建列表 / 书目编辑
4. 死代码 7 个（修正前 "8 个" 是错的）
5. P0-P4 阶段入口"有意精简"非"未补回"（06-27-fix 决策）
6. 引擎能力后端完整，UI 分散（6 大能力中 4 个完整，1 个后端缺失）
7. 文档脚本与产品代码"双套实现"维护负担

本 design 在此基础上固化决策、拆解 spec、规划任务。

### What

- **架构层**：6 大 group 路由元数据 + sidebar 自动派生 + `useRouteResolver` composable
- **CRUD 层**：补 4 项真实缺口（含 2 项后端新端点：章节删除 + 枚举候选）
- **引擎层**：武戏/文戏从 ChapterWrite 抽出 + 引擎能力统一入口（`/engines`）
- **流水线可视化层**：StageProgress 组件（仅工作台内，遵守 D1）
- **死代码层**：7 文件删除（0 import 验证后）
- **首页层**：剩余职责剥离（去重创建/导入表单）

### 不动范围（继承自 proposal §Non-Goals）

- 不重写后端 API（仅 2 个新端点：章节删除 DELETE + 枚举 POST）
- 不引入新 UI 框架（Naive UI 2.44 + Vue 3）
- 不实现 7 个 W_ workflow 后端 graph（gitnexus 验证 backend 0 命中）
- 不实现 S00-S60 状态文档 UI 入口
- 不实现 Schema 四层表结构 ER 图
- 不实现双层配置 + 场景权重矩阵 UI
- 不重写 `navigate` 为 `router.resolve` 全局风格（C1 用 composable 局部替换）
- 不实现 7 死代码的"软删除"（直接 `DeleteFile`，git 可追溯）

---

## 2. 整体架构图（ASCII）

```
┌──────────────────────────────────────────────────────────────────────────┐
│ TopBar (App.vue)  [≡ 工作区切换器]  [🔍 命令面板 ⌘K]  ...  [用户菜单]     │
└──────────────────────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────────────────────┐
│ Sidebar (n-menu type=group, 6 group, group 折叠状态用 sessionStorage 持久) │
│  ▼ 首页                                                               1项 │
│  ▼ 亚文化库（世界构建/概念注册表/包结构/库浏览）                      4项 │
│  ▼ 写作模块（章节/全局审计/引擎能力/世界/角色/...)                  13项 │
│  ▼ 工作台（统一布局/动态路由/便利模式）                              3项 │
│  ▼ 书目管理（书目列表/卷宗/章节删除）                                3项 │
│  ▼ 设置（模型/规则/技能）                                            3项 │
└──────────────────────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────────────────────┐
│ router-view (主区)                                                      │
│                                                                          │
│ ┌─ /writing/:novelId (工作台主视图) ────────────────────────────────────┐ │
│ │ StageProgress  (5 阶段 / gates / 子任务进度 / Agent 链)             │ │
│ │ ┌─ 主编辑区 ─────────────────┐ ┌─ 右侧 EnginePanel (武戏/文戏堆叠) ┐│ │
│ │ │ 章节正文                   │ │  [EnginePanel combat]            ││ │
│ │ │  (含 split-view 抽屉：     │ │  [EnginePanel drama]             ││ │
│ │ │   原始大纲 vs 正文)        │ │                                  ││ │
│ │ └────────────────────────────┘ └──────────────────────────────────┘│ │
│ │ ChapterHeader: [对比] [保存] [删除章节] (n-popconfirm 二次确认)     │ │
│ └────────────────────────────────────────────────────────────────────┘ │
│                                                                          │
│ ┌─ /writing/:novelId/engines (引擎能力统一入口) ───────────────────────┐ │
│ │ 6 Tab: [六维] [涟漪] [主题] [武戏] [文戏] [枚举]                     │ │
│ │  前 3 复用 GlobalAuditView 现有图表 / 武戏+文戏 EnginePanel / 枚举   │ │
│ │  EngineEnumeratePanel                                              │ │
│ └────────────────────────────────────────────────────────────────────┘ │
│                                                                          │
│ ┌─ /writing/:novelId (书目管理视图) ──────────────────────────────────┐ │
│ │ 3 Tab: [基本信息] [章节] [卷宗]                                      │ │
│ │  [编辑] 按钮 → n-drawer 接 api_update_novel                          │ │
│ │  卷宗 Tab 列表 → 点击跳 /writing/:novelId/volume/:n                 │ │
│ └────────────────────────────────────────────────────────────────────┘ │
│                                                                          │
│ ┌─ /world-builder (世界构建) ──────────────────────────────────────────┐ │
│ │ 左侧"已构建世界"侧栏（n-drawer < 1024px）→ 加载到主编辑区            │ │
│ │ 主区: 世界实体/关系图                                                 │ │
│ └────────────────────────────────────────────────────────────────────┘ │
│                                                                          │
│ ┌─ / (首页) ──────────────────────────────────────────────────────────┐ │
│ │ 欢迎语 + 4 快捷入口（书目管理/导入包/亚文化库/设置）+ 侧栏 3 KPI     │ │
│ │  已删：创建作品表单 / 导入包卡片 / P0-P4 流水线入口（U03/U04/U07）   │ │
│ └────────────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────┘

数据流 (URL query + 路由 meta):
  路由表 (router/index.ts) — 25 路由 + meta.{group, order, label, icon}
      ⇅ 派生 (computed)
  Sidebar 6 group 列表 (App.vue menuOptions)
      ⇅ 点击
  useRouteResolver().resolve(key, novelId) — 抽离 17 MAP dead code
      ⇅ 写回
  router.push(resolved)
```

---

## 3. 编号决策 D1..D8

### D1. P0-P4 阶段入口位置：仅工作台内（已 approved）

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 恢复侧栏 P0-P4 5 项 | 与"完整流水线"心智模型一致 | 破坏 06-27-fix 扁平精简决策 / 侧栏膨胀 / 与 6 大 group 重叠 | 高：推翻前序决策 |
| B: **仅工作台内放入口**（选中） | 保留 06-27-fix 扁平精简 / 工作台用户必看 / 上下文集中 | 用户离开工作台看不到 P0-P4 状态 | 低 |
| C: 首页放 P0-P4 入口 | 全局可见 | 与 U07 已修复的"P0-P4 入口移除"冲突 | 高 |

**选中理由**：
- 06-27-fix W01 已删除首页 P0-P4 入口（[06-27 tasks.md:99](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/06-27-04-23-fixes/tasks.md#L99)），方案 A/C 推翻前序决策
- 用户进入工作台（`/writing/:novelId`）目的就是推进流水线，阶段进度上下文最集中
- StageProgress 组件高度 ≤ 80px（spec L2-130 scenario "组件位置"），不抢编辑区
- proposal §决策点 D1 已明确倾向 B

**影响 spec**：
- L2-130 scenario "组件位置仅工作台内（D1 决策）" — 侧栏不新增 P0-P4
- L2-130 scenario "组件位置" — `WritingWorkspaceView.vue` 顶部

**实现要点**：
- 新建 `frontend/src/components/writing/StageProgress.vue`
- 在 `WritingWorkspaceView.vue` 主区顶部 `<StageProgress :novel-id="route.params.novelId" />`
- 不在 `App.vue::menuOptions` 加 P0-P4 路由
- 路由表 `meta.group='workbench'` 保持现状（工作台 group 已有 3 项）

---

### D2. 6 大 group 划分（已 approved）

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 用户口径 5 group（首页/亚文化/书目/工作台/设置） | 与用户心智模型一致 | "写作模块"内 13 路由散落无 group / 工作台与书目管理交叉 | 中 |
| B: **6 group（首页/亚文化/写作/工作台/书目/设置）**（选中） | 写作 13 路由集中 / 路由表 group 划分清晰 / 与"功能模块"心智模型一致 | 与用户 5 group 口径不一致（[memory 2026-06-26](file:///c:/Users/septe/.trae-cn/memory/projects/-d-workspace-ai-dev-shuxia/20260626/topics.md)） | 低：可解释 |
| C: 7+ group（细粒度） | 灵活 | 过度细分 / 侧栏过长 | 高 |

**选中理由**：
- 写作模块 13 路由（`/writing/:novelId/cast` `/writing/:novelId/audit` `/writing/:novelId/engines` 等）若不独立 group，全部散入"首页"或"亚文化库"明显不合理
- "工作台"是布局概念（`WorkbenchLayoutUnified` 等），与"写作模块"路由维度正交，不可合并
- 6 group 与 `meta.group` enum 强约束，typo 即编译失败（spec L1-100 scenario "6 大 group 值枚举"）
- 提案 R7 标注"决策点"已 approved 走 6 group

**影响 spec**：
- L1-100 scenario "6 大 group 值枚举" — `home`/`subculture`/`writing`/`workbench`/`novels`/`settings`
- L1-100 scenario "路由表携带 group 元数据" — 25 路由逐个加 meta

**实现要点**：
- 新建 `frontend/src/constants/routeGroups.ts`：
  ```ts
  export type RouteGroup = 'home' | 'subculture' | 'writing' | 'workbench' | 'novels' | 'settings'
  export const ROUTE_GROUP_LABELS: Record<RouteGroup, string> = {
    home: '首页', subculture: '亚文化库', writing: '写作模块',
    workbench: '工作台', novels: '书目管理', settings: '设置',
  }
  export const ROUTE_GROUP_ORDER: RouteGroup[] = ['home', 'subculture', 'writing', 'workbench', 'novels', 'settings']
  ```
- 路由表逐个补 `meta: { group, order, label, icon? }`（25 路由 × 1 行）
- 侧栏 `App.vue::menuOptions` 重写为按 `meta.group` 分组 + `n-menu type="group"` 渲染

---

### D3. 章节删除后端 API 走 FastAPI `@router.delete`（已 approved）

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 复用 `writing_structure.py` 现有 `api_delete_chapter_cast` 扩展 | 减少新文件 | 该函数仅删 `chapter_cast` 关系，无主表删除 / 路由语义混淆 | 中 |
| B: **新增 `writing_chapter.py::@router.delete` 端点**（选中） | FastAPI 标准 / 职责清晰（章节删除是写操作 / 章节操作） / 不污染读端点文件 | 需在 `writing_chapter.py` 新增函数 | 低 |
| C: REST 风格 `POST /api/v1/writing/{novelId}/chapter/{n}/delete` | 兼容老客户端 | 非 RESTful / 与已有 DELETE 风格不一致 | 高 |

**选中理由**：
- FastAPI `@router.delete` 是项目标准（[evaluate_service.py:183-233](file:///d:/workspace/ai-dev/shuxia/backend/subculture/services/evaluate_service.py) 等大量已有端点）
- 章节删除是"章节生命周期"操作（与 `writing_chapter.py` 已有的 `api_write_chapter` / `api_pipeline_state` 同域）
- 事务性要求（chapters + chapter_cast + pipeline_states 三表级联）单独端点便于集中管理
- spec L2-111 scenario "删除事务回滚" 明确需事务边界

**影响 spec**：
- L2-111 scenario "后端 DELETE 端点" — `DELETE /api/v1/writing/{novel_id}/chapter/{chapter_num}`
- L2-111 scenario "删除事务回滚" — 事务边界在端点内

**实现要点**：
- `backend/interfaces/api/v1/writing_chapter.py` 新增：
  ```python
  @router.delete("/{novel_id}/chapter/{chapter_num}")
  async def api_delete_chapter(novel_id: str, chapter_num: int, db = Depends(get_db)):
      # 1. 查 ch-{novel_id}-{chapter_num} 是否存在
      # 2. BEGIN; DELETE chapter_cast; UPDATE/DELETE pipeline_states; DELETE chapters; COMMIT
      # 3. 返回 { deleted_chapter_id, affected_casts, affected_pipeline }
  ```
- 失败 → ROLLBACK + 500 + `{"error": "delete_failed"}`
- 章节不存在 → 404 + `{"error": "chapter_not_found"}`

---

### D4. 枚举候选矩阵本 spec 内实现（已 approved）

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 仅前端矩阵展示（后端延后） | 本 spec 范围小 | 候选生成需后端快照提取 + 约束过滤，徒手前端不可能 | 高：不可行 |
| B: **本 spec 内后端端点 + 前端矩阵实现**（选中） | 完整端到端 / 用户立即可用 / spec L2-141 范围已 approved | 实现量大 | 中：需 2-3 人日 |
| C: 列 P2 后续 spec | 范围小 | 引擎能力统一入口少一个 Tab，意义打折 | 高：半成品 |

**选中理由**：
- proposal §决策点 D4 已明确走本 spec 内
- `api_engine_panel_aggregation` 已有武戏/文戏 2 Tab 抽出，枚举是补完"6 大能力"统一入口的必要最后一块
- 评分算法权重（logic 40% / surprise 35% / theme 25%）已固定，无需产品决策
- 候选生成采用模板化（spec L2-141 Open Question 倾向"模板化生成"避免 LLM 依赖）

**影响 spec**：
- L2-141 全部 — 后端端点 + 前端 EngineEnumeratePanel
- L2-140 scenario "6 Tab 渲染" — 枚举 Tab 接入

**实现要点**：
- 后端：`backend/subculture/services/enumerate_service.py`（新建）+ `backend/interfaces/api/v1/writing_chapter.py` 新增 `POST /{novel_id}/enumerate`
- 算法复用：[references/shuxia-novel-engine/scripts/enumerate.py](file:///d:/workspace/ai-dev/shuxia/docs/references/shuxia-novel-engine/scripts/enumerate.py) 的 `_extract_snapshot` + 四层约束 + 三维评分（spec L2-141 scenario "算法复用"）
- 前端：`frontend/src/components/engine/EngineEnumeratePanel.vue`（新建）
- 接入：`EngineHubView.vue` 新增第 6 Tab「枚举」

---

### D5. sidebar group 折叠状态持久化：`sessionStorage`（本轮衍生）

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 不持久化（每次刷新全展开） | 实现最简 | 用户展开习惯被破坏 / 每次刷新手动展开 group | 中 |
| B: **`sessionStorage` 持久化**（选中） | 单次会话内记住用户展开态 / 关闭浏览器后重置（不污染长期偏好） / 容量充足 | 跨标签页不共享（可接受） | 低 |
| C: `localStorage` 持久化 | 跨会话记住 | 用户长期偏好绑定 / 多用户共享电脑污染 / "上次展开的 group 莫名其妙的状态" | 中 |
| D: 路由 meta 记忆（`?collapsed=writing`） | URL 可分享 | URL 噪音 / 与现有 URL 状态（`?tab=volumes`）冲突 | 中 |

**选中理由**：
- 用户语义是"这次会话的工作状态"而非"永久偏好"：今天的 4 group 展开 vs 明天的 5 group 展开可能完全不同
- `sessionStorage` 容量上限 5-10MB 远超 6 group 状态需求
- 多用户共享电脑（开发/办公场景）下，`localStorage` 会污染其他用户偏好
- 路由 meta 记忆（方案 D）会让 URL 变长且与 L1-100 已有的 URL 状态（`?tab=volumes` / `?entry=xxx`）职责冲突

**影响 spec**：
- L1-100 scenario "group 折叠/展开" — 持久化用 sessionStorage
- L1-100 scenario "当前路由高亮" — 自动展开当前 group 覆盖持久化（避免 route 切换看不到高亮）

**实现要点**：
- App.vue 新增 `expandedGroups: ref<Record<RouteGroup, boolean>>`，初始化从 `sessionStorage.getItem('shuxia.expandedGroups')` 读
- `n-menu` 折叠事件 → 更新 ref + 同步写 `sessionStorage`
- 路由变化时计算当前路由 `meta.group` → 强制 `expandedGroups[currentGroup] = true`（覆盖持久化）
- 写入用 `try/catch` 包裹（隐私模式 sessionStorage 不可用时不抛错）

---

### D6. `useRouteResolver` composable 签名：function composable（vue3 风格，本轮衍生）

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 导出 `class RouteResolver` | OOP 风格 / 单一实例 | 与项目现有 `useXxx` composable 风格不一致 / 强类型不便 / spec L1-100 明确"composable 导出" | 中 |
| B: **导出 `function useRouteResolver()` 返回 `{ resolve }`**（选中） | 与项目 `usePackageActions` / `useSubcultureLibrary` 风格一致 / vue3 习惯 / 自动响应式 | 单例需模块级变量（可接受） | 低 |
| C: 导出 `function resolveRoute(key, novelId?)` 纯函数 | 最简 | 无 router 依赖注入（需传 `router` 参数） / 与 composable 语义不符 | 中 |

**选中理由**：
- 项目已有 [frontend/src/views/subculture/composables/usePackageActions.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/subculture/composables/usePackageActions.ts) 的 function composable 范式
- spec L1-100 scenario "composable 导出 resolve 函数" 明确签名 `useRouteResolver()` 返回 `{ resolve(key, novelId?): string }`
- 内部需 `useRouter()`（vue-router composable）必须在 setup 上下文调用，class 方案不便

**影响 spec**：
- L1-100 scenario "composable 导出 resolve 函数" — 函数式 composable
- L1-100 scenario "App.vue navigate 函数改用 composable" — navigate 函数体 ≤ 10 行

**实现要点**：
- 新建 `frontend/src/composables/useRouteResolver.ts`：
  ```ts
  export function useRouteResolver() {
    const router = useRouter()
    function resolve(key: string, novelId?: string): string {
      // 1. 顶级路由直接返回 key
      // 2. 写作子路由（/writing/cast 等）+ novelId → router.resolve({ name, params: { novelId } })
      // 3. 写作子路由无 novelId → 兜底返回 '/writing/novels'
      // 4. 未识别 key → 原样返回
    }
    return { resolve }
  }
  ```
- App.vue `navigate` 函数改为：
  ```ts
  const routeResolver = useRouteResolver()
  function navigate(key: string) {
    if (key === '_pipeline_header') return
    const novelId = currentNovelId.value
    if (needsNovelId(key) && !novelId) {
      pendingMenuKey.value = key
      showBookPicker.value = true
      return
    }
    const resolved = routeResolver.resolve(key, novelId)
    router.push(resolved)
  }
  ```
- `onBookPicked` 同样调 `routeResolver.resolve(pendingMenuKey.value, pickedNovelId)`

---

### D7. StageProgress 数据源：复用 `api_pipeline_state`（本轮衍生）

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 新增 `GET /api/v1/writing/{novelId}/pipeline/expanded` 端点 | 前端数据更全（如加入子任务进度） | 后端改造成本 / 现有 `api_pipeline_state` 已被 7 API 依赖，新端点重复职责 | 中 |
| B: **复用现有 `api_pipeline_state`**（选中） | 后端零变更 / gitnexus impact 验证 7 API 依赖 / 子任务进度从 `task_history` 表直接查（已有） | 需前端组合 2 数据源（pipeline_state + task_history） | 低 |
| C: SSE 实时推送 | 实时性好 | 后端需新增 SSE 端点 / 项目无 SSE 实践 | 高：超出 scope |

**选中理由**：
- gitnexus impact 验证 `api_pipeline_state` 已被 7 API 调用，后端逻辑完整
- `task_history` 表已存在，前端可独立查询补全子任务进度
- proposal §C4 明确"无后端改动"
- SSE（方案 C）需要新增端点，超出 spec L2-130 Non-Goal

**影响 spec**：
- L2-130 scenario "5 阶段状态展示" — 数据源 `api_pipeline_state.stages`
- L2-130 scenario "子任务进度" — 数据源 `task_history` 表
- L2-130 scenario "螺旋门禁（gates）状态" — 数据源 `api_pipeline_state.gates`

**实现要点**：
- 新建 `frontend/src/composables/usePipelineState.ts`：
  ```ts
  export function usePipelineState(novelId: Ref<string>) {
    const stages = ref<PipelineStage[]>([])
    const gates = ref<PipelineGate[]>([])
    const tasks = ref<TaskHistory[]>([])
    async function refresh() {
      const state = await apiGetPipelineState(novelId.value)
      stages.value = state.stages
      gates.value = state.gates
      // 独立查 task_history
      tasks.value = await apiGetTaskHistory(novelId.value)
    }
    let timer: number | null = null
    onMounted(() => { refresh(); timer = setInterval(refresh, 5000) })
    onUnmounted(() => { if (timer) clearInterval(timer) })
    return { stages, gates, tasks, refresh }
  }
  ```
- StageProgress.vue 接 composable，渲染 5 阶段节点 + gates popover + 子任务进度条

---

### D8. EnginePanel 路由形态：独立路由 `/engines`，GlobalAuditView 保留（本轮衍生）

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| A: 扩展 GlobalAuditView 加 3 Tab | 不新增路由 | `/audit` 路由名语义混淆（审计 ≠ 引擎能力全集） / 路径不可分享 6 Tab 全集 | 高：语义错位 |
| B: **新增 `/writing/:novelId/engines` 独立路由**（选中） | 路由名清晰 / URL 可分享 / 6 Tab 全集可独立访问 / GlobalAuditView 现状不变（向后兼容） | 路由数 +1 | 低 |
| C: 直接在 ChapterWrite 内嵌 6 Tab 抽屉 | 不新增路由 | 抽屉内容拥挤 / 上下文不集中 | 中 |

**选中理由**：
- spec L2-140 scenario "引擎能力统一入口路由" 明确走独立路由
- GlobalAuditView 现有 3 Tab 是 06-26 周期成果，72 tests GREEN（不破坏）
- 独立路由支持 URL 分享（"这个作品的引擎能力报告"）
- ChapterWrite 已有右侧 EnginePanel（武戏/文戏），EngineHubView 是"全集"层级

**影响 spec**：
- L2-140 scenario "路由注册" — `name='engine-hub'`, `meta.group='writing'`
- L2-140 scenario "深链访问" — `/writing/:novelId/engines` 直接加载 EngineHubView

**实现要点**：
- 路由表新增：
  ```ts
  {
    path: '/writing/:novelId/engines',
    name: 'engine-hub',
    component: () => import('@/views/writing/EngineHubView.vue'),
    meta: { group: 'writing', order: 8, label: '引擎能力' },
  }
  ```
- 新建 `frontend/src/views/writing/EngineHubView.vue`：6 Tab 容器
- 前 3 Tab（六维/涟漪/主题）复用 GlobalAuditView 现有图表组件（提取为子组件或函数）
- 武戏/文戏渲染 EnginePanel
- 枚举渲染 EngineEnumeratePanel

---

## 4. 数据流与状态管理

### 4.1 路由元数据 → sidebar 派生

```
router/index.ts（25 路由 + meta.{group, order, label, icon}）
    ↓
const routesByGroup = computed(() => {
  return router.getRoutes()
    .filter(r => r.meta?.group)
    .reduce((acc, r) => {
      const g = r.meta.group as RouteGroup
      acc[g] = acc[g] || []
      acc[g].push({ path: r.path, name: r.name, order: r.meta.order, label: r.meta.label, icon: r.meta.icon })
      return acc
    }, {} as Record<RouteGroup, RouteMetaItem[]>)
})
    ↓
n-menu type="group" 渲染（App.vue::menuOptions）
```

### 4.2 `useRouteResolver` 调用流

```
App.vue navigate(key) — 17 MAP 干死
  ↓
useRouteResolver().resolve(key, novelId)
  ├─ 顶级 key (以 / 开头 + 无 novelId 需求) → 直接返回 key
  ├─ 写作子 key + novelId → router.resolve({ name, params: { novelId } }).href
  ├─ 写作子 key + 无 novelId → 兜底 '/writing/novels'
  └─ 未识别 key → 原样返回（让 Vue Router 处理）
  ↓
router.push(resolved)

onBookPicked(novelId) — 移除同份 MAP
  ↓
routeResolver.resolve(pendingMenuKey.value, novelId) — 一次调用
  ↓
router.push(resolved)
```

### 4.3 引擎能力数据流

```
EngineHubView.vue（/engines）
  ├─ useEnginePanel(novelId)  ← 武戏 + 文戏（composable）
  ├─ useGlobalAudit(novelId)  ← 六维 + 涟漪 + 主题（composable，从 GlobalAuditView 抽出）
  └─ useEnumerate(novelId)    ← 枚举（POST /enumerate，spec L2-141）
  ↓
6 Tab 渲染：
  - 六维: <RadarChart :data="sixDim" />
  - 涟漪: <RippleGraph :data="ripple" />
  - 主题: <ThemeHeatmap :data="theme" />
  - 武戏: <EnginePanel type="combat" :score="combatScore" />
  - 文戏: <EnginePanel type="drama" :score="dramaScore" />
  - 枚举: <EngineEnumeratePanel :novel-id :chapter-num />

跨 Tab 状态保持: keep-alive + tab key 缓存
```

### 4.4 StageProgress 轮询

```
WritingWorkspaceView.vue
  └─ <StageProgress :novel-id="route.params.novelId" />
       └─ usePipelineState(novelId)
            ├─ stages = apiGetPipelineState()
            ├─ gates = apiGetPipelineState()
            └─ tasks = apiGetTaskHistory()
       └─ setInterval(refresh, 5000)
       └─ onUnmounted clearInterval
```

---

## 5. 组件复用边界

### 5.1 新增组件 / 文件

| 组件 / 文件 | 路径 | 职责 | 关联 spec |
|------------|------|------|-----------|
| `useRouteResolver.ts` | [frontend/src/composables/](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/useRouteResolver.ts) | 抽离 17 MAP 硬编码 + onBookPicked 重复 | L1-100 |
| `routeGroups.ts` | [frontend/src/constants/](file:///d:/workspace/ai-dev/shuxia/frontend/src/constants/routeGroups.ts) | 6 group 类型 + label + order 常量 | L1-100 |
| `StageProgress.vue` | [frontend/src/components/writing/](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/writing/StageProgress.vue) | 工作台 5 阶段进度组件 | L2-130 |
| `usePipelineState.ts` | [frontend/src/composables/](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/usePipelineState.ts) | 流水线状态 composable（5s 轮询） | L2-130 |
| `EngineHubView.vue` | [frontend/src/views/writing/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/EngineHubView.vue) | 引擎能力统一入口（6 Tab） | L2-140 |
| `useEnginePanel.ts` | [frontend/src/composables/](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/useEnginePanel.ts) | 武戏 + 文戏 composable（从 ChapterWrite 抽出） | L2-140 |
| `EnginePanel.vue` | [frontend/src/components/engine/](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/engine/EnginePanel.vue) | 武戏/文戏独立面板（雷达图 + 维度细项） | L2-140 |
| `useEnumerate.ts` | [frontend/src/composables/](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/useEnumerate.ts) | 枚举候选 composable（POST /enumerate） | L2-141 |
| `EngineEnumeratePanel.vue` | [frontend/src/components/engine/](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/engine/EngineEnumeratePanel.vue) | 枚举矩阵表格 | L2-141 |
| `enumerate_service.py` | [backend/subculture/services/](file:///d:/workspace/ai-dev/shuxia/backend/subculture/services/enumerate_service.py) | 候选生成核心算法 | L2-141 |
| `NovelEditDrawer.vue` | [frontend/src/views/writing/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/NovelEditDrawer.vue) | 书目编辑抽屉（接 api_update_novel） | L2-113 |
| `VolumeList.vue` | [frontend/src/views/writing/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/VolumeList.vue) | 卷宗列表（嵌入 NovelManage 卷宗 Tab） | L2-110 |
| `WorldHistorySidebar.vue` | [frontend/src/views/world-builder/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/world-builder/WorldHistorySidebar.vue) | 已构建世界侧栏 | L2-112 |
| `SplitViewPanel.vue` | [frontend/src/components/common/](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/common/SplitViewPanel.vue) | 通用 split-view 泛型组件 | L3-120 |
| `useChapterDiff.ts` | [frontend/src/composables/](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/useChapterDiff.ts) | 章节大纲 vs 正文 diff composable | L3-120 |
| `enumerate.py` | [backend/interfaces/api/v1/](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_chapter.py) | 新增 POST 端点（注册到 writing_chapter.py） | L2-141 |
| `api_delete_chapter` | [backend/interfaces/api/v1/](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_chapter.py) | 新增 DELETE 端点 | L2-111 |

### 5.2 修改组件

| 组件 | 路径 | 变更范围 | 关联 spec |
|------|------|----------|-----------|
| `router/index.ts` | [frontend/src/router/](file:///d:/workspace/ai-dev/shuxia/frontend/src/router/index.ts) | 25 路由逐个加 `meta.{group, order, label, icon}` + 新增 `/engines` 路由 | L1-100, L2-140 |
| `App.vue` | [frontend/src/](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue) | `navigate` 改用 `useRouteResolver` + `onBookPicked` 去重 + `expandedGroups` sessionStorage + sidebar 6 group 渲染 | L1-100, D5, D6 |
| `ChapterWrite.vue` | [frontend/src/views/writing/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue) | 抽出 `useEnginePanel` + 右侧 EnginePanel 集成 + "删除章节"按钮 + "对比"按钮 split-view | L2-111, L2-140, L3-120 |
| `NovelManage.vue` | [frontend/src/views/writing/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/NovelManage.vue) | 新增"卷宗"Tab + "编辑"按钮 Drawer 入口 | L2-110, L2-113 |
| `WorldBuilderView.vue` | [frontend/src/views/world-builder/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/world-builder/WorldBuilderView.vue) | 新增"已构建世界"侧栏 | L2-112 |
| `ParseDiffPanel.vue` | [frontend/src/views/subculture/components/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/subculture/components/ParseDiffPanel.vue) | 改为薄壳，调用 `SplitViewPanel<T>` + 注入 subculture 业务字段映射 | L3-120, D5 |
| `HomeView.vue` | [frontend/src/views/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/HomeView.vue) | 移除"创建作品"表单 + "导入包"卡片，保留 4 快捷入口 + 欢迎语 + 3 KPI | L2-160 |
| `WritingWorkspaceView.vue` | [frontend/src/views/writing/](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/WritingWorkspaceView.vue) | 顶部新增 `<StageProgress>` | L2-130 |
| `writing_chapter.py` | [backend/interfaces/api/v1/](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_chapter.py) | 新增 `api_delete_chapter` (DELETE) + `api_enumerate` (POST) | L2-111, L2-141 |

### 5.3 保留契约（不动）

- `ParseDiffPanel.vue` Props：`entryId` / `sourceFile` / `parsedContent`（D5 决策继承 06-26）
- `ParseDiffPanel.vue` Emits：`close` / `navigate-to-file` / `reparse-doc`
- `GlobalAuditView.vue` 现有 3 Tab 全部保留（spec L2-140 明确"现状不变"）
- 后端 `api_pipeline_state` 接口签名不变（spec L2-130 复用）
- 后端 `api_update_novel` 接口签名不变（spec L2-113 复用）
- 后端 `api_list_volumes` 接口签名不变（spec L2-110 复用）
- 后端 `api_list_worlds` 接口签名不变（spec L2-112 复用）

---

## 6. 迁移计划

### 6.1 变更分组（按并发组）

| 组 | 任务 | 并发性 | 风险 |
|----|------|--------|------|
| **A** | 后端 2 个新端点（章节删除 + 枚举） | ⭐ 独立 | 各自测试 |
| **B** | 路由表 `meta.group` + App.vue sidebar 6 group + `useRouteResolver` | ⭐ 内部三 Task 需串行（先 meta，再 sidebar，最后 composable） | sidebar 渲染正确性 |
| **C** | 死代码清理（7 文件） | ⭐ 独立（**最后做**） | 误删 |
| **D** | CRUD 4 项（卷宗/章节删除前端/世界列表/书目编辑） | ⭐ 内部 4 Task 独立 | 各自 UI 一致性 |
| **E** | split-view 扩展（SplitViewPanel + ChapterWrite 集成） | 依赖 ParseDiffPanel 现状 | 契约保留 |
| **F** | StageProgress 组件 + 工作台内入口 | 独立 | 数据流 |
| **G** | EnginePanel + 武戏/文戏独立化 + 引擎统一入口 | 内部 3 Task 串行 | ChapterWrite 集成 |
| **H** | 首页精简（最后做） | 独立 | 视觉一致性 |

### 6.2 灰度策略

- 组 A/B/D/F/G：独立合并，互不阻塞
- 组 E：依赖 ParseDiffPanel 现状（不动），独立合并
- 组 C：**最后做**（所有其他 Task 完成后），单次 commit `git commit -m "chore(deadcode): remove 7 verified dead-code files"`
- 组 H：最后做（首页是用户首屏，独立 commit）
- 路由表 `meta.group` 改造是全局风险点（影响所有路由）→ 组 B 的 Task 1 先跑，验证后跑 Task 2/3

### 6.3 数据兼容

- 路由表 `path` + `name` **不变**（spec L1-100 scenario "路径与 name 不变"）
- URL `?tab=volumes` 等已有 query 兼容（spec L1-100 路由表改动向后兼容）
- 后端 API 0 变更（仅 2 新端点）
- 6 group 元数据是新增字段，老路由无 meta 时 sidebar 跳过（容错）

---

## 7. 风险与缓解

### R1. 路由表 `meta.group` 改造影响现有路由（继承自 proposal R1）

**风险**：25 路由加 `meta` 字段时若 typo group 字符串，导致侧栏渲染缺失。

**缓解**：
- 用 TypeScript `RouteGroup` enum 约束（[routeGroups.ts D2 实现要点](file:///d:/workspace/ai-dev/shuxia/frontend/src/constants/routeGroups.ts)），typo 即编译失败
- spec L1-100 scenario "6 大 group 值枚举" 单测覆盖 6 值
- 实施前用 `gitnexus impact("router/index.ts")` 检查所有路由引用方

### R2. 死代码删除需 0 import 验证（继承自 proposal R2）

**风险**：7 文件删除前若漏查 import，编译失败。

**缓解**：
- spec L2-150 scenario "7 文件全仓 import 验证" — `Grep "from.*<FileName>"` + `Grep "import.*<FileName>"` 双查
- 实施前用 `npx gitnexus analyze` 跑完整索引
- 7 文件分散在 3 目录，删除按目录分组（spec L2-150 scenario "按目录批量删除"）
- 删除后跑 `npm run typecheck`（spec L2-150 scenario "类型检查通过"）

### R3. 武戏/文戏从 ChapterWrite 抽出丢失上下文（继承自 proposal R4）

**风险**：`useEnginePanel` composable 必须保留 `editorContent` 依赖，否则响应式丢失。

**缓解**：
- spec L2-140 scenario "调用等价" 明确"返回相同数据结构，响应式行为不变"
- 实施前用 `gitnexus impact("ChapterWrite.vue::combatScore")` 检查所有引用
- 单元测试覆盖响应式依赖（watch `editorContent` → 自动重算）

### R4. `navigate` 函数 `routeResolver` 重构影响其他模块（继承自 proposal R5）

**风险**：`navigate` 是 17 处调用入口，重构需 `gitnexus impact("App.vue::navigate")` 全面验证。

**缓解**：
- spec L1-100 scenario "navigate 函数瘦身" 明确函数体 ≤ 10 行
- 行为兼容：保留 `_pipeline_header` 守卫 + 选书兜底逻辑
- 单元测试覆盖 17 个 key 全部 resolve 正确路径
- code review 检查所有 `navigate(` 调用方

### R5. EngineHubView 与 GlobalAuditView 数据共享（新增 R8）

**风险**：EngineHubView 前 3 Tab 复用 GlobalAuditView 现有图表组件，若直接复用组件需传 novelId 触发重新加载。

**缓解**：
- 提取 `useGlobalAudit(novelId)` composable，EngineHubView 与 GlobalAuditView 均调同一 composable
- 跨 Tab 状态保持用 `keep-alive` 包裹 Tab 组件
- 单元测试覆盖 novelId 变化时数据刷新

### R6. StageProgress 5s 轮询性能与泄漏（新增 R9）

**风险**：工作台长时间停留导致重复请求 + 切换页面后 timer 泄漏。

**缓解**：
- composable `onMounted` 注册 timer + `onUnmounted` `clearInterval`（spec L2-130 scenario "切换页面后停止轮询"）
- 数据加 1s debounce（避免状态频繁变化触发无意义 UI 刷新）
- 失败时降级为灰色占位 + 重试（spec L2-130 scenario "pipeline_state API 失败"）

### R7. split-view 在 ChapterWrite 内的位置与编辑能力冲突（新增 R10）

**风险**：split-view 在编辑区下方展开可能挤压编辑空间，spec L3-120 Open Question 倾向"下方展开"。

**缓解**：
- spec L3-120 Open Question 倾向"编辑区下方展开"（保留编辑能力）
- split-view 高度默认 50% 视口，可拖拽调整
- 关闭按钮一键折叠（spec L3-120 scenario "关闭 split-view"）
- 章节无大纲时禁用对比按钮（spec L3-120 Open Question 第 4 项）

### R8. 6 group 划分与用户心智模型偏差（继承自 proposal R7）

**风险**：用户在 [memory 2026-06-26](file:///c:/Users/septe/.trae-cn/memory/projects/-d-workspace-ai-dev-shuxia/20260626/topics.md) 给出 5 group 口径，本变更 6 group 不一致。

**缓解**：
- proposal §决策点 D2 已 approved 走 6 group，决策已 closed
- "写作模块"独立 group 解释合理（13 路由 + 与工作台/书目管理正交维度）
- 后续根据用户反馈再调整（不在本 spec 范围）

### R9. 文档脚本与 backend 双套实现维护负担（继承自 proposal R6）

**风险**：[docs/references/shuxia-novel-engine/scripts/](file:///d:/workspace/ai-dev/shuxia/docs/references/shuxia-novel-engine/scripts) 与 [backend/subculture/services/](file:///d:/workspace/ai-dev/shuxia/backend/subculture/services) 重复逻辑。

**缓解**：
- 本 spec 明确"以 backend 为准，docs/scripts 仅作参考/归档"（proposal §C7）
- 枚举算法复用参考脚本（spec L2-141 scenario "算法复用"）但迁移到 backend 后，docs/scripts 标 DEPRECATED
- 不引入自动同步机制（proposal §R6 明确）

---

## 8. 关联 spec 索引

| Capability 编号 | spec 文件 | 涉及决策 | 涉及后端端点 | 涉及前端文件 |
|----------------|-----------|---------|------------|------------|
| L1-100 module-grouping | [module-grouping/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/module-grouping/spec.md) | D2 / D5 / D6 | ❌ 无 | router/index.ts, App.vue, useRouteResolver.ts, routeGroups.ts |
| L2-110 crud-volume-list | [crud-volume-list/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/crud-volume-list/spec.md) | D2 | api_list_volumes（已有） | NovelManage.vue, VolumeList.vue |
| L2-111 crud-chapter-delete | [crud-chapter-delete/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/crud-chapter-delete/spec.md) | D3 | **新增** DELETE /writing/{novelId}/chapter/{n} | ChapterWrite.vue, writing_chapter.py |
| L2-112 crud-world-history | [crud-world-history/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/crud-world-history/spec.md) | — | api_list_worlds（已有） | WorldBuilderView.vue, WorldHistorySidebar.vue |
| L2-113 crud-novel-edit | [crud-novel-edit/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/crud-novel-edit/spec.md) | — | api_update_novel（已有） | NovelManage.vue, NovelEditDrawer.vue |
| L2-130 pipeline-visualization | [pipeline-visualization/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/pipeline-visualization/spec.md) | D1 / D7 | api_pipeline_state（已有） | StageProgress.vue, usePipelineState.ts, WritingWorkspaceView.vue |
| L2-140 engine-panel-aggregation | [engine-panel-aggregation/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/engine-panel-aggregation/spec.md) | D8 | combatScore/dramaScore/six-dim/ripple/theme API（已有） | EngineHubView.vue, useEnginePanel.ts, EnginePanel.vue, ChapterWrite.vue |
| L2-141 engine-enumerate | [engine-enumerate/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/engine-enumerate/spec.md) | D4 | **新增** POST /writing/{novelId}/enumerate | EngineEnumeratePanel.vue, useEnumerate.ts, enumerate_service.py |
| L2-150 deadcode-cleanup | [deadcode-cleanup/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/deadcode-cleanup/spec.md) | — | ❌ 无 | 7 文件删除 |
| L2-160 homepage-simplify | [homepage-simplify/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/homepage-simplify/spec.md) | — | ❌ 无 | HomeView.vue |
| L3-120 split-view-extension | [split-view-extension/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/split-view-extension/spec.md) | D5 | **新增** POST /writing/{novelId}/chapter/{n}/diff（Open Question） | SplitViewPanel.vue, ParseDiffPanel.vue, ChapterWrite.vue, useChapterDiff.ts |

---

## 9. Non-Goals（与 proposal 一致）

- ❌ 不重写后端 API（仅新增 2 个端点：章节删除 DELETE + 枚举 POST）
- ❌ 不引入新 UI 框架（继续用 Naive UI 2.44 + Vue 3）
- ❌ 不实现 W_INIT/W_BRAINSTORM/W_OUTLINE/W_PLOT/W_CHAPTER/W_REVIEW/W_AUDIT 的后端 graph
- ❌ 不实现 S00-S60 状态文档 UI 入口
- ❌ 不实现 Schema 四层表结构的 ER 图可视化
- ❌ 不实现配置体系 UI（双层配置 + 场景权重矩阵）
- ❌ 不实现 useWorkbenchMode toggleMode 改造
- ❌ 不重写 navigate 函数为 Vue Router `router.resolve` 全局风格
- ❌ 不实现 7 死代码的"软删除"机制
- ❌ 不实现 i18n（label 硬编码中文）
- ❌ 不实现 sidebar "按角色动态隐藏"（无角色体系）
- ❌ 不实现 6 大 group 折叠状态跨标签页同步（用 sessionStorage 而非 localStorage）
- ❌ 不实现 split-view 中间分隔条拖拽（初版固定 50/50，P2 优化）

---

## 10. 范围影响矩阵

### 10.1 Capability × 文件 × 后端/前端/共享

| Capability | 后端文件 | 前端文件 | 共享契约 |
|-----------|---------|---------|---------|
| L1-100 module-grouping | — | router/index.ts, App.vue, useRouteResolver.ts, routeGroups.ts | RouteGroup enum |
| L2-110 crud-volume-list | — | NovelManage.vue, VolumeList.vue | — |
| L2-111 crud-chapter-delete | writing_chapter.py (新增 DELETE) | ChapterWrite.vue | DELETE /writing/{novelId}/chapter/{n} |
| L2-112 crud-world-history | — | WorldBuilderView.vue, WorldHistorySidebar.vue | — |
| L2-113 crud-novel-edit | — | NovelManage.vue, NovelEditDrawer.vue | PUT /writing/{novelId}（已有） |
| L2-130 pipeline-visualization | — | StageProgress.vue, usePipelineState.ts, WritingWorkspaceView.vue | — |
| L2-140 engine-panel-aggregation | — | EngineHubView.vue, useEnginePanel.ts, EnginePanel.vue, ChapterWrite.vue | — |
| L2-141 engine-enumerate | writing_chapter.py (新增 POST), enumerate_service.py | EngineEnumeratePanel.vue, useEnumerate.ts | POST /writing/{novelId}/enumerate |
| L2-150 deadcode-cleanup | — | 7 文件删除 | — |
| L2-160 homepage-simplify | — | HomeView.vue | — |
| L3-120 split-view-extension | writing_chapter.py (新增 POST diff, Open Question) | SplitViewPanel.vue, ParseDiffPanel.vue, ChapterWrite.vue, useChapterDiff.ts | POST /writing/{novelId}/chapter/{n}/diff（Open Question） |

### 10.2 涉及文件统计

| 维度 | 数量 |
|------|------|
| 后端修改文件 | 2（writing_chapter.py + 新建 enumerate_service.py） |
| 后端新增端点 | 2-3（DELETE chapter / POST enumerate / POST diff Open Question） |
| 前端修改文件 | 9（router / App.vue / ChapterWrite.vue / NovelManage.vue / WorldBuilderView.vue / ParseDiffPanel.vue / HomeView.vue / WritingWorkspaceView.vue / GlobalAuditView.vue 复用） |
| 前端新增组件/composable | 12（见 §5.1 表） |
| 前端删除文件 | 7（workbench × 2 / writing/components × 1 / settings × 1 / layout × 1 / stats × 1 / root components × 1） |
| **总涉及文件** | **30-35** |
| 路由变更 | 25 路由加 meta + 1 新增（/engines） |
| 后端测试 | ~10 用例（端点 × Scenario） |
| 前端测试 | ~30-40 用例（组件 + composable + 端点） |

---

## 11. Open Questions（汇总）

| Q | 内容 | 倾向 | spec |
|---|------|------|------|
| OQ1 | `useRouteResolver` 是否支持 query 传递？ | 初版仅返回 path | L1-100 |
| OQ2 | 6 group label 是否支持 i18n？ | 不支持（项目无 i18n） | L1-100 |
| OQ3 | 旧 navigate 中 `/workbench` → `/writing/novels` redirect 是否并入 routeResolver？ | 保留 router redirect 配置 | L1-100 |
| OQ4 | 章节删除是否清理伏笔/角色分配/审计引用？ | 仅清理 chapter_cast + pipeline_states（保守） | L2-111 |
| OQ5 | 章节删除软删 vs 硬删？ | 硬删（git/DB 备份恢复） | L2-111 |
| OQ6 | 删除确认用 popconfirm vs modal？ | popconfirm（Naive UI 标准） | L2-111 |
| OQ7 | 候选生成是否需 LLM？ | 模板化（避免 LLM 依赖） | L2-141 |
| OQ8 | 候选"应用"是覆盖草稿还是插入备选区？ | 覆盖 | L2-141 |
| OQ9 | 枚举矩阵 count 自定义？ | 固定 5 | L2-141 |
| OQ10 | 候选生成 > 5s 是否需后台任务 + 轮询？ | 同步（≤3s 目标） | L2-141 |
| OQ11 | 评分权重是否可调？ | 固定（logic 40% / surprise 35% / theme 25%） | L2-141 |
| OQ12 | 7 死代码删除前是否保留 .deprecated 后缀？ | 直接删除（git 追溯） | L2-150 |
| OQ13 | 工作台 3 文件命名是否后续规范收敛？ | Non-Goal | L2-150 |
| OQ14 | 首页 4 快捷入口是否支持自定义排序？ | P2 优化 | L2-160 |
| OQ15 | diff 计算走前端（jsdiff）还是后端？ | 后端端点 | L3-120 |
| OQ16 | split-view 在 ChapterWrite 内是下方展开还是全屏替换？ | 下方展开 | L3-120 |
| OQ17 | 章节无大纲时 split-view 行为？ | 禁用对比按钮 + 占位 | L3-120 |

---

## 12. 设计验收门禁（实施前 review）

- [x] 决策 D1-D8 全部 closed 或本轮 closed
- [x] Non-Goals 与 proposal 一致
- [x] 风险表 R1-R9 全部有缓解方案
- [x] spec 索引 11 项全覆盖
- [x] 范围影响矩阵清晰
- [x] 并发组 A-H 与 tasks.md 一致
- [x] Open Questions 全部有倾向
- [ ] reviewer agent 审查通过
- [ ] user 审批
