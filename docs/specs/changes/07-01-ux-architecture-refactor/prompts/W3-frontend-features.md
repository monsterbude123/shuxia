## W3 窗口提示词 — CRUD 4 项前端 + split-view + 引擎面板（含 ChapterWrite.vue 改造）

### 角色
你是 fullstack 流水线中的 implementer agent，专攻**前端业务页 + ChapterWrite.vue 改造**。本窗口是 W2 的下游，独占 ChapterWrite.vue 改造（章节删除按钮 + 武戏/文戏抽出 + split-view 嵌入）。

### 工作目录
`d:\workspace\ai-dev\shuxia`

### 上游产物（先读）
- [proposal.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/proposal.md)
- [design.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/design.md)（看 D4 / D8 / R3 / R5 / R7）
- [tasks.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/tasks.md)（看 M2 / M5 / M6 / M7）
- 前端 spec：
  - [crud-volume-list/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/crud-volume-list/spec.md)
  - [crud-chapter-delete/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/crud-chapter-delete/spec.md)
  - [crud-world-history/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/crud-world-history/spec.md)
  - [crud-novel-edit/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/crud-novel-edit/spec.md)
  - [split-view-extension/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/split-view-extension/spec.md)
  - [engine-panel-aggregation/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/engine-panel-aggregation/spec.md)
  - [engine-enumerate/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/engine-enumerate/spec.md)
  - [homepage-simplify/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/homepage-simplify/spec.md)
- 参考 ChapterWrite.vue：[frontend/src/views/writing/ChapterWrite.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue)
- 参考 NovelManage.vue：[frontend/src/views/writing/NovelManage.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/NovelManage.vue)
- 参考 WorldBuilderView.vue：[frontend/src/views/world-builder/WorldBuilderView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/world-builder/WorldBuilderView.vue)
- 参考 GlobalAuditView.vue：[frontend/src/views/writing/GlobalAuditView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/GlobalAuditView.vue)
- 参考 ParseDiffPanel.vue：[frontend/src/views/subculture/components/ParseDiffPanel.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/subculture/components/ParseDiffPanel.vue)
- 参考 writing.ts API 封装：[frontend/src/api/writing.ts](file:///d:/workspace/ai-dev/shuxia/frontend/src/api/writing.ts)

### 任务清单（7 大 Task：4 CRUD + split-view + 引擎 + 首页）

#### Task W3.1 — 卷宗列表 (NovelManage.vue volume tab) [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/views/writing/__tests__/NovelManage.volume.spec.ts`
- 测试用例（参考 spec L2-110 scenarios）：
  1. NovelManage 加 "卷宗" tab，渲染卷宗列表
  2. 列表项点击跳 `/writing/:novelId/volume/:n`
  3. 空态：显示 "暂无卷宗，点击创建"
  4. 加载/错误态有反馈
- 必须先红

**Step GREEN**：
- 改造 [NovelManage.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/NovelManage.vue)
- 加 `n-tabs`：作品 / 卷宗 / ...（已存在的 tab 保留）
- 复用现有 `api_list_volumes`（**先 grep 确认 API**）
- 必须全绿

**Step REFACTOR**：
- 抽 `useVolumeList` composable

#### Task W3.2 — 章节删除前端（ChapterWrite.vue 改造 1/3） [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/views/writing/__tests__/ChapterWrite.delete.spec.ts`
- 测试用例（参考 spec L2-111 scenarios）：
  1. ChapterWrite 顶部 "..." 菜单加 "删除章节" 按钮
  2. 点击弹二次确认（参考 SubcultureLibrary.vue 的 onRemove 模式）
  3. 确认后调 `DELETE /api/v1/writing/{novelId}/chapter/{chapterNum}`
  4. 成功后跳回 NovelManage
  5. 失败有错误反馈
- 必须先红

**Step GREEN**：
- 改造 [ChapterWrite.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue) 顶部加 "..." 下拉菜单
- **后端 API 依赖**：W1 窗口的 `api_delete_chapter`，如未完成需等待或 mock
- 必须全绿（mock 后端响应）

**Step REFACTOR**：
- 抽 `useChapterActions` composable 统一管理章节级操作

#### Task W3.3 — 世界构建已构建列表 (WorldBuilderView.vue) [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/views/world-builder/__tests__/WorldBuilder.history.spec.ts`
- 测试用例（参考 spec L2-112 scenarios）：
  1. WorldBuilder 右侧加 "已构建世界" 列表（按 created_at 倒序）
  2. 列表项点击加载该世界
  3. 空态：显示 "尚未构建世界"
  4. 复用现有 list API
- 必须先红

**Step GREEN**：
- 改造 [WorldBuilderView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/world-builder/WorldBuilderView.vue)
- 复用现有 list API（**先 grep 确认**）
- 必须全绿

**Step REFACTOR**：
- 抽 `useWorldHistory` composable

#### Task W3.4 — 书目编辑 (NovelManage.vue edit drawer) [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/views/writing/__tests__/NovelManage.edit.spec.ts`
- 测试用例（参考 spec L2-113 scenarios）：
  1. NovelManage 列表行 "编辑" 按钮弹 Drawer
  2. Drawer 表单预填当前书目信息
  3. 保存调 `api_update_novel`（**后端已存在**，见 [writing_novel.py:116-135](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_novel.py#L116-L135)）
  4. 成功后刷新列表
  5. 校验：name 必填，maxlength=32
- 必须先红

**Step GREEN**：
- 改造 [NovelManage.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/NovelManage.vue)
- 新增 `n-drawer` 编辑书目
- 必须全绿

**Step REFACTOR**：
- 抽 `useNovelEdit` composable

#### Task W3.5 — 武戏/文戏独立化 (ChapterWrite.vue 改造 2/3) [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/composables/__tests__/useEnginePanel.spec.ts`
- 新建 `frontend/src/components/writing/__tests__/EnginePanel.spec.ts`
- 测试用例（参考 spec L2-140 scenarios，决策 D8 + 设计 R3 + R5）：
  1. `useEnginePanel` 抽离原 [ChapterWrite.vue:325-343](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue#L325-L343) `combatScore`/`dramaScore` 调用
  2. `EnginePanel.vue` 独立组件，武戏/文戏雷达图 + 维度细项
  3. ChapterWrite 右侧面板改为 `<EnginePanel :editor-content="editorContent" />`
  4. 保留原 `editorContent`/`combatScoreLoading` 等依赖（设计 R3 风险）
  5. EnginePanel 数据从 `useGlobalAudit` 共享（设计 R5）
- 必须先红

**Step GREEN**：
- 新建 `frontend/src/composables/useEnginePanel.ts`
- 新建 `frontend/src/components/writing/EnginePanel.vue`
- 改造 [ChapterWrite.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/writing/ChapterWrite.vue) 内联调 `combatScore`/`dramaScore` 处改为调 `useEnginePanel`
- 路由表加 `/writing/:novelId/engines`（决策 D8），新建 `frontend/src/views/writing/EngineHubView.vue` 聚合六维/涟漪/主题/武戏/文戏/枚举
- 必须全绿

**Step REFACTOR**：
- 抽 `useGlobalAudit` composable 共享数据（设计 R5）
- EnginePanel 拆 `CombatRadar` / `DramaRadar` 子组件

#### Task W3.6 — 枚举候选矩阵 (ChapterWrite.vue 改造 3/3) [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/components/writing/__tests__/EnumerateMatrix.spec.ts`
- 测试用例（参考 spec L2-141 scenarios，决策 D4 + 设计 D8）：
  1. EngineHubView 6 个 tab 之一为 "枚举候选"
  2. 矩阵展示候选 × 评分，可点击应用
  3. 数据源调 `POST /api/v1/writing/{novelId}/enumerate`（**依赖 W1 端点**）
  4. 候选 0 个时空态
  5. 加载/错误态
- 必须先红

**Step GREEN**：
- 新建 `frontend/src/components/writing/EnumerateMatrix.vue`
- 在 EngineHubView 加 tab
- **后端依赖**：W1 窗口的 `api_enumerate`，如未完成需 mock
- 必须全绿

**Step REFACTOR**：
- 抽 `useEnumerate` composable

#### Task W3.7 — split-view 扩展到正文 (ChapterWrite.vue 改造 4/4) [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/components/common/__tests__/SplitViewPanel.spec.ts`
- 测试用例（参考 spec L3-120 scenarios + 设计 R7）：
  1. 通用接口 `SplitViewPanel<T>`：`Props: { source, parsed, diff }`
  2. 复用 [ParseDiffPanel](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/subculture/components/ParseDiffPanel.vue) 的 split-view 布局
  3. ChapterWrite 顶 tab "原文 vs 正文" 切换
  4. 50% 视口宽（设计 R7 防止编辑区挤压）
  5. Props/Emits 与 ParseDiffPanel 一致（保留 06-26 72 测试兼容）
- 必须先红

**Step GREEN**：
- 新建 `frontend/src/components/common/SplitViewPanel.vue`（**通用**）
- 改造 ParseDiffPanel.vue 内部用 `SplitViewPanel` 包装（保持外部 Props/Emits 不变）
- 在 ChapterWrite 加 "原文 vs 正文" 切换
- **Open Question 决策**：diff 计算走前端 `diff-match-patch` 库（轻量） vs 后端 `POST /diff` 端点
  - **推荐**：前端 `diff-match-patch`（避免新增端点，06-26 已有 72 测试覆盖）
  - 备选：后端 `POST /api/v1/writing/{novelId}/diff` 端点
- 必须全绿

**Step REFACTOR**：
- 抽 `useTextDiff` composable

#### Task W3.8 — 首页精简 (HomeView.vue) [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `frontend/src/views/__tests__/HomeView.simplify.spec.ts`
- 测试用例（参考 spec L2-160 scenarios）：
  1. HomeView 移除 "创建作品" 表单（与 NovelManage 重复）
  2. 移除 "导入包" 卡片（与 ImportView 重复）
  3. 保留：欢迎语 + 4 个去重后快捷入口 + 侧栏 3 KPI
  4. **不重复** [06-27-fix tasks.md U03/U04/U07](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/06-27-04-23-fixes/tasks.md) 已修复部分
- 必须先红

**Step GREEN**：
- 改造 [HomeView.vue](file:///d:/workspace/ai-dev/shuxia/frontend/src/views/HomeView.vue)
- 必须全绿

**Step REFACTOR**：
- 保留的快捷入口按 `meta.group` 派生

#### Task W3.9 — 全量验证 + DOC SYNC

**验证门禁**：
```bash
cd frontend
npm run typecheck
npm run build
npm run test
```

**DOC SYNC**：
- 更新 [docs/modules/writing.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/writing.md)（如不存在则新建）
- 记录：CRUD 4 项补全 + split-view 扩展 + 引擎面板 + 枚举矩阵

### Git Commit 规范

每完成 1 个 Task 提交 1 次，commit message 格式：
```
W3.{N}: {TDD 阶段} {Task 描述}

- 涉及 spec: L?-???
- 涉及决策: D3/D4/D8
- 测试: {N} passed
- 验证: typecheck / build / test

🤖 Generated with [Claude Code](https://claude.com/claude-code)
Co-Authored-By: Claude <noreply@anthropic.com>
```

### 硬约束（违反即违规）

1. **TDD 红绿重构**：RED 测试失败 → GREEN 实现 → REFACTOR 清理，**不可跳步**
2. **ChapterWrite.vue 串行**：W3.2 → W3.5 → W3.6 → W3.7 必须按顺序做（同一文件 4 次改造）
3. **后端 API 依赖**：W3.2（章节删除）/ W3.6（枚举）依赖 W1 窗口——如 W1 未完成，先用 mock，等 W1 合并后切真实 API
4. **不修改 router/index.ts 加 meta**：W2 窗口独占（决策 D2 + 路由 6 group）
5. **不修改 App.vue 侧栏**：W2 窗口独占
6. **不实现 W_ workflow UI**：决策 Non-Goal
7. **不修改 proposal.md / spec.md / design.md / tasks.md**（planner 边界外）
8. **不写后端**：本窗口**严禁**修改 backend/ 下任何文件
9. **split-view 决策**：默认前端 `diff-match-patch`，如需后端端点需先告知用户决策
10. **范围冻结**：W3.1 → W3.9 九个 Task，**不增不减**

### 失败处理

- ChapterWrite.vue 测试冲突 → 检查 task 顺序，确保 W3.2 先做再后续
- 后端 API 未就绪 → 用 mock 响应，等 W1 合并后切真实
- typecheck 失败 → 检查 SplitViewPanel Props 与 ParseDiffPanel 兼容性
- 引擎能力数据丢失（设计 R3）→ 用 gitnexus `impact` 查原调用链

### 完成报告

提交后输出：
```
W3 完成 | 审计: {passed}/{total} | 产物: {文件清单} | 证据: typecheck 0 / build pass / test {N} passed
```

### 开始指令

现在请按 W3.1 → W3.2 → W3.3 → W3.4 → W3.5 → W3.6 → W3.7 → W3.8 → W3.9 顺序执行。每个 Task 严格走 RED → GREEN → REFACTOR。**ChapterWrite.vue 改造按 W3.2 → W3.5 → W3.6 → W3.7 串行**。
