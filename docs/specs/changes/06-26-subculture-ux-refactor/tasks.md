# Tasks: 06-26-subculture-ux-refactor

> 创建日期: 2026-06-26
> 来源 Design: design.md（9 决策 D1-D9）
> 来源 Specs: 5 个 spec.md 共 40 scenarios
> 总计：8 Phase / 42 任务 / 36.25 小时
> 优先级：P0（必做，阻塞） / P1（必做，非阻塞） / **用户驱动**（外部依赖，需用户参与）

## 任务格式说明

```
- [ ] X.Y 描述 (时间, D编号, spec: capability scenario N)
       │    │       │              └─ 关联 spec 场景（追溯源）
       │    │       └─ 关联决策编号（追溯 design.md）
       │    └─ 预估耗时
       └─ Phase.任务序号
```

---

## P1 后端基础 (7.25h, P0)

> 目标：完成 schema 迁移 + extract 双层存储 + reparse 同步事务。后续所有任务的数据基础。

- [x] 1.1 编写 `_migrate_subculture_library_source_doc` 迁移函数 (45min, D1, spec: subculture-source-tracing scenario 1)
  - 在 `backend/database.py` 新增函数，参照 `_migrate_chapters_plan_data` 范式
  - PRAGMA table_info → ALTER TABLE ADD COLUMN source_doc_file TEXT
  - 挂载到 init_db，紧跟 `_migrate_chapters_plan_data(db)` 之后
  - 同步修改 `backend/infrastructure/persistence/schema/subculture.sql` 行 80-90 在 CREATE TABLE 中加入 `source_doc_file TEXT`（新库直接具备）

- [x] 1.2 测试：迁移幂等性 + 历史数据 NULL 容忍 (30min, D1, spec: subculture-source-tracing scenario 2)
  - 测试重复执行 init_db 不报错
  - 测试历史无 source_doc_file 条目查询返回 null，不抛 500
  - 测试在已有数据的库上执行迁移，旧数据 source_doc_file 为 NULL

- [x] 1.3 extract_library 改造写入 source_doc_file（表级） (1h, D2, spec: subculture-source-tracing scenario 1)
  - 修改 `backend/interfaces/api/v1/subculture.py` 行 287-290 的 INSERT 语句
  - 表级 source_doc_file 取 `docs[0]["file"]`（已 ORDER BY file）
  - INSERT 列扩展为 (id, type, name, content, tags, source_package_id, source_doc_file)
  - 提取 extract 内核到 `backend/subculture/services/library_sync_service.py::extract_library_inner(db, package_id)`（D3 重构前置）

- [x] 1.4 extract_library 改造写入 entry.file（entry 级） (1h, D2, spec: subculture-source-tracing scenario 1)
  - 修改 subculture.py 行 278-285 的 entry dict
  - 新增 `"source_doc_file": d["file"]` 字段
  - 保留原 key/value/tags/examples 不变（兼容性）
  - 响应中 entries 数组每项含 source_doc_file

- [x] 1.5 测试：extract 后表级 + entry 级 file 正确 (45min, D2, spec: subculture-source-tracing scenario 1)
  - 测试 extract 后 subculture_library.source_doc_file = docs[0].file
  - 测试 content.entries[].source_doc_file 各自等于对应 doc.file
  - 测试幂等：已存在 (name, type, source_package_id) 跳过时不破坏现有 source_doc_file

- [x] 1.6 api_reparse_package 同步事务（全删全建） (1.5h, D3, spec: reparse-library-sync scenario 1-3)
  - 修改 `backend/subculture/routers/packages.py` 行 147-212 的 api_reparse_package
  - BEGIN TRANSACTION → UPDATE documents.category → DELETE FROM subculture_library WHERE source_package_id=? AND source_doc_file IS NOT NULL → 调 extract_library_inner → COMMIT
  - 异常时 ROLLBACK
  - 三计数响应：updated_docs / deleted_items / created_items
  - 保留 reclassified / total 字段（兼容旧前端）
  - manifest.yaml 更新与 ChromaDB 更新放在事务外（非关键路径）

- [x] 1.7 测试：reparse 后库条目正确重建，手工条目保留 (1h, D3, spec: reparse-library-sync scenario 4-7)
  - 测试 reparse 后旧条目删除、新条目创建、计数正确
  - 测试 source_doc_file IS NULL 的手工条目保留
  - 测试幂等：连续两次 reparse（无变化）第二次三计数为 0
  - 测试 category 未变化的条目被保留或重建为等价条目

- [x] 1.8 测试：reparse 事务失败时回滚 (45min, D3, spec: reparse-library-sync scenario 4)
  - Mock `_infer_category` 抛异常
  - 验证 documents.category 未变更、subculture_library 未删除
  - 验证响应为 500 错误，非"documents 已更新但 library 仍旧"中间态

---

## P2 后端 API (3h, P0)

> 目标：完成 5 个新 API 端点，对齐 design.md §3.3 接口契约。

- [ ] 2.1 POST /api/v1/subculture/extract/{package_id} (45min, D7, spec: import-extract-merge scenario 1)
  - 在 `backend/interfaces/api/v1/subculture.py` 新增路由
  - 路径参数 package_id，调 extract_library_inner
  - 响应格式见 design.md §3.3.1
  - 404 Package not found 错误处理

- [ ] 2.2 GET /api/v1/subculture/entries/{entry_id}/source (30min, spec: subculture-source-tracing scenario 4)
  - 新增路由，按 entry_id 查 subculture_library
  - 关联查 documents 表取 content
  - 文档不存在时返回 exists=false（spec scenario 5）
  - 404 Entry not found 错误处理

- [ ] 2.3 GET /api/v1/subculture/entries/{entry_id}/diff (45min, spec: parse-diff-view scenario 1-3)
  - 新增路由，聚合 raw_markdown + parsed 字段
  - parsed 来自 entry.content.entries[] 的对应项
  - referenced_count = COUNT(subculture_library WHERE source_doc_file=该 entry 的 file)
  - 空字段返回 null（前端显示"未解析"，spec scenario 3-4）

- [ ] 2.4 POST /api/v1/subculture/packages/{package_id}/reparse（含库同步） (45min, D3, spec: reparse-library-sync scenario 5)
  - 新增路由（与 P1.6 改造的原 `/packages/{id}/reparse` 并存，路径别名）
  - 调用同一 library_sync_service 内核
  - 响应含三计数

- [ ] 2.5 GET /api/v1/subculture/library?package_id=（含 source_doc_file） (30min, D8, spec: subculture-library-browse scenario 1)
  - 修改现有 GET /api/v1/subculture-library 端点
  - 响应 items 每项含 source_doc_file 字段
  - 支持 source_doc_file query 参数过滤（spec L1-050 scenario 6 反向跳转）
  - 支持 package_id query 参数过滤

- [ ] 2.6 集成测试：5 个端点契约 + 错误码 (45min, spec: 全部)
  - TestClient 逐端点测试 200/404/500
  - 验证响应 JSON 字段完整
  - 验证 source_doc_file 字段存在且类型正确

---

## P3 前端基础 (3.75h, P0)

> 目标：搭建前端可复用组件骨架与状态管理。

- [ ] 3.1 创建 useAppStore 已完成（沿用） (0min)
  - 现有 `frontend/src/stores/app.ts` 已存在，无需新建
  - 仅确认导出方式与 useSubcultureLibrary 一致

- [ ] 3.2 创建 ParseDiffPanel.vue 组件骨架 (1h, D5, spec: parse-diff-view scenario 1)
  - 新建 `frontend/src/views/subculture/components/ParseDiffPanel.vue`
  - 左右分栏 grid-template-columns: 1fr 1fr
  - 左侧标题"原文 (Raw Markdown)"，右侧标题"解析后字段"
  - 顶部文档选择器 n-select
  - Props/Emits 按 design.md D5 契约定义

- [ ] 3.3 ParseDiffPanel.vue Props/Emits 定义 + 单元测试 (45min, D5, spec: parse-diff-view scenario 2-4)
  - 新建 `ParseDiffPanel.test.ts`
  - 测试 Props 传入后渲染正确
  - 测试 navigate-to-file emit
  - 测试空字段显示"未解析"占位（spec scenario 3-4）
  - 测试空 content 显示"该文档无 raw markdown 内容"（spec scenario 2）

- [ ] 3.4 创建 useSubcultureLibrary store（URL query 同步） (1h, D8, spec: subculture-library-browse scenario 11)
  - 新建 `frontend/src/stores/subcultureLibrary.ts`
  - useRoute + useRouter 双向同步 query
  - 暴露 selectedPackageId / selectedEntryId / selectedTab / sourceDocFileFilter
  - 暴露 setPackage / setEntry / setTab / setSourceDocFile
  - 用 router.replace 避免污染 history

- [ ] 3.5 单元测试：URL query ↔ store 双向绑定 (45min, D8, spec: subculture-library-browse scenario 11)
  - 测试 setPackage 后 URL query.package 更新
  - 测试刷新（mock route.query）后 selectedPackageId 恢复
  - 测试 setEntry 后 URL query.entry 更新
  - 测试 source_doc_file query 过滤生效

---

## P4 库三栏重构 (9.5h, P0)

> 目标：SubcultureLibrary.vue 整体重构为 Swiss 网格三栏，覆盖 spec L4-201 全部 11 scenarios。

- [ ] 4.1 SubcultureLibrary.vue CSS Grid 2fr/6fr/4fr 布局 (1.5h, D4, spec: subculture-library-browse scenario 1)
  - 替换现有 n-tabs 结构为 grid 布局
  - grid-template-columns: 2fr 6fr 4fr
  - gap: 1px + background: var(--shuxia-border) 形成 1px 分隔线
  - height: calc(100vh - 60px)
  - 顶栏 SHUXIA / 亚文化工作区 + 包选择器 + 导入新包 CTA
  - 紫色 #7C3AED 主调 + 橙 #F97316 CTA + Fira Code 字体

- [ ] 4.2 左栏：包列表 + 搜索 + 筛选 (1.5h, D4, spec: subculture-library-browse scenario 3-4)
  - 树形结构：根节点"全部" → 包节点 → 分类子节点（5 类型）
  - 每节点显示条目计数
  - 选中节点紫色高亮
  - 空分类节点灰色不可点击（spec scenario 5）
  - 点击包节点 setPackage，点击分类子节点 setPackage + setTab

- [ ] 4.3 中栏：entry 列表 + 批量选择 (1.5h, D4, spec: subculture-library-browse scenario 5-6)
  - 实时搜索框（key/value/tags 任意字段包含，延迟 ≤200ms）
  - 显示"找到 N 个匹配"计数
  - 列表项含复选框（多选）
  - 空态引导卡片（"导入新包" + "新建条目" CTA，spec scenario 6）

- [ ] 4.4 右栏：entry 详情 + source 链接 (1.5h, D4, spec: subculture-library-browse scenario 7-8)
  - 显示条目名称、类型 tag、tags
  - 嵌入 ParseDiffPanel 子面板
  - 底部按钮组：编辑、查看原文、删除
  - 查看原文按钮：source_doc_file 非空时显示，点击 window.open 新 tab（spec scenario 7）
  - source_doc_file 为 null 时隐藏查看原文按钮（spec scenario 8）
  - 编辑切换原地模式（不弹 n-modal）

- [ ] 4.5 底部浮动栏：批量删除/改 tag/改分类 (1.5h, D6, spec: subculture-library-browse scenario 9)
  - selectedIds.length > 0 时滑入（transition 200ms ease-out）
  - 显示"已选 N 项"
  - 按钮：删除（n-popconfirm）、导出（下载 JSON）、移动分类（n-select）
  - 列表保持滚动位置不跳动
  - position: sticky; bottom: 0;

- [ ] 4.6 n-drawer 移动端降级 (1h, D9, spec: subculture-library-browse scenario 10)
  - @media (max-width: 1023px) 切换为单栏
  - 左栏改 n-drawer placement="left"
  - 右栏改 n-drawer placement="right"
  - 顶部汉堡按钮触发左 drawer
  - 点击列表条目触发右 drawer
  - 优先级：列表 > 详情 > 树

- [ ] 4.7 E2E 测试：三栏布局 + 交互 (1.5h, spec: subculture-library-browse scenario 11)
  - 截图三栏布局，vision-audit 验证
  - 测试左栏选包 → 中栏筛选
  - 测试中栏搜索 → 列表过滤
  - 测试点击条目 → 右栏显示详情
  - 测试多选 → 浮动栏出现
  - 测试 URL query 更新（spec scenario 11）

---

## P5 解析对比 Tab (3.5h, P1)

> 目标：PackageDetailView 新增解析对比 Tab，复用 ParseDiffPanel。

- [ ] 5.1 ParseDiffPanel 左右分栏实现 (1h, D5, spec: parse-diff-view scenario 1)
  - 完善 P3.2 骨架为完整实现
  - 左右分栏 grid-template-columns: 1fr 1fr
  - 顶部文档选择器 n-select
  - 默认选中第一份文档

- [ ] 5.2 解析前原文显示（来自 source_file） (45min, spec: parse-diff-view scenario 2)
  - 调 GET /api/v1/subculture/entries/{entry_id}/source 获取 raw_markdown
  - 渲染 documents.content 原始 markdown
  - 空 content 显示"该文档无 raw markdown 内容"占位

- [ ] 5.3 解析后结构化数据展示 (45min, spec: parse-diff-view scenario 3-4)
  - 调 GET /api/v1/subculture/entries/{entry_id}/diff 获取 parsed 字段
  - 渲染 title / category / description / load_triggers
  - 空字段显示"未解析"灰色文本（spec scenario 3-4）
  - 颜色统一：未解析占位使用同一灰色

- [ ] 5.4 双向跳转：entry → file / file → entry (1h, D5, spec: parse-diff-view scenario 5-7)
  - entry → file：emit navigate-to-file，父组件 window.open 新 tab
  - file → entry：右侧显示"该文档已贡献到 N 个库条目 →"链接（N>0 时）
  - 点击链接跳转 /subculture-library?source_doc_file={file}
  - 测试 N=0 时不显示链接

- [ ] 5.5 E2E 测试：解析对比 Tab 全流程 (1h, spec: parse-diff-view scenario 6-7)
  - 打开解析对比 Tab
  - 切换文档同步刷新两侧
  - 测试空字段"未解析"占位
  - 测试双向跳转链接
  - 测试"重新解析此文档"按钮（如实现）

---

## P6 导入合并 (2.25h, P1)

> 目标：ImportView 串行流程 import → extract → 跳库。

- [ ] 6.1 ImportView.vue 串行流程（import → extract → 跳库） (1h, D7, spec: import-extract-merge scenario 1-3)
  - 修改 `frontend/src/views/ImportView.vue` 行 169/188
  - 移除 setTimeout，改为 await extract
  - ZIP 导入成功 → POST /api/v1/subculture-library/extract → router.push('/subculture-library?package=' + pkgId)
  - 文件夹导入走相同流程
  - toast 显示"导入成功，已提取 N 个条目"

- [ ] 6.2 失败回退 + 错误提示 (45min, D7, spec: import-extract-merge scenario 4-6)
  - extract 5xx/超时 → toast.warning + router.push('/packages/' + pkgId)
  - extract 返回 created_count=0 → 仍跳库 + toast"库中已有该包的条目"
  - import 失败 → 不调 extract，显示错误详情（保留 n-collapse）

- [ ] 6.3 E2E 测试：完整 import → extract → 库 路径 (45min, spec: import-extract-merge scenario 7-9)
  - 测试 ZIP 导入完整流程
  - 测试 extract 失败回退到包详情
  - 测试 SubcultureLibrary 顶部"导入新包"按钮跳 /import
  - 测试 PackageDetailView 保留"提取到库"按钮（spec scenario 7-9）

---

## P7 集成验收 (5.5h, P1, **用户驱动**)

> 目标：vision-audit 三阶段验收，确认 UI 实际效果。
> **本 Phase 为用户驱动**：需要用户参与截图审查与边界态确认。

- [ ] 7.1 vision-audit Phase 1 页面级截图 (1h, **用户驱动**)
  - 截图 `/subculture-library` 三栏全貌
  - 截图 `/packages/pkg-001` 解析对比 Tab
  - 截图 `/import` 导入页
  - 运行 `node .trae/skills/vision-audit/scripts/vision-audit.mjs --dir <screenshots>`

- [ ] 7.2 vision-audit Phase 2 交互级逐元素 (2h, **用户驱动**)
  - 大脑-眼球流水线：一次一个操作 + 截图 + 审查
  - 测试左栏选包 → 中栏筛选
  - 测试中栏搜索
  - 测试点击条目 → 右栏详情
  - 测试多选 → 浮动栏
  - 测试查看原文新 tab
  - 每步检查后台日志

- [ ] 7.3 vision-audit Phase 3 边界态（空库/错误态/长名称） (1.5h, **用户驱动**)
  - 空库：删除所有条目，截图空态引导卡片
  - 错误态：停后端，截图错误提示
  - 长名称：导入长文件名包，截图不溢出
  - 历史条目：source_doc_file=null 条目，确认查看原文按钮隐藏

- [ ] 7.4 修复验收发现的问题 (1h, **用户驱动**)
  - 根据 vision-audit 报告修复布局/样式/交互问题
  - 重新截图验证修复
  - 记录修复项到验收报告

---

## P8 DOC SYNC (1.5h, P0)

> 目标：完成代码变更后同步模块文档。
> 触发：implementer 完成 P1-P6 后启动（DOC SYNC GATE）。

- [ ] 8.1 更新 docs/modules/subculture.md (30min)
  - 新增 source_doc_file 字段说明 + 迁移函数引用（D1）
  - 新增 ParseDiffPanel.vue 章节 + Props/Emits 契约（D5）
  - 修改 Extract 流程小节：双层存储说明（D2）
  - 修改 Reparse 流程小节：同步事务 + 三计数响应（D3）

- [ ] 8.2 更新 docs/modules/interfaces.md (30min)
  - 新增 5 个 API 端点签名（design.md §3.3）
  - 标注新增字段 source_doc_file
  - 标注 reparse 响应新增三计数字段

- [ ] 8.3 更新 docs/architecture.md (30min)
  - 新增"亚文化库三栏架构"小节
  - 描述 CSS Grid 2fr/6fr/4fr 布局（D4）
  - 描述 URL query 状态管理（D8）
  - 描述 n-drawer 移动端降级（D9）

- [ ] 8.4 更新 docs/CODEMAPS/subculture.md (30min)
  - 新增组件依赖图：SubcultureLibrary → ParseDiffPanel → DocViewer
  - 新增 store 依赖：useSubcultureLibrary ↔ route/router
  - 新增后端模块依赖：routers → library_sync_service → database

---

## 汇总

| Phase | 任务数 | 时长 | 优先级 | 类型 |
|-------|-------|------|--------|------|
| P1 后端基础 | 8 | 7.25h | P0 | 编码+测试 |
| P2 后端 API | 6 | 3h | P0 | 编码+测试 |
| P3 前端基础 | 5 | 3.75h | P0 | 编码+测试 |
| P4 库三栏重构 | 7 | 9.5h | P0 | 编码+E2E |
| P5 解析对比 Tab | 5 | 3.5h | P1 | 编码+E2E |
| P6 导入合并 | 3 | 2.25h | P1 | 编码+E2E |
| P7 集成验收 | 4 | 5.5h | P1 | **用户驱动** |
| P8 DOC SYNC | 4 | 1.5h | P0 | 文档 |
| **合计** | **42** | **36.25h** | — | — |

## 依赖关系

```
P1 (后端基础) ──┬─→ P2 (后端 API) ──┐
                │                    ├─→ P4 (库三栏) ──┬─→ P7 (集成验收) ──→ P8 (DOC SYNC)
                └─→ P3 (前端基础) ──┘                  │
                                                       ├─→ P5 (解析对比 Tab) ──┘
                                                       └─→ P6 (导入合并) ──┘
```

- P1 必须先完成（P2/P3/P4 依赖 source_doc_file 字段）
- P3 必须先完成（P4/P5 依赖 ParseDiffPanel + useSubcultureLibrary）
- P4 必须先完成（P7 验收依赖三栏布局）
- P5/P6 可并行（无相互依赖）
- P7 必须最后（用户驱动验收）
- P8 在 P1-P6 完成后启动（DOC SYNC GATE）

## 完成判据

- [ ] P1-P6 所有任务 [x] 完成
- [ ] 所有单测通过（uv run pytest -m "not slow"）
- [ ] 所有 E2E 通过（npm run test:e2e:all）
- [ ] P7 vision-audit 三阶段通过
- [ ] P8 四份文档更新完成
- [ ] design.md §6 验收门禁全部 [x]
- [ ] reviewer agent 审查通过
