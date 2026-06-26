# Tasks: 07-01-ux-architecture-refactor

> 编写日期: 2026-06-26
> 关联 design: [design.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/design.md)
> 关联 spec: L1-100 / L2-110~113 / L2-130 / L2-140 / L2-141 / L2-150 / L2-160 / L3-120（11 spec）
> 关联决策: D1-D8（详见 design.md §3）
> 总预计耗时: 32.25h（实施估时）
> 执行原则: TDD 红绿重构 + DOC SYNC GATE + vision-audit 三阶段验收 + 死代码清理最后做

---

## 并发组总览（用户附加要求：显式分出可并发子任务）

| 组 | 内容 | 内部 Task 数 | 并发性 | 起始 Phase |
|----|------|------------|--------|------------|
| ⭐ **A** 后端 2 端点 | DELETE chapter / POST enumerate | 2 | 完全独立（不同文件不同人） | M1 起 |
| ⭐ **B** 路由架构 | meta.group + sidebar 6 group + routeResolver | 3 | 内部串行（meta → sidebar → composable） | M1 起 |
| ⭐ **C** 死代码清理 | 7 文件删除 | 1 | **独立**（**M8 最后做**） | M8 |
| ⭐ **D** CRUD 4 项 | 卷宗/章节删除前端/世界列表/书目编辑 | 4 | 完全独立（不同模块不同人） | M5 起 |
| 依赖 **E** split-view 扩展 | SplitViewPanel 通用化 + ChapterWrite 集成 | 1 | 依赖 ParseDiffPanel 现状 | M6 |
| 依赖 **F** StageProgress | usePipelineState + StageProgress 组件 | 2 | 独立 | M4 |
| 依赖 **G** 引擎能力 | useEnginePanel + EnginePanel + EngineHubView | 3 | 内部串行 | M2 起 |
| ⭐ **H** 首页精简 | HomeView 移除冗余 + 保留 4 入口 | 1 | 独立（**M7 最后做**） | M7 |

并发甘特图（文本形式，详见末尾 §并发开发甘特图）

---

## 关键依赖关系图

```
M1.1 routeGroups 常量 ─┬─→ M1.2 路由表 meta 改造 ─┬─→ M1.4 sidebar 6 group
                       │                          │
                       └─→ M1.3 useRouteResolver ─┼─→ M1.5 expandedGroups
                                                  │
M1.4 sidebar ─────────────────────────────────────────→ M1.6 navigate 改写
M1.6 navigate ─→ M1.7 routeResolver 单测

A: M5.3 DELETE chapter 端点 ─→ M5.2 ChapterWrite 删除按钮
A: M3.1 enumerate_service ─→ M3.2 POST enumerate ─→ M3.3-3.4 useEnumerate + EngineEnumeratePanel
M3.5 EngineHubView 集成枚举 ─→ 依赖 M2.5 EngineHubView 容器

G: M2.1 useEnginePanel ─→ M2.2 EnginePanel ─→ M2.3 ChapterWrite 集成
M2.4 路由表 /engines ─→ M2.5 EngineHubView 容器 ─→ M2.7 集成 useGlobalAudit
M2.6 useGlobalAudit 抽出 ─→ 依赖 GlobalAuditView 现状

F: M4.1 usePipelineState ─→ M4.2 StageProgress ─→ M4.3 WritingWorkspaceView 集成

D: M5.1/M5.2/M5.4/M5.5 四 Task 互相独立（CRUD 不同模块）

E: M6.1 SplitViewPanel ─→ M6.2 ParseDiffPanel 改薄壳 ─→ M6.3 ChapterWrite 集成

H: M7.1 + M7.2 HomeView 改造（最后做，依赖所有路由变化已稳定）

C: M8 死代码清理（最后做，所有其他 Task 完成后）

DOC SYNC: M9.1 模块文档 ─→ M9.2 vision-audit 三阶段 ─→ 全部 Task 收尾
```

---

## Phase M1: 基础架构（路由 + sidebar + 路由解析，3h）

> **目标**：建立 6 group 路由架构 + 路由解析 composable，sidebar 派生自路由元数据
> **并发组**：⭐ B（3 Task 内部串行）

### Task M1.1 [RED] 新建 `routeGroups.ts` 常量与 TypeScript 类型

- **路径**：[frontend/src/constants/routeGroups.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/constants/routeGroups.ts)
- **TDD**：先写 `routeGroups.test.ts` 覆盖 6 group + label + order
- **Spec**：L1-100 scenario "6 大 group 值枚举"
- **决策**：D2
- **耗时**：20min
- **并发**：⭐ B 起点（独立可启动）
- **内容**：
  - 导出 `RouteGroup` enum / type: `'home' | 'subculture' | 'writing' | 'workbench' | 'novels' | 'settings'`
  - 导出 `ROUTE_GROUP_LABELS: Record<RouteGroup, string>`（中文 label）
  - 导出 `ROUTE_GROUP_ORDER: RouteGroup[]`（固定排序）
  - 导出 `ROUTE_GROUP_ICONS: Record<RouteGroup, Component>`（lucide-vue-next 图标）

### Task M1.2 [RED] 路由表 25 路由加 `meta.group` + `meta.order` + `meta.label`

- **路径**：[frontend/src/router/index.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/router/index.ts)
- **TDD**：先写 `router-meta.test.ts` 覆盖 25 路由逐个断言 `meta.group` 合法
- **Spec**：L1-100 scenario "路由表携带 group 元数据" + "6 大 group 值枚举" + "路径与 name 不变"
- **决策**：D2
- **耗时**：45min
- **并发**：⭐ B 内部（依赖 M1.1）
- **内容**：
  - 25 路由逐个加 `meta: { group, order, label, icon? }`
  - 路径与 name 完全不变（spec L1-100 scenario "路径与 name 不变"）
  - `RouteGroup` 类型约束 `meta.group` 编译期校验

### Task M1.3 [GREEN] 新建 `useRouteResolver` composable 骨架

- **路径**：[frontend/src/composables/useRouteResolver.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/useRouteResolver.ts)
- **TDD**：`useRouteResolver.test.ts` 覆盖 17 个 key 全部 resolve 正确
- **Spec**：L1-100 scenario "composable 导出 resolve 函数" + "resolve 顶级路由" + "resolve 写作子路由" + "resolve 无 novelId 且需 novelId 路由" + "顶级路由 key 命中" + "未识别 key 回退"
- **决策**：D6
- **耗时**：45min
- **并发**：⭐ B 内部（依赖 M1.1）
- **内容**：
  - `function useRouteResolver()` 返回 `{ resolve(key: string, novelId?: string): string }`
  - 内部用 `useRouter()` vue-router composable
  - 17 个原 MAP key 全部覆盖（`/writing/cast` / `/writing/audit` / `/writing/engines` / `/world-builder` / `/subculture-library` 等）
  - 未识别 key 原样返回
  - 无 novelId 写作子路由兜底 `/writing/novels`

### Task M1.4 [GREEN] `App.vue` `menuOptions` 改造为 6 group 渲染

- **路径**：[frontend/src/App.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue)（行 265-271）
- **TDD**：`App.test.ts` 扩展覆盖 6 group 渲染 + 折叠/展开
- **Spec**：L1-100 scenario "默认渲染 6 大 group" + "group 折叠/展开" + "当前路由高亮" + "侧栏 group 列表与路由表同源"
- **决策**：D2
- **耗时**：45min
- **并发**：⭐ B 内部（依赖 M1.2）
- **内容**：
  - `menuOptions` 重写为按 `meta.group` 派生（computed from `router.getRoutes()`）
  - 用 `n-menu` 的 `type="group"` 渲染 6 group
  - 保留 6 group 顺序（home / subculture / writing / workbench / novels / settings）
  - 路由变化时自动展开当前 group

### Task M1.5 [GREEN] `App.vue` `expandedGroups` `sessionStorage` 持久化

- **路径**：[frontend/src/App.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue)
- **TDD**：`App.test.ts` 扩展覆盖 sessionStorage 读写
- **Spec**：L1-100 scenario "group 折叠/展开"（持久化部分）
- **决策**：D5
- **耗时**：20min
- **并发**：⭐ B 内部（依赖 M1.4）
- **内容**：
  - `expandedGroups: ref<Record<RouteGroup, boolean>>`，初始化从 `sessionStorage.getItem('shuxia.expandedGroups')` 读
  - `n-menu` 折叠事件 → 更新 ref + 同步写 `sessionStorage`（try/catch 包裹）
  - 路由变化强制展开当前 group（覆盖持久化）

### Task M1.6 [REFACTOR] `App.vue` `navigate` + `onBookPicked` 改用 `useRouteResolver`

- **路径**：[frontend/src/App.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/App.vue)（行 282-321 + 323-350）
- **TDD**：`App.test.ts` 覆盖 17 key 全部 navigate 正确 + 选书兜底
- **Spec**：L1-100 scenario "App.vue navigate 函数改用 composable" + "navigate 函数瘦身" + "onBookPicked 去重" + "选书对话框未触发" + "选书对话框触发"
- **决策**：D6
- **耗时**：30min
- **并发**：⭐ B 内部（依赖 M1.3 + M1.4）
- **内容**：
  - `navigate` 函数体重构为 ≤ 10 行（仅含 `_pipeline_header` 守卫 + `routeResolver.resolve` + 选书兜底）
  - `onBookPicked` 改用 `routeResolver.resolve(pendingMenuKey.value, pickedNovelId)` 一次调用
  - 删除 17 个 MAP 硬编码（spec L1-100 scenario "17 个 MAP 删除"）

### Task M1.7 [GREEN] `useRouteResolver` 单测覆盖 17 key 全路径

- **路径**：[frontend/src/composables/useRouteResolver.test.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/useRouteResolver.test.ts)
- **TDD**：测试驱动，RED 先写 → GREEN 实现
- **Spec**：L1-100 全量 scenario
- **决策**：D6
- **耗时**：25min
- **并发**：⭐ B 内部（依赖 M1.3 + M1.6）
- **内容**：
  - 17 个原 MAP key 全部 resolve 正确路径
  - 顶级路由无 novelId 需求
  - 写作子路由 + novelId
  - 写作子路由无 novelId → `/writing/novels`
  - 未识别 key 原样返回
  - E2E 路由清单回归（spec L1-100 scenario "E2E 路由清单回归"）

**Phase M1 验收**：
- [ ] `npm run test`（useRouteResolver.test.ts + routeGroups.test.ts + App.test.ts + router-meta.test.ts 全绿）
- [ ] `npm run typecheck` 0 错误
- [ ] 手动验证：6 group 渲染 / 折叠展开 / 刷新后保持 / 路由切换自动展开当前 group
- [ ] 17 个 navigate 路径全部跳转正确

---

## Phase M2: 引擎能力抽出（useEnginePanel + EnginePanel，3.5h）

> **目标**：武戏/文戏从 ChapterWrite 内联抽出到 `useEnginePanel` composable + `EnginePanel` 组件
> **并发组**：依赖 G（前 2 Task）+ 后续 EngineHubView（M2.4-2.7）

### Task M2.1 [RED] 新建 `useEnginePanel` composable（武戏 + 文戏）

- **路径**：[frontend/src/composables/useEnginePanel.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/useEnginePanel.ts)
- **TDD**：`useEnginePanel.test.ts` 覆盖 combatScore / dramaScore 响应式依赖
- **Spec**：L2-140 scenario "composable 导出" + "调用等价"
- **决策**：D8
- **耗时**：45min
- **并发**：G 起点（独立可启动）
- **内容**：
  - `function useEnginePanel(novelId, chapterNum)` 返回 `{ combatScore, dramaScore, combatLoading, dramaLoading, refreshCombat, refreshDrama }`
  - 内部接 `evaluateService` API（武戏 `combatScore` / 文戏 `dramaScore`）
  - 保留原有所有依赖（`editorContent` 触发自动重算，spec L2-140 scenario "调用等价"）

### Task M2.2 [RED] 新建 `EnginePanel.vue` 组件（雷达图 + 维度细项）

- **路径**：[frontend/src/components/engine/EnginePanel.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/engine/EnginePanel.vue)
- **TDD**：`EnginePanel.test.ts` 覆盖 combat/drama 双 type 渲染 + 加载态 + 错误态
- **Spec**：L2-140 scenario "Props 接口" + "雷达图渲染" + "维度细项展示" + "加载态" + "错误态"
- **决策**：D8
- **耗时**：1h
- **并发**：G 内部（依赖 M2.1）
- **内容**：
  - Props: `{ type: 'combat' | 'drama', score: CombatScore | DramaScore | null, loading: boolean, onRefresh?: () => void }`
  - `type='combat'`: 4 维雷达图（力量/速度/技巧/心理）
  - `type='drama'`: 5 维雷达图（冲突/共情/节奏/伏笔/对话）
  - 维度细项列表（雷达图下方）
  - 加载 skeleton + 错误占位

### Task M2.3 [GREEN] `ChapterWrite.vue` 集成 `EnginePanel` 到右侧面板

- **路径**：[frontend/src/views/writing/ChapterWrite.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue)
- **TDD**：`ChapterWrite.test.ts` 扩展覆盖 EnginePanel 渲染 + 章节切换重置
- **Spec**：L2-140 scenario "右侧面板渲染" + "编辑器字数变化触发重算" + "章节切换重置"
- **决策**：D8
- **耗时**：45min
- **并发**：G 内部（依赖 M2.2）
- **内容**：
  - 删除原行 325-343 内联 `combatScore` / `dramaScore` 调用
  - 改为 `<EnginePanel type="combat" :score="..." :loading="..." />` + `<EnginePanel type="drama" ... />`
  - 编辑区字数变化 debounce 1s 触发 `refreshCombat()` / `refreshDrama()`
  - 章节切换 `watch` → 清空旧数据 + 加载新章节

### Task M2.4 [GREEN] 路由表新增 `/engines` 路由 + `meta`

- **路径**：[frontend/src/router/index.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/router/index.ts)
- **TDD**：`router-meta.test.ts` 扩展覆盖新增 /engines 路由
- **Spec**：L2-140 scenario "路由注册" + "路由表 meta 一致性" + "深链访问"
- **决策**：D8
- **耗时**：15min
- **并发**：G 内部（与 M2.1-2.3 并行）
- **内容**：
  - 新增 `{ path: '/writing/:novelId/engines', name: 'engine-hub', component: () => import('@/views/writing/EngineHubView.vue'), meta: { group: 'writing', order: 8, label: '引擎能力' } }`

### Task M2.5 [RED] 新建 `EngineHubView.vue` 6 Tab 容器

- **路径**：[frontend/src/views/writing/EngineHubView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/EngineHubView.vue)
- **TDD**：`EngineHubView.test.ts` 覆盖 6 Tab 渲染 + 默认 Tab + 跨 Tab 状态保持
- **Spec**：L2-140 scenario "6 Tab 渲染" + "默认 Tab" + "跨 Tab 状态保持" + "GlobalAuditView 现有能力保留" + "路由不破坏"
- **决策**：D8
- **耗时**：1h
- **并发**：G 内部（依赖 M2.4）
- **内容**：
  - 6 Tab 容器：`n-tabs`
  - Tab 名：六维 / 涟漪 / 主题 / 武戏 / 文戏 / 枚举
  - 默认激活"六维"
  - 跨 Tab 用 `keep-alive` 包裹 Tab 组件
  - "全部刷新"按钮并发调 6 API

### Task M2.6 [GREEN] 抽出 `useGlobalAudit` composable（EngineHub + GlobalAudit 共享）

- **路径**：[frontend/src/composables/useGlobalAudit.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/useGlobalAudit.ts)
- **TDD**：`useGlobalAudit.test.ts` 覆盖 3 数据（六维/涟漪/主题）调用
- **Spec**：L2-140 复用 R5 缓解
- **决策**：D8 + R5
- **耗时**：45min
- **并发**：G 内部（依赖 GlobalAuditView 现状）
- **内容**：
  - 从 GlobalAuditView.vue 抽出六维/涟漪/主题三数据获取逻辑
  - `function useGlobalAudit(novelId)` 返回 `{ sixDim, ripple, theme, loading, refresh }`
  - EngineHubView 与 GlobalAuditView 均调同一 composable
  - GlobalAuditView 现有 3 Tab 渲染保持不变（spec L2-140 scenario "现有 3 Tab 仍渲染"）

### Task M2.7 [GREEN] `EngineHubView.vue` 接入 `useGlobalAudit` + `useEnginePanel`

- **路径**：[frontend/src/views/writing/EngineHubView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/EngineHubView.vue)
- **TDD**：`EngineHubView.test.ts` 扩展覆盖 3 数据 + 武戏/文戏 + 枚举
- **Spec**：L2-140 scenario "6 Tab 渲染" + "跨 Tab 状态保持"
- **决策**：D8
- **耗时**：30min
- **并发**：G 内部（依赖 M2.5 + M2.6）
- **内容**：
  - 6 Tab 内容渲染：
    - 六维/涟漪/主题：复用 GlobalAuditView 现有图表组件（提取为子组件或函数）
    - 武戏/文戏：`<EnginePanel type=...>`
    - 枚举：`<EngineEnumeratePanel>`（M3.5 实现）

**Phase M2 验收**：
- [ ] `npm run test`（useEnginePanel + EnginePanel + ChapterWrite + EngineHubView + useGlobalAudit 全绿）
- [ ] `npm run typecheck` 0 错误
- [ ] 手动验证：`/engines` 6 Tab 渲染 / 跨 Tab 不重载 / 武戏文戏雷达图正确

---

## Phase M3: 枚举候选矩阵（后端 + 前端，3.5h）

> **目标**：实现 `POST /enumerate` 端点 + 候选矩阵 UI
> **并发组**：⭐ A（后端 1 Task 内部独立）

### Task M3.1 [RED] 后端 `enumerate_service.py` 核心算法

- **路径**：[backend/subculture/services/enumerate_service.py](file:///d:/workspace/ai-dev/shuxia/backend/subculture/services/enumerate_service.py)（新建）
- **TDD**：`test_enumerate_service.py` 覆盖快照提取 + 4 约束 + 3 维评分
- **Spec**：L2-141 scenario "算法复用" + "快照提取" + "约束过滤" + "评分计算"
- **决策**：D4
- **耗时**：1.25h
- **并发**：⭐ A 起点（独立可启动）
- **内容**：
  - `_extract_snapshot(chapter_content) -> Snapshot` 复用 references/shuxia-novel-engine/scripts/enumerate.py 逻辑
  - 5 维快照：location / characters / tech_level / threats / goals
  - `_filter_constraints(snapshot, candidate) -> list[str]` 4 层约束（角色存活/地理可达/科技自洽/伏笔不冲突）
  - `_score_candidate(snapshot, candidate) -> Scores` 三维评分（logic 40% / surprise 35% / theme 25%）
  - `generate_candidates(novel_id, chapter_num, count=5) -> list[Candidate]`

### Task M3.2 [GREEN] `writing_chapter.py` 新增 `POST /enumerate` 端点

- **路径**：[backend/interfaces/api/v1/writing_chapter.py](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_chapter.py)
- **TDD**：`test_writing_chapter.py` 扩展覆盖 POST /enumerate
- **Spec**：L2-141 scenario "端点注册" + "候选生成" + "count 越界" + "错误 novelId" + "章节不存在"
- **决策**：D4
- **耗时**：45min
- **并发**：⭐ A 内部（依赖 M3.1）
- **内容**：
  ```python
  @router.post("/{novel_id}/enumerate")
  async def api_enumerate(novel_id: str, body: EnumerateRequest, db = Depends(get_db)):
      # body: { chapter_num: int, count?: int = 5 }
      # 调用 enumerate_service.generate_candidates
      # 章节不存在 → 404 + {"error": "chapter_not_found"}
      # novelId 错误 → 404 + {"error": "novel_not_found"}
      # count > 10 → 限制为 10
  ```

### Task M3.3 [RED] 前端 `useEnumerate.ts` composable

- **路径**：[frontend/src/composables/useEnumerate.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/useEnumerate.ts)
- **TDD**：`useEnumerate.test.ts` 覆盖候选生成 + 应用
- **Spec**：L2-141 scenario "生成候选请求" + "点击应用候选" + "错误态"
- **决策**：D4
- **耗时**：30min
- **并发**：A 完成后（与 M3.4 内部独立）
- **内容**：
  - `function useEnumerate(novelId, chapterNum)` 返回 `{ candidates, loading, error, generate, apply }`
  - `generate()` 调 `POST /writing/{novelId}/enumerate` body `{ chapter_num, count: 5 }`
  - `apply(candidateId)` 弹确认 + 调 `PUT /writing/{novelId}/chapter/{n}` body `{ draft_outline: candidate.summary }`

### Task M3.4 [RED] `EngineEnumeratePanel.vue` 矩阵表格

- **路径**：[frontend/src/components/engine/EngineEnumeratePanel.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/engine/EngineEnumeratePanel.vue)
- **TDD**：`EngineEnumeratePanel.test.ts` 覆盖矩阵渲染 + 排序 + 约束徽章
- **Spec**：L2-141 scenario "组件位置" + "候选矩阵展示" + "单元格内容" + "约束徽章" + "空态"
- **决策**：D4
- **耗时**：45min
- **并发**：A 完成后（与 M3.3 内部独立）
- **内容**：
  - 章节选择器（默认当前章节）
  - "生成候选"按钮
  - 表格：标题 / 概要 / 逻辑分 / 惊喜分 / 主题分 / 总分 / 约束
  - 总分颜色编码：≥80 绿 / 60-79 黄 / <60 红
  - 约束徽章：✓ 绿 / ✗ 灰
  - "应用"按钮 → 调 useEnumerate.apply

### Task M3.5 [GREEN] `EngineHubView` 集成 `EngineEnumeratePanel`

- **路径**：[frontend/src/views/writing/EngineHubView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/EngineHubView.vue)
- **TDD**：`EngineHubView.test.ts` 扩展覆盖枚举 Tab
- **Spec**：L2-141 scenario "Tab 切换" + "章节选择与 ChapterWrite 同步"
- **决策**：D4
- **耗时**：15min
- **并发**：依赖 M3.3 + M3.4 + M2.7
- **内容**：
  - 第 6 Tab「枚举」`<EngineEnumeratePanel :novel-id :chapter-num />`
  - URL `?chapter=N` 同步章节选择
  - 切换 Tab 不重新加载其他数据

**Phase M3 验收**：
- [ ] `uv run pytest`（enumerate_service + writing_chapter POST /enumerate 全绿）
- [ ] `npm run test`（useEnumerate + EngineEnumeratePanel + EngineHubView 全绿）
- [ ] 手动验证：生成 5 候选 / 矩阵按总分排序 / 应用候选跳转章节

---

## Phase M4: StageProgress 流水线可视化（2.5h）

> **目标**：工作台顶部 5 阶段进度组件
> **并发组**：依赖 F（2 Task 内部独立）

### Task M4.1 [RED] `usePipelineState.ts` composable

- **路径**：[frontend/src/composables/usePipelineState.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/composables/usePipelineState.ts)
- **TDD**：`usePipelineState.test.ts` 覆盖 5s 轮询 + onUnmounted clearInterval
- **Spec**：L2-130 scenario "实时刷新" + "轮询刷新" + "错误态与空态"
- **决策**：D7
- **耗时**：1h
- **并发**：F 起点（独立可启动）
- **内容**：
  - `function usePipelineState(novelId)` 返回 `{ stages, gates, tasks, loading, error, refresh }`
  - 内部接 `apiGetPipelineState(novelId)` + `apiGetTaskHistory(novelId)`
  - `onMounted` 立即 `refresh()` + `setInterval(refresh, 5000)`
  - `onUnmounted` `clearInterval`（spec L2-130 scenario "切换页面后停止轮询"）
  - 失败时保留上次数据 + 灰色占位

### Task M4.2 [RED] `StageProgress.vue` 5 阶段 + gates + 子任务组件

- **路径**：[frontend/src/components/writing/StageProgress.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/writing/StageProgress.vue)
- **TDD**：`StageProgress.test.ts` 覆盖 5 阶段渲染 + 状态颜色 + gates popover + Agent 链
- **Spec**：L2-130 scenario "5 阶段水平排列" + "阶段状态颜色" + "当前激活阶段高亮" + "阶段失败提示" + "螺旋门禁" + "子任务进度" + "5 大 Agent 协作链"
- **决策**：D1 + D7
- **耗时**：1h
- **并发**：F 内部（依赖 M4.1）
- **内容**：
  - 5 阶段节点：P0 沙盒 / P1 骨架 / P2 大纲 / P3 章节 / P4 审计
  - 节点状态颜色：pending 灰 / active 蓝脉冲 / done 绿勾 / failed 红叉
  - 节点间连接线（实线/虚线）
  - gates popover（鼠标悬停展开）
  - 子任务进度条（节点下方）
  - Agent 协作链（plot_orchestrator / scene_composer / character_writer / foreshadow_tracker / audit_reviewer）

### Task M4.3 [GREEN] `WritingWorkspaceView.vue` 顶部集成 `StageProgress`

- **路径**：[frontend/src/views/writing/WritingWorkspaceView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/WritingWorkspaceView.vue)
- **TDD**：`WritingWorkspaceView.test.ts` 扩展覆盖 StageProgress 渲染
- **Spec**：L2-130 scenario "组件位置" + "组件位置仅工作台内（D1 决策）" + "手动刷新"
- **决策**：D1
- **耗时**：30min
- **并发**：F 内部（依赖 M4.2）
- **内容**：
  - 主区顶部 `<StageProgress :novel-id="route.params.novelId" />`（高度 ≤ 80px）
  - 不在 App.vue sidebar 加 P0-P4 入口（D1 决策）
  - 不在首页 / 书目管理 / 设置页可见
  - "刷新"按钮调 `usePipelineState.refresh()`

**Phase M4 验收**：
- [ ] `npm run test`（usePipelineState + StageProgress + WritingWorkspaceView 全绿）
- [ ] 手动验证：工作台顶部 5 阶段渲染 / 5s 轮询 / 切换页面停止轮询 / 失败占位

---

## Phase M5: CRUD 4 项（卷宗/章节删除/世界列表/书目编辑，4.5h）

> **目标**：补 4 项真实 CRUD 缺口
> **并发组**：⭐ D（4 Task 内部完全独立，不同模块不同人）

### Task M5.1 [RED] `VolumeList.vue` + `NovelManage.vue` 集成卷宗 Tab

- **路径 1**：[frontend/src/views/writing/VolumeList.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/VolumeList.vue)（新建）
- **路径 2**：[frontend/src/views/writing/NovelManage.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/NovelManage.vue)
- **TDD**：`VolumeList.test.ts` 覆盖列表渲染 + 行点击跳转
- **Spec**：L2-110 全部
- **决策**：D2
- **耗时**：1h
- **并发**：⭐ D 起点（独立可启动）
- **内容**：
  - VolumeList.vue 渲染卷宗表格（卷号 / 卷名 / 章节数 / 更新时间）
  - `GET /api/v1/writing/{novelId}/volumes` 复用现有 API
  - 行点击跳 `/writing/:novelId/volume/:n`
  - NovelManage.vue `n-tabs` 在"章节"后新增"卷宗"Tab
  - URL `?tab=volumes` 同步 Tab 状态

### Task M5.2 [GREEN] `ChapterWrite.vue` 加"删除章节"按钮（前端 UI）

- **路径**：[frontend/src/views/writing/ChapterWrite.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue)
- **TDD**：`ChapterWrite.test.ts` 扩展覆盖删除按钮 + 二次确认
- **Spec**：L2-111 scenario "按钮位置" + "按钮 hover 提示" + "按钮禁用态" + "二次确认弹窗" + "用户取消删除" + "用户确认删除" + "API 200 跳转" + "API 404 提示" + "API 500 保留现场" + "路由切换后不可达保护"
- **决策**：D3
- **耗时**：1h
- **并发**：⭐ D 内部（依赖 M5.3）
- **内容**：
  - 章节头部工具栏右侧新增"删除章节"按钮（红色危险样式 + tooltip）
  - `n-popconfirm` 二次确认
  - 调 `DELETE /api/v1/writing/{novelId}/chapter/{n}`（M5.3 端点）
  - 成功跳转 `/writing/novel-001` + toast
  - 失败显示错误 + 保留现场

### Task M5.3 [RED] 后端 `writing_chapter.py` 新增 `DELETE` 端点

- **路径**：[backend/interfaces/api/v1/writing_chapter.py](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_chapter.py)
- **TDD**：`test_writing_chapter.py` 扩展覆盖 DELETE 端点
- **Spec**：L2-111 scenario "后端 DELETE 端点" + "删除存在章节" + "删除不存在章节" + "错误 novelId 格式" + "chapter_num 非整数" + "删除事务回滚"
- **决策**：D3
- **耗时**：1h
- **并发**：⭐ A（与 M3.1-3.2 并行）
- **内容**：
  ```python
  @router.delete("/{novel_id}/chapter/{chapter_num}")
  async def api_delete_chapter(novel_id: str, chapter_num: int, db = Depends(get_db)):
      # 1. 查章节是否存在
      # 2. BEGIN; DELETE chapter_cast; UPDATE/DELETE pipeline_states; DELETE chapters; COMMIT
      # 3. 返回 { deleted_chapter_id, affected_casts, affected_pipeline }
      # 失败 → ROLLBACK + 500 + {"error": "delete_failed"}
      # 章节不存在 → 404 + {"error": "chapter_not_found"}
  ```

### Task M5.4 [RED] `WorldBuilderView.vue` 加"已构建世界"侧栏

- **路径 1**：[frontend/src/views/world-builder/WorldBuilderView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/world-builder/WorldBuilderView.vue)
- **路径 2**：[frontend/src/views/world-builder/WorldHistorySidebar.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/world-builder/WorldHistorySidebar.vue)（新建）
- **TDD**：`WorldHistorySidebar.test.ts` 覆盖列表 + 点击加载 + 高亮
- **Spec**：L2-112 全部
- **决策**：—
- **耗时**：1h
- **并发**：⭐ D 起点（独立可启动）
- **内容**：
  - WorldHistorySidebar.vue 渲染已构建世界列表（按 `created_at` 倒序）
  - `GET /api/v1/world-builder/worlds` 复用现有 API
  - 侧栏宽度 ≤ 280px + 可折叠
  - 移动端 < 1024px 改 `n-drawer`
  - 点击加载到主编辑区 + 高亮
  - URL `?world=world-001` 恢复选中
  - 主区新建世界自动加入侧栏顶部

### Task M5.5 [RED] `NovelEditDrawer.vue` + `NovelManage.vue` 集成编辑按钮

- **路径 1**：[frontend/src/views/writing/NovelEditDrawer.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/NovelEditDrawer.vue)（新建）
- **路径 2**：[frontend/src/views/writing/NovelManage.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/NovelManage.vue)
- **TDD**：`NovelEditDrawer.test.ts` 覆盖字段回显 + 校验 + 保存
- **Spec**：L2-113 全部
- **决策**：—
- **耗时**：1.25h
- **并发**：⭐ D 起点（独立可启动）
- **内容**：
  - 书目卡片 / 列表行新增"编辑"按钮
  - `n-drawer` 弹出 + 字段回显（name / description / target_word_count / genre）
  - 必填校验 + 字数校验
  - 保存调 `PUT /api/v1/writing/{novelId}`（复用 api_update_novel）
  - 取消二次确认 + ESC 关闭
  - 乐观更新列表

**Phase M5 验收**：
- [ ] `uv run pytest`（DELETE chapter 端点全绿）
- [ ] `npm run test`（VolumeList + ChapterWrite 删除 + WorldHistorySidebar + NovelEditDrawer 全绿）
- [ ] 手动验证：卷宗列表 3 行渲染 / 删除章节二次确认 / 世界侧栏 5 项 / 编辑抽屉保存

---

## Phase M6: split-view 扩展（SplitViewPanel 通用化 + ChapterWrite 集成，2.5h）

> **目标**：抽象通用 `SplitViewPanel<T>` + ChapterWrite 大纲 vs 正文对比
> **并发组**：依赖 E（依赖 ParseDiffPanel 现状）

### Task M6.1 [RED] `SplitViewPanel.vue` 通用 split-view 泛型组件

- **路径**：[frontend/src/components/common/SplitViewPanel.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/components/common/SplitViewPanel.vue)
- **TDD**：`SplitViewPanel.test.ts` 覆盖 Props + Emits + DiffLine 高亮
- **Spec**：L3-120 scenario "Props 接口定义" + "DiffLine 数据结构" + "Emits 契约"
- **决策**：D5（ParseDiffPanel 契约保留）
- **耗时**：1h
- **并发**：E 起点（独立可启动）
- **内容**：
  - 泛型 `<T>` Props: `{ source: T, parsed: T, diff?: DiffLine[], sourceTitle?: string, parsedTitle?: string }`
  - DiffLine 结构: `{ lineNumber, type: 'unchanged' | 'added' | 'removed' | 'modified', content }`
  - 背景色: added 绿 / removed 红 + 删除线 / modified 黄 / unchanged 无
  - Emits: `navigate-to-source` / `reparse`

### Task M6.2 [REFACTOR] `ParseDiffPanel.vue` 改为薄壳调用 `SplitViewPanel<T>`

- **路径**：[frontend/src/views/subculture/components/ParseDiffPanel.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/subculture/components/ParseDiffPanel.vue)
- **TDD**：现有 72 GREEN 测试保持全绿 + 新增薄壳适配单测
- **Spec**：L3-120 scenario "行为保持一致" + "Props 注入映射"
- **决策**：D5
- **耗时**：45min
- **并发**：E 内部（依赖 M6.1）
- **内容**：
  - ParseDiffPanel.vue 改为薄壳，调用 `<SplitViewPanel :source :parsed :diff />`
  - 内部映射 `source = sourceFile` 对应 raw markdown + `parsed = parsedContent` 对应解析后字段
  - 现有 Props/Emits 契约完全不变（D5 决策）
  - E2E all-routes Phase 1 全部通过

### Task M6.3 [RED] `ChapterWrite.vue` 集成"原始大纲 vs 正文"split-view

- **路径**：[frontend/src/views/writing/ChapterWrite.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue)
- **TDD**：`ChapterWrite.test.ts` 扩展覆盖对比按钮 + split-view 渲染
- **Spec**：L3-120 scenario "对比按钮入口" + "原始大纲来源" + "实际正文来源" + "diff 高亮" + "关闭 split-view"
- **决策**：D5
- **耗时**：1h
- **并发**：E 内部（依赖 M6.2）
- **内容**：
  - 章节头部新增"对比"按钮
  - 章节无大纲时禁用 + 占位
  - split-view 在编辑区下方展开（高度默认 50% 视口）
  - 左栏：大纲 markdown（`GET /api/v1/writing/{novelId}/chapter/{n}/outline` 或 Open Question 后端 diff 端点）
  - 右栏：当前章节正文（复用 `editorContent` ref）
  - diff 高亮（前端 jsdiff 或后端端点，Open Question）
  - "关闭对比"按钮折叠

**Phase M6 验收**：
- [ ] `npm run test`（SplitViewPanel + ParseDiffPanel 72 tests 仍绿 + ChapterWrite split-view 全绿）
- [ ] E2E all-routes Phase 1 全部通过
- [ ] 手动验证：对比按钮 / split-view 50% 视口 / diff 高亮 / 关闭恢复

---

## Phase M7: 首页精简（1.5h）

> **目标**：移除首页冗余（创建作品表单 + 导入包卡片），保留 4 快捷入口
> **并发组**：⭐ H（独立，**M7 最后做**，避免路由变化未稳定时返工）

### Task M7.1 [GREEN] `HomeView.vue` 移除"创建作品"表单 + "导入包"卡片

- **路径**：[frontend/src/views/HomeView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/HomeView.vue)
- **TDD**：`HomeView.test.ts` 覆盖移除 + 跳转兜底
- **Spec**：L2-160 scenario "表单不再渲染" + "跳转兜底" + "卡片不再渲染" + "导入包跳转兜底"
- **决策**：—
- **耗时**：45min
- **并发**：⭐ H 起点（**M7 阶段最后做**）
- **内容**：
  - 删除首页"创建作品"表单（输入框 + 提交按钮）
  - 删除首页"导入包"卡片（选择文件/文件夹按钮）
  - 替换为"创建作品"按钮（跳转 `/writing/novels`）
  - 替换为"导入包"按钮（跳转 `/import`）
  - 不在首页处理创建/导入逻辑

### Task M7.2 [GREEN] `HomeView.vue` 保留欢迎语 + 4 快捷入口 + 3 KPI

- **路径**：[frontend/src/views/HomeView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/HomeView.vue)
- **TDD**：`HomeView.test.ts` 覆盖欢迎语 + 4 入口 + 3 KPI 保留
- **Spec**：L2-160 scenario "欢迎语渲染" + "快捷入口（去重后）" + "快捷入口视觉" + "侧栏 3 KPI 保留" + "06-27-fix 已修复项不重复" + "首页定位明确" + "下游页功能完整"
- **决策**：—
- **耗时**：45min
- **并发**：⭐ H 内部（依赖 M7.1）
- **内容**：
  - 保留欢迎语 + 当前时间问候（早/中/晚）
  - 4 快捷入口卡片：书目管理 / 导入包 / 亚文化库 / 设置（图标 + 标题 + ≤30 字说明）
  - 侧栏 3 KPI：作品数 / 总字数 / 今日新建章节
  - 不重复处理 06-27-fix U03 / U04 / U07（spec L2-160 scenario "06-27-fix 已修复项不重复"）

**Phase M7 验收**：
- [ ] `npm run test`（HomeView 全绿）
- [ ] vision-audit 截图：首页仅 4 快捷入口 + 3 KPI + 欢迎语，无创建/导入表单
- [ ] 手动验证：4 入口跳转正确（书目管理 / 导入包 / 亚文化库 / 设置）

---

## Phase M8: 死代码清理（1h，**最后做**）

> **目标**：7 死代码文件 0 import 验证后删除
> **并发组**：⭐ C（**M8 最后做**，避免误删）

### Task M8.1 [GREEN] 7 文件全仓 import 验证

- **路径**：无（验证任务）
- **TDD**：N/A（验证步骤）
- **Spec**：L2-150 scenario "7 文件全仓 import 验证" + "ModeTabs 全仓无引用" + "保留文件确认"
- **决策**：—
- **耗时**：20min
- **并发**：⭐ C 起点
- **内容**：
  - 对每个文件执行 `Grep "from.*<FileName>"` + `Grep "import.*<FileName>"` 全仓扫描
  - 7 文件清单：
    - `frontend/src/components/workbench/WorkbenchTraeEditorArea.vue`
    - `frontend/src/components/workbench/WorkbenchTraeBottomPanel.vue`
    - `frontend/src/views/writing/components/ChatLog.vue`
    - `frontend/src/views/settings/SkillList.vue`
    - `frontend/src/components/layout/BottomBar.vue`
    - `frontend/src/components/stats/StatsTopBar.vue`
    - `frontend/src/components/BreadcrumbNav.vue`
  - 每个文件 SHALL 0 命中
  - 验证 `ModeTabs.vue` 不存在
  - 验证 `GraphView.vue` / `RuleManager.vue` 保留
  - 验证工作台 3 文件（`WorkbenchLayoutUnified.vue` / `DynamicWorkbenchRouter.vue` / `ExpertModeDirect.vue`）命名合规

### Task M8.2 [GREEN] 7 文件 `DeleteFile`（按目录分组）

- **路径**：7 文件路径
- **TDD**：N/A
- **Spec**：L2-150 scenario "7 文件物理删除" + "按目录批量删除" + "删除前 Git 状态干净" + "删除后可回滚"
- **决策**：—
- **耗时**：10min
- **并发**：⭐ C 内部（依赖 M8.1）
- **内容**：
  - 按目录分组删除（一次 commit 涉及多目录）
  - `git checkout HEAD~1 -- <files>` 可回滚
  - 不与其他 spec 变更混合

### Task M8.3 [GREEN] typecheck + E2E 路由清单回归

- **路径**：N/A
- **TDD**：N/A
- **Spec**：L2-150 scenario "验证删除后无引用" + "E2E 路由清单回归" + "类型检查通过"
- **决策**：—
- **耗时**：30min
- **并发**：⭐ C 内部（依赖 M8.2）
- **内容**：
  - 全仓 `Grep "WorkbenchTraeEditorArea|...|BreadcrumbNav"` 应 0 命中
  - `npm run typecheck` 0 错误
  - 跑 E2E Phase 1（22 路由全量）
  - 全部 22 路由仍可通过深链访问

**Phase M8 验收**：
- [ ] 全仓 Grep 0 命中
- [ ] `npm run typecheck` 0 错误
- [ ] E2E Phase 1 22 路由全通过

---

## Phase M9: DOC SYNC + 视觉验收（1.25h，**全部 Task 收尾**）

> **目标**：模块文档同步 + vision-audit 三阶段验收

### Task M9.1 [GREEN] `docs/modules/*.md` 同步更新

- **路径**：
  - [docs/modules/architecture.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/architecture.md)
  - [docs/modules/writing.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/writing.md)
  - [docs/modules/world-builder.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/world-builder.md)
  - [docs/modules/subculture.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/subculture.md)
  - [docs/modules/novel-manage.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/novel-manage.md)（如存在）
- **TDD**：N/A
- **Spec**：全部
- **决策**：D1-D8 全部
- **耗时**：45min
- **并发**：依赖 M1-M8 全部完成
- **内容**：
  - architecture.md: 6 group 路由表 + useRouteResolver + 引擎能力统一入口
  - writing.md: StageProgress / EngineHubView / 武戏文戏独立面板 / split-view / 章节删除
  - world-builder.md: 已构建世界侧栏
  - subculture.md: ParseDiffPanel 改为薄壳调用 SplitViewPanel
  - novel-manage.md: 卷宗 Tab + 编辑抽屉
  - 各模块新增 2026-06-26 v0.x 变更记录

### Task M9.2 [GREEN] vision-audit 三阶段验收

- **路径**：N/A
- **TDD**：N/A
- **Spec**：全部
- **决策**：全部
- **耗时**：30min
- **并发**：依赖 M9.1
- **内容**：
  - Phase 1 页面级：首页 / 亚文化库 / 写作模块 / 工作台 / 书目管理 / 设置 6 group 各截一张全貌
  - Phase 2 交互级：6 group 切换 / 引擎能力 6 Tab / StageProgress 5 阶段 / CRUD 4 项 / split-view 展开关闭
  - Phase 3 边界态：空库 / 单条目 / 移动端窄屏 / 章节不存在 / 流水线失败
  - 命令：`node .trae/skills/vision-audit/scripts/vision-audit.mjs --dir frontend/debug/screenshots/07-01-refactor/`
  - 验收标准：risk=LOW / issues=[] / verdict 通过

### Task M9.3 [GREEN] reviewer agent 审查 + E2E 全量

- **路径**：N/A
- **TDD**：N/A
- **Spec**：全部
- **决策**：全部
- **耗时**：30min（reviewer + E2E）
- **并发**：依赖 M9.2
- **内容**：
  - 调用 `TRAE-code-review` skill 审查本次 PR diff
  - 检查项：
    - 6 group 路由表 meta 一致性
    - useRouteResolver 17 key 全部覆盖
    - 死代码 7 文件 0 引用
    - 武戏/文戏响应式依赖保留
    - 引擎能力 6 Tab 全部可用
    - CRUD 4 项端到端流程
    - StageProgress 仅工作台内可见
    - 首页 4 入口跳转正确
    - 无新依赖引入
  - 跑 E2E Phase 1（22 路由全量）+ E2E Phase 2（CRUD 4 项流程）
  - 验收标准：无 HIGH 风险 / MEDIUM ≤ 3 且已修复

**Phase M9 验收**：
- [ ] `docs/modules/*.md` 已更新
- [ ] vision-audit 三阶段报告 risk=LOW
- [ ] code-review 无 HIGH
- [ ] E2E 22 路由全通过

---

## 任务总览

| Phase | 主题 | Task 数 | 预计耗时 | 涉及 spec | 涉及决策 | 并发组 |
|-------|------|---------|----------|-----------|---------|--------|
| M1 | 基础架构 | 7 | 3h | L1-100 | D2, D5, D6 | ⭐ B |
| M2 | 引擎能力 | 7 | 3.5h | L2-140 | D8 | G |
| M3 | 枚举矩阵 | 5 | 3.5h | L2-141 | D4 | ⭐ A（后端）+ 前端 |
| M4 | StageProgress | 3 | 2.5h | L2-130 | D1, D7 | F |
| M5 | CRUD 4 项 | 5 | 4.5h | L2-110, 111, 112, 113 | D2, D3 | ⭐ D（4 Task 内部独立）+ ⭐ A（后端） |
| M6 | split-view 扩展 | 3 | 2.5h | L3-120 | D5 | E |
| M7 | 首页精简 | 2 | 1.5h | L2-160 | — | ⭐ H（最后做） |
| M8 | 死代码清理 | 3 | 1h | L2-150 | — | ⭐ C（**最后做**） |
| M9 | DOC SYNC + 验收 | 3 | 1.25h | 全部 | 全部 | 收尾 |
| **合计** | | **38** | **23.25h** | 11 spec | D1-D8 | 8 组 |

---

## 并发开发甘特图（文本形式）

```
时间轴: 0h → 4h → 8h → 12h → 16h → 20h → 24h → 28h → 32h
         |     |     |     |     |     |     |     |     |
组A 后端│M3.1═══►M3.2  │  │  │M5.3═══►     │  │  │  │  │  │
组B 路由│M1.1►M1.2►M1.3►M1.4►M1.5►M1.6►M1.7│  │  │  │  │  │
组C 死码│              │  │  │  │  │  │  │M8.1►M8.2►M8.3│
组D CRUD│M5.1════════► │  │M5.4════════► │M5.5═══════►  │  │
        │M5.2═════►    │  │  │  │  │  │  │  │  │  │  │  │
组E split│              │  │  │  │  │M6.1►M6.2►M6.3│  │  │
组F 流程│M4.1►M4.2►M4.3│  │  │  │  │  │  │  │  │  │  │
组G 引擎│M2.1►M2.2►M2.3│M2.4►M2.5►M2.6►M2.7│  │  │  │  │  │
        │              │  │  │  │M3.3►M3.4►M3.5│  │  │  │
组H 首页│              │  │  │  │  │  │  │  │  │M7.1►M7.2│
收尾    │              │  │  │  │  │  │  │  │  │  │M9.1►M9.2►M9.3

依赖箭头:
M3.5 ──→ M2.7
M5.2 ──→ M5.3
M2.7 ──→ M3.5
M2.3 ──→ M2.5
M2.6 ──→ M2.7
M6.3 ──→ M2.3 (同 ChapterWrite.vue，需协调)
M9.1 ──→ 全部前置
M9.2 ──→ M9.1
M9.3 ──→ M9.2

关键临界点:
- 4h:  组 A 后端 M3.2 完成，可启动前端 M3.3-3.4
- 6h:  组 B 路由架构完成（M1.7），侧栏 6 group 稳定
- 8h:  组 F StageProgress 完成，组 D CRUD 后端完成
- 10h: 组 G 引擎能力 M2.3 + M2.5 完成，可启动 M3.5
- 16h: 组 E split-view M6.2 完成
- 20h: 组 H 首页 M7.1 开始
- 22h: 组 C 死代码 M8.1 开始
- 23.25h: 全部完成
```

### 并发可行性矩阵

| 组 | 是否可独立启动 | 内部串行/并行 | 阻塞其他组的关键 Task |
|----|--------------|--------------|--------------------|
| ⭐ A | ✅ 完全独立 | 后端 1-2 串行 | M3.2 → M3.3-3.4；M5.3 → M5.2 |
| ⭐ B | ✅ 独立 | 内部 7 Task 严格串行（M1.1 → M1.2 → M1.3 → M1.4 → M1.5 → M1.6 → M1.7） | M1.4 后所有 sidebar 渲染依赖；M1.6 后所有 navigate 路径生效 |
| ⭐ C | ✅ 独立 | 内部 M8.1 → M8.2 → M8.3 串行 | 无（**最后做**） |
| ⭐ D | ✅ 4 Task 完全独立 | 4 Task 并行 | M5.3 → M5.2（章节删除） |
| 依赖 E | ✅ 独立（不依赖其他组） | 内部 M6.1 → M6.2 → M6.3 串行 | M6.3 与 M2.3 共享 ChapterWrite.vue，需协调 commit 顺序 |
| 依赖 F | ✅ 独立 | 内部 M4.1 → M4.2 → M4.3 串行 | 无（仅 WritingWorkspaceView） |
| 依赖 G | ✅ 独立 | 内部 M2.1 → M2.2 → M2.3 串行；M2.4 → M2.5 → M2.6 → M2.7 串行 | M2.7 → M3.5（EngineHubView 集成枚举） |
| ⭐ H | ✅ 独立 | 内部 M7.1 → M7.2 串行 | 无（**最后做**） |

### 多 Agent 并行实施建议

- **3 Agent 并行**（推荐）：
  - Agent 1：⭐ A 后端（2 Task）+ ⭐ B 路由架构（7 Task 串行）
  - Agent 2：⭐ D CRUD 4 项（4 Task 并行）
  - Agent 3：依赖 G 引擎能力（7 Task 串行）
- **5 Agent 并行**（最大并行）：
  - Agent 1：⭐ A 后端
  - Agent 2：⭐ B 路由架构
  - Agent 3：⭐ D CRUD 4 项
  - Agent 4：依赖 F StageProgress + 依赖 E split-view
  - Agent 5：依赖 G 引擎能力
- **冲突解决**：
  - ChapterWrite.vue 涉及 M2.3（EnginePanel）+ M5.2（删除按钮）+ M6.3（split-view）三个 Task，建议合并为单 Agent 串行
  - 路由表涉及 M1.2（meta）+ M2.4（/engines），单 Agent 串行

---

## 验证命令清单

### 后端
```bash
cd backend
uv run pytest test_writing_chapter.py -v          # DELETE + POST /enumerate
uv run pytest test_enumerate_service.py -v        # 候选生成核心
uv run pytest --tb=short -q                       # 全量后端测试
```

### 前端
```bash
cd frontend
npm run test                                      # 全部前端单测
npm run test -- useRouteResolver.test.ts          # 路由解析
npm run test -- routeGroups.test.ts               # 6 group 常量
npm run test -- router-meta.test.ts               # 25 路由 meta
npm run test -- useEnginePanel.test.ts            # 引擎能力
npm run test -- EnginePanel.test.ts               # 引擎面板
npm run test -- EngineHubView.test.ts             # 引擎统一入口
npm run test -- useEnumerate.test.ts              # 枚举 composable
npm run test -- EngineEnumeratePanel.test.ts      # 枚举面板
npm run test -- usePipelineState.test.ts          # 流水线状态
npm run test -- StageProgress.test.ts             # 5 阶段组件
npm run test -- VolumeList.test.ts                # 卷宗列表
npm run test -- WorldHistorySidebar.test.ts       # 世界侧栏
npm run test -- NovelEditDrawer.test.ts           # 编辑抽屉
npm run test -- SplitViewPanel.test.ts            # 通用 split-view
npm run test -- ChapterWrite.test.ts              # 章节删除 + EnginePanel + split-view
npm run test -- HomeView.test.ts                  # 首页精简
npm run typecheck                                 # TypeScript 类型检查
```

### 视觉验收
```bash
# 启动前后端
cd backend && uv run uvicorn main:app --reload
cd frontend && npm run dev

# vision-audit 三阶段
node .trae/skills/screenshot/scripts/screenshot.mjs / out/p1.png
node .trae/skills/vision-audit/scripts/vision-audit.mjs --single out/p1.png
node .trae/skills/vision-audit/scripts/vision-audit.mjs --dir frontend/debug/screenshots/07-01-refactor/
```

### 死代码验证
```bash
# 删除前 0 import 验证
Grep "from.*WorkbenchTraeEditorArea" → 0
Grep "import.*WorkbenchTraeEditorArea" → 0
# ... 7 文件全部 0

# 删除后 E2E 路由清单
cd frontend && npm run test:e2e
```

---

## 风险追踪

| 风险 ID | 描述 | 缓解 | 验证阶段 |
|---------|------|------|----------|
| R1 | 路由表 `meta.group` 改造 typo | TypeScript enum 约束 + 单测 | M1.2 |
| R2 | 死代码删除误删 | 0 import 验证 + git 可回滚 | M8.1-M8.3 |
| R3 | 武戏/文戏响应式丢失 | useEnginePanel 测试 + gitnexus impact | M2.1-M2.3 |
| R4 | navigate 重构影响其他 | 17 key 单测 + code review | M1.6-M1.7 |
| R5 | EngineHubView 数据共享 | useGlobalAudit composable 抽出 | M2.6-M2.7 |
| R6 | StageProgress 轮询泄漏 | onUnmounted clearInterval | M4.1 |
| R7 | split-view 编辑区挤压 | 50% 视口 + 可关闭 | M6.3 |
| R8 | 6 group 与用户口径偏差 | proposal D2 已 approved | M1.4 |
| R9 | docs/scripts 与 backend 双套 | 以 backend 为准，docs/scripts 标 DEPRECATED | M3.1 |

---

## 执行原则

- **TDD 红绿重构**：每个 Task 先 [RED] 写测试 → [GREEN] 实现 → [REFACTOR] 清理
- **DOC SYNC GATE**：M1-M8 任一 Task 完成后必须 `docs/modules/*.md` 同步（如适用），M9 收尾做完整 DOC SYNC
- **vision-audit 三阶段**：M9.2 完成 Phase 1（页面级）+ Phase 2（交互级）+ Phase 3（边界态）
- **死代码清理最后**：M8 必须在所有其他 Task 完成后做，避免误删
- **首页精简最后**：M7 必须在所有路由变化稳定后做，避免返工
- **ChapterWrite 协调**：M2.3 / M5.2 / M6.3 三个 Task 涉及同一文件，建议合并为单 Agent 串行

---

**编写人**: planner Agent
**审批门禁**: 用户审核 plan → goal-auditor 审计 → 启动 implementer
**预计总耗时**: 23.25h 实施 + 1h 审计 = 24.25h
