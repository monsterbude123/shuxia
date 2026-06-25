# 书侠 ShuXia v0.5 全流程贯通计划

> **基于 skill-novel-engine v2.0 螺旋门禁模型**
> 严格遵循总纲→分卷→分章逐步编排，角色散布→弧光细化→动线梳理
> 版本: 0.5 | 日期: 2026-06-23 | 状态: 待执行

---

## 一 · 当前状态快照

### 已就绪

| 层 | 组件 | 状态 |
|----|------|------|
| 后端 API | `writing.py` — Novel/Chapter/Outline/Volume/Cast/Arc/Trail/Foreshadow/Storyline/Audit CRUD | ✅ 75 符号 |
| 后端 API | `dimensions.py` — 亚文化维度增删改查 | ✅ |
| 后端 Engine | `SubcultureWorldImporter` — 亚文化包导入小说 | ✅ |
| 后端 Engine | AI 生成 (plot design / chapter write / enumeration / trail generate) | ✅ SSE |
| 前端 API | `writing.ts` — 61 函数覆盖全部后端端点 | ✅ |
| 前端路由 | 20 条路由（写作工作台 + 子页面 + 亚文化管理） | ✅ |
| 前端视图 | 15 个 writing/ 视图 + 世界构建器 + 亚文化管理 | ✅ |
| 构建验证 | `vite build` 0 err / `vue-tsc` 通过 / Playwright 22 路由 OK | ✅ |

### 核心差距

| # | 问题 | 严重度 |
|---|------|--------|
| 1 | 小说创建时亚文化选择 + 映射预览未落地前端 | 🔴 阻塞 |
| 2 | PlotDesign 仍是一键生成，未分步迭代 | 🔴 阻塞 |
| 3 | 分卷→角色散布→弧光细化→章节规划缺少串联工作流 | 🔴 阻塞 |
| 4 | 角色动线可视化未验证实际数据流 | 🟡 |
| 5 | 各模块按钮响应未全量验证 | 🟡 |

---

## 二 · 需求全景映射

```
用户需求                              对应组件                        状态
──────────────────────────────────────────────────────────────────────
1. 亚文化维度增删改查                  dimensions.py + PackageDetailView   ✅ 后端 / ⚠️ 前端待验证
2. 模块按钮正常响应                    15 视图逐一验证                     ⚠️ 待系统性排查
3. 创建小说→选择亚文化→映射到上下文     NovelManage + subculture_importer   ❌ 前端映射预览缺失
   ├─ 角色正常解析                    SubcultureWorldImporter            ✅ 后端
   ├─ 剧情正常解析                    SubcultureWorldImporter            ✅ 后端
   └─ 文化映射到维度(规则/道具/地理/文化/背景) DIMENSION_MAP              ✅ 后端
4. 剧情编排(总纲→分卷→分章)            PlotDesign→VolumeDesign→ChapterPlan ❌ 缺串联工作流
   ├─ 分卷剧情骨架                    VolumeDesignView                   ✅ 后端/前端
   ├─ 分卷角色散布                    CastAssignView                     ✅ 后端/前端
   ├─ 角色弧光细化                    CastView(arc mode)                 ✅ 后端/前端
   ├─ 章节剧情骨架细化                ChapterPlanView                     ✅ 后端/前端
   └─ 角色动线梳理                    CharacterTrailView                 ✅ 后端/前端
```

---

## 三 · 螺旋门禁模型映射 (skill-novel-engine §2)

> 以下每个阶段映射到书侠的具体功能模块，严格遵循门禁不可跳过原则。

```
┌────────────────────────────────────────────────────────────────┐
│ P0 沙盒定义 ── 亚文化包 = 种子，小说创建 = 沙盒实例化              │
│                                                                 │
│  输入: 亚文化包 (宪法/物理/势力/角色/剧情种子)                      │
│  产物: Novel 记录 + 维度映射 + 角色池 + 剧情种子                    │
│  门禁: 角色种子正确解析 + 维度映射完整                              │
│  对应: NovelManage 创建弹窗 + SubcultureWorldImporter             │
├────────────────────────────────────────────────────────────────┤
│ P1 骨架搭建 ── 总纲定义 + 分卷骨架 + 角色弧 + 伏笔播种              │
│                                                                 │
│  输入: P0 Novel 世界观                                            │
│  产物: Outline(volumes) + VolumeSkeleton(chapters) + CastArcs     │
│        + Foreshadows + Storylines                                 │
│  门禁: 角色弧完整性检查(无跳级) + 涟漪零 BLOCKER                     │
│  对应: PlotDesign → VolumeDesign → CastAssign → CastView(arc)     │
│        → ForeshadowView                                           │
├────────────────────────────────────────────────────────────────┤
│ P2 剧情编织 ── 章级 8 维规划 + 节拍设计 + 可能性枚举                 │
│                                                                 │
│  输入: P1 分卷骨架 + 角色弧 + 伏笔                                   │
│  产物: ChapterPlan(8维) + BeatSheet + EnumerateResults            │
│  门禁: 赢面公式 PASS + 伏笔覆盖度 ≥70%                              │
│  对应: ChapterPlanView + ChapterWrite(beats)                       │
├────────────────────────────────────────────────────────────────┤
│ P3 细节降噪 ── 场景正文 + 对话 + 描写                                │
│                                                                 │
│  输入: P2 章节规划 + 场景分镜                                        │
│  产物: 章稿正文 + Drafts + Reviews                                  │
│  门禁: 六维评估总分 ≥70 + 主题一致性 ≥80                             │
│  对应: ChapterWrite(正文) + 六维评估面板                             │
├────────────────────────────────────────────────────────────────┤
│ P4 全局润色 ── 节奏热力图 + 伏笔回收报告                             │
│                                                                 │
│  输入: P3 完成的章稿                                                 │
│  产物: 节奏热力图 + 伏笔回收率 + 涟漪清理                              │
│  门禁: 伏笔回收率 ≥90% + 无未解决涟漪                                 │
│  对应: GlobalAuditView + 伏笔仪表盘                                  │
└────────────────────────────────────────────────────────────────┘
```

---

## 四 · Phase 0 — 按钮响应全量验证 (0.5天)

### 目标
每个视图的每个 `<n-button>` 点击后产生预期响应（API 调用 / 状态变更 / 路由跳转），无 console error，无 empty catch 吞错。

### 验证清单

| 视图文件 | 路由 | 关键按钮 | 验证项 |
|---------|------|---------|--------|
| `NovelManage.vue` | `/writing/novels` | 创建小说 / 删除 / 进入写作 | POST→200, DELETE→204, 列表刷新 |
| `WritingWorkspaceView.vue` | `/writing/:novelId` | 侧边栏全部导航项 | 每个 Tab 正确跳转子路由 |
| `PlotDesign.vue` | `/writing/design/:novelId` | 触发设计 / 确认 / AI生成 | POST→SSE流, 确认→状态变更 |
| `DesignOverview.vue` | `/writing/:novelId/overview` | Tab切换(大纲/故事线/角色) | 数据加载200 |
| `VolumeDesignView.vue` | `/writing/:novelId/volume/:n` | 保存/添加章节/删除章节 | PUT→200, 章节列表更新 |
| `CastAssignView.vue` | `/writing/:novelId/volume/:n/cast` | 分配角色/移除/保存 | POST→200, 角色列表刷新 |
| `CastView.vue` | `/writing/:novelId/cast` | 视图切换/添加弧光/编辑/删除 | cards/arc/graph 三视图正常 |
| `ForeshadowView.vue` | `/writing/:novelId/foreshadows` | 添加/编辑/删除/状态切换 | CRUD→200, 状态流转正常 |
| `ChapterPlanView.vue` | `/writing/:novelId/chapter/:n/plan` | 保存/添加节拍/删除节拍 | PUT→200, beats 序列化正确 |
| `ChapterWrite.vue` | `/writing/chapter/:novelId` | 章节选择/写作/审查/润色 | POST→200, 审校按钮响应 |
| `ChapterRead.vue` | `/writing/:novelId/chapter/:n` | 加载内容/切换草稿 | GET→200, 内容渲染 |
| `CharacterTrailView.vue` | `/writing/:novelId/trails` | AI生成动线/编辑/删除 | POST→SSE, PUT→200 |
| `PipelineStatus.vue` | `/writing/pipeline` | 管线状态查看 | GET→200 |
| `PackageStructure.vue` | `/writing/packages` | 查看包列表 | GET→200 |
| `GlobalAuditView.vue` | `/writing/:novelId/audit` | 五项审计按钮 | 各项 POST→200 |
| `PackageDetailView.vue` | `/packages/:id` | Tab切换/文档查看/维度CRUD | 各Tab数据加载 |
| `WorldBuilderView.vue` | `/world-builder` | 构建/导出 | POST→200 |

### 验证方法
```powershell
# 每条路由用 Playwright 打开，检查：
# 1. 无 Vite overlay error
# 2. 页面可交互元素可点击
# 3. 每个按钮点击后 API 返回非 4xx/5xx
# 4. console 无未捕获异常
pwsh scripts/regression-test.ps1
```

### 完成标准
- [ ] 15 视图 × N 按钮，全部有 handler
- [ ] API 调用全部 2xx（Mock 降级可接受）
- [ ] 无 `try {} catch { /* empty */ }` 吞错
- [ ] 每个 catch 块至少 `console.warn` + 用户提示

---

## 五 · Phase 1 — P0 沙盒定义：亚文化维度 + 小说创建映射 (1天)

### 5.1 亚文化维度 CRUD 前端

**目标**: PackageDetailView 增加"维度" Tab，支持增删改查。

**现状**: 后端 `dimensions.py` 4 个端点已就绪，前端缺少交互界面。

**实施**:
```
文件: frontend/src/views/PackageDetailView.vue
  新增 Tab: "维度管理"
  列表: GET /api/packages/{id}/dimensions → 表格展示 {key, label, category, description}
  创建: 弹窗表单 → POST → 刷新列表
  编辑: 行内编辑 label/description/category → PUT → 刷新
  删除: 确认弹窗 → DELETE → 刷新
  约束: key 创建后不可修改

文件: frontend/src/api/writing.ts (或新建 subculture.ts)
  新增: getDimensions / createDimension / updateDimension / deleteDimension
```

### 5.2 小说创建 → 亚文化映射预览

**目标**: NovelManage 创建弹窗中，选定亚文化包后，预览该包将映射到小说的维度内容。

**现状**: `create_novel_with_subculture` 后端就绪，前端 `createNovel` 只传 `{title, package_id}`，无预览。

**实施**:
```
文件: frontend/src/views/writing/NovelManage.vue
  创建弹窗增强:
    Step 1: 输入书名 + 选择亚文化包 (下拉, 调用 listPackages)
    Step 2 (选择包后): 展开"世界观映射预览"面板
      ├─ 角色种子池: 列出 package.manifest.characters 前 5 个
      ├─ 剧情种子: 列出 package.manifest.storylines 前 3 个
      ├─ 维度清单: 按 category 分组显示
      │   ├─ 规则(rules): N 条
      │   ├─ 道具(items): N 条
      │   ├─ 地理(geography): N 条
      │   ├─ 文化(culture): N 条
      │   └─ 背景故事(background): N 条
      └─ 宪法公理预览: taboos 列表
    Step 3: 确认创建 → POST /api/writing/novels → 成功跳转

API 依赖:
  GET /api/packages/{id} → 获取 manifest + docs + dimensions
  POST /api/writing/novels → 创建 Novel (已有)
```

### 5.3 SubcultureWorldImporter 验证

**目标**: 确认 `create_novel_with_subculture` 正确完成以下映射：

| 亚文化包来源 | → | Novel 存储字段 |
|-------------|---|---------------|
| `manifest.constitution` (公理) | → | `novels.taboos` (JSON) |
| `manifest.characters` (角色) | → | `cast_relations` 表 |
| `manifest.plot` (剧情种子) | → | `storylines` 表 |
| `manifest.dimensions[physics]` | → | `novels.world_info` |
| `manifest.dimensions[faction]` | → | `novels.world_info` |
| `manifest.dimensions[geography]` | → | `novels.world_info` |
| `manifest.dimensions[culture]` | → | `novels.world_info` |
| `manifest.dimensions[items]` | → | `novels.world_info` |
| `manifest.dimensions[rules]` | → | `novels.world_info` |
| `manifest.dimensions[background]` | → | `novels.world_info` |

**验证方法**:
```powershell
# 创建测试 Novel 并检查数据库
# POST /api/writing/novels {"title": "测试", "package_id": "<真实ID>"}
# 然后检查 GET /api/writing/novels/{id}/context 返回的 characters/taboos/world_info
```

### 完成标准
- [ ] 维度 Tab 可增删改查，操作后数据持久化
- [ ] 创建小说时显示亚文化映射预览
- [ ] 创建后 Novel Context API 返回完整的角色池 + 维度数据 + 公理
- [ ] 角色/剧情种子正确写入对应表

---

## 六 · Phase 2 — P1 骨架搭建：总纲→分卷→角色散布→弧光→伏笔 (2天)

### 6.1 总纲设计 (PlotDesign) 改造为分步迭代

**现状**: `PlotDesign.vue` 调用 `triggerPlotDesign` → SSE 流 → 一键生成。缺乏分步确认。

**改造目标**: 改为对话式分步迭代：
```
Step 1: AI 生成卷结构建议 → 用户在 UI 中增删调序 → 确认
Step 2: AI 生成故事线建议 → 用户编辑里程碑 → 确认
Step 3: AI 生成伏笔种子建议 → 用户审核 → 确认
Step 4: AI 生成角色关系建议 → 用户调整 → 确认
Step 5: 确认总体设计 → 写入 DB (outline + storylines + foreshadows + cast_relations)
```

**实施**:
```
文件: frontend/src/views/writing/PlotDesign.vue
  重构组件结构:
    <PlotDesignWizard>
      <StepVolumeStructure />      ← AI 建议 + 手动编辑 volumes[]
      <StepStorylines />            ← AI 建议 + CRUD storylines
      <StepForeshadowSeeds />       ← AI 建议 + CRUD foreshadows
      <StepCastRelations />         ← AI 建议 + CRUD relations
      <StepConfirm />               ← 汇总确认 → 批量写入
    </PlotDesignWizard>

后端改动:
  新增: POST /api/writing/{novelId}/design/step/{step_name}
    step_name ∈ {volumes, storylines, foreshadows, cast_relations}
    每个 step API 返回该步骤的 AI 生成建议（JSON），不写入 DB
  保留: POST /api/writing/{novelId}/design/confirm → 批量写入

  新增 schema:
    DesignStepRequest: { step, context (当前已确认的前序步骤数据) }
    DesignStepResponse: { suggestions: [...] }
```

### 6.2 分卷骨架 (VolumeDesignView)

**现状**: `VolumeDesignView.vue` 存在，路由 `/writing/:novelId/volume/:n`，需验证功能完整性。

**功能清单**:
```
□ 卷标题编辑 → PUT /api/writing/{novelId}/volume/{n}
□ 章节列表增删调序 → chapters: [{number, title, summary}]
□ AI 生成章节建议 → POST /api/writing/{novelId}/volume/{n}/suggest-chapters
□ 章节内容预览 (点击展开 → 跳转 ChapterPlanView)
□ 上一卷/下一卷导航
```

### 6.3 分卷角色散布 (CastAssignView)

**现状**: `CastAssignView.vue` 存在，路由 `/writing/:novelId/volume/:n/cast`。

**功能清单**:
```
□ 从角色池拖入/选择角色到当前分卷
□ 标注角色在当前分卷的出场章节范围
□ AI 建议角色分配 → 基于剧情需要推荐角色组合
□ 角色出场率统计 (该分卷中各角色出现章数)
□ 保存 → POST /api/writing/{novelId}/cast-assign
```

**后端 API** (已就绪):
- `GET  /api/writing/{novelId}/volume/{n}/cast` → 获取当前分配
- `POST /api/writing/{novelId}/volume/{n}/cast` → 保存分配

### 6.4 角色弧光细化 (CastView arc mode)

**现状**: `CastView.vue` arc mode 已修复 v-else-if 链，后端 arc CRUD 就绪。

**功能清单**:
```
□ 按分卷/角色查看弧光列表
□ 弧光字段: character_name, volume, arc_type, start_state, end_state, key_events
□ 弧光类型: growth(成长) / fall(堕落) / redemption(救赎) / tragedy(悲剧)
□ 关键事件关联章号 → 跳转到 ChapterPlanView
□ 弧光完整性检查:
  - 同角色跨卷弧光是否衔接 (start_state 与上一卷 end_state 一致)
  - 是否有跳级 (从"不信任"直接到"牺牲"缺少中间状态)
  - AI 建议中间状态
```

**后端 API** (已就绪):
- `GET    /api/writing/{novelId}/arcs`
- `POST   /api/writing/{novelId}/arcs`
- `PUT    /api/writing/{novelId}/arcs/{arc_id}`
- `DELETE /api/writing/{novelId}/arcs/{arc_id}`

### 6.5 伏笔播种 (ForeshadowView)

**现状**: `ForeshadowView.vue` 存在，路由 `/writing/:novelId/foreshadows`。

**功能清单**:
```
□ 双表视图: 已埋未收 | 已回收
□ 伏笔字段: description, planted_chapter, trigger_chapter, resolved_chapter, status
□ 状态机: planted → triggered → resolved
□ 按卷过滤 / 按类型分组
□ 伏笔密度统计 (每卷埋设/回收数量)
□ AI 伏笔建议: 基于当前剧情生成新伏笔
```

**后端 API** (已就绪):
- `GET    /api/writing/{novelId}/foreshadows`
- `POST   /api/writing/{novelId}/foreshadows`
- `PATCH  /api/writing/{novelId}/foreshadows/{fid}`
- `DELETE /api/writing/{novelId}/foreshadows/{fid}`

### 完成标准 (P1 门禁)
- [ ] 总纲生成可逐步迭代确认，非一键黑盒
- [ ] 分卷骨架可逐卷编辑章节
- [ ] 分卷角色列表与骨架章节对应
- [ ] 角色弧光有起点/终点/关键事件，跨卷衔接无跳级
- [ ] 伏笔双表可操作，每卷密度 ≥ 3 个
- [ ] 所有操作持久化 + 可回看

---

## 七 · Phase 3 — P2 剧情编织：章节规划 + 动线梳理 (1.5天)

### 7.1 章节 8 维规划 (ChapterPlanView)

**现状**: `ChapterPlanView.vue` 路由 `/writing/:novelId/chapter/:n/plan`，有基础表单。

**改造目标**: 升级为完整的 8 维模板（对标 skill-novel-engine P2 Step 1）：

| 维度 | 字段 | 当前状态 |
|------|------|---------|
| 1. 定位 | 阶段/叙事功能/情绪基调/字数预估 | ⚠️ 缺字数预估 |
| 2. 时空 | 时间/场景清单/地图参考 | ❌ 缺失 |
| 3. 人物 | 出场角色/当前状态/本章作用/情绪态度 | ⚠️ 有 characters_in_scene，缺状态/作用 |
| 4. 世界观依赖 | 前置文档/涉及规则/新揭示设定 | ❌ 缺失 |
| 5. 剧情 | 核心事件/主线推进/伏笔操作/信息差 | ⚠️ 有 beats，缺信息差 |
| 6. 场景 | 关键场景分镜描述 | ⚠️ scene_description 存在 |
| 7. 衔接 | 前章结尾→本章结尾情绪 | ⚠️ 有 emotional_temperature，缺前后衔接 |
| 8. 科技树 | 本章贡献/使用的科技树节点 | ❌ 缺失 (本作特有) |

**实施**:
```
文件: frontend/src/views/writing/ChapterPlanView.vue
  表单扩展:
    新增字段: word_estimate, location, map_ref, prev_emotion, next_emotion
    新增字段: world_deps[], new_revelations[], info_gap, tech_nodes[]
    伏笔操作: 从已埋伏笔列表选择 → 标注 planted/triggered/resolved
    AI 自动填空: 基于当前章号 + 分卷骨架 + 角色弧光 → 预填 8 维
  保存: PUT /api/writing/{novelId}/chapter/{n}/plan (需新增后端端点)
```

### 7.2 可能性枚举 (ChapterPlan 内集成)

**目标**: 每章规划完成后，提供 AI 枚举的 5 个"下一章"候选方向。

**后端**: `POST /api/writing/novels/{novelId}/enumerate` (SSE) 已就绪。

**前端集成**:
```
ChapterPlanView 底部增加"下一章方向"面板:
  - 按钮"枚举候选方向" → 触发 SSE → 5 卡片展示
  - 每卡片: summary + win_assessment + risk_warning
  - 用户选择 → 预填下一章的 scene_description
```

### 7.3 角色动线梳理 (CharacterTrailView)

**现状**: `CharacterTrailView.vue` 路由 `/writing/:novelId/trails`，后端 trail API 就绪。

**功能清单**:
```
□ 三层视图切换:
  地图层: 角色在地理地图上的动线路径（ECharts graph 渲染，节点=地点，边=移动）
  时间线层: 角色在各章之间的移动序列（纵向时间轴）
  交汇层: 多个角色在同一时间/地点的交汇点高亮

□ AI 生成动线: POST /api/writing/{novelId}/trails/generate
  输入: 分卷骨架 + 角色弧光 + 地理数据
  输出: 每个角色的 [{chapter, location, entry_time, exit_time, purpose}]

□ 手动编辑: PUT /api/writing/{novelId}/trails/{trail_id}

□ 动线导出: 作为写作参考面板数据源
```

**后端 API** (已就绪):
- `GET    /api/writing/{novelId}/trails(?volume=&character=)`
- `POST   /api/writing/{novelId}/trails`
- `PUT    /api/writing/{novelId}/trails/{trail_id}`
- `DELETE /api/writing/{novelId}/trails/{trail_id}`
- `POST   /api/writing/{novelId}/trails/generate`

### 完成标准 (P2 门禁)
- [ ] 每章有完整 8 维规划，可保存/加载
- [ ] 关键冲突章赢面验证 PASS (enumerate API 中 win_assessment)
- [ ] 伏笔覆盖度 ≥70% 章节有伏笔活动
- [ ] 角色动线至少覆盖主角 + 主要配角

---

## 八 · Phase 4 — P3/P4 对接：写作上下文 + 审查门禁 (1天)

### 8.1 写作上下文注入 (ChapterWrite 增强)

**目标**: ChapterWrite 启动时，AI 上下文自动注入完整的写作参考数据。

**现状**: `ChapterWrite.vue` 已有 scene_description + characters_in_scene 输入。

**增强内容**:
```
写作上下文 = {
  本章: ChapterPlan (8维完整数据),
  角色: 出场角色的弧光状态 (当前卷的 start_state → end_state 进度),
  伏笔: 本章需操作的 foreshadows (planted/triggered/resolved),
  动线: 出场角色的当前位置 (从 Trail API 获取),
  世界观: 本章涉及的公理/规则/文化 (从 world_deps 加载),
  衔接: 前章结尾情绪 → 本章承接面
}
```

**实施**:
```
文件: frontend/src/views/writing/ChapterWrite.vue
  新增 ContextPanel 侧栏:
    - 角色弧光进度条 (当前状态 → 本章目标)
    - 伏笔提醒卡片
    - 动线当前位置标注
    - 世界观规则快速参考
  写作区域:
    - 场景描述自动从 ChapterPlan 填充
    - characters_in_scene 自动从 ChapterPlan 填充
```

### 8.2 六维评估面板

**后端**: combat_score / drama_score / theme_check + audit endpoints 已就绪。

**前端**: GlobalAuditView 需增强可视化。
```
□ 六维雷达图: style / logic / character / physics / foreshadow / terminology
□ 每维评分 + 改进建议
□ 武戏四维分 (combat_score)
□ 文戏温度分 (drama_score)
□ 主题信号密度 (theme_check)
□ 通过/失败门禁指示器 (总分≥70 + 主题≥80)
```

### 8.3 伏笔回收仪表盘

```
□ 已埋/已触发/已回收 饼图
□ 到期未收告警 (planned reap_chapter < current_chapter)
□ 回收率进度条 (目标 ≥90%)
□ 按卷分组柱状图
```

### 完成标准 (P3/P4 门禁)
- [ ] 写作时上下文面板可展开，显示角色弧光/伏笔/动线
- [ ] 六维雷达图可渲染
- [ ] 伏笔仪表盘可展示回收率
- [ ] 五项审计全部可执行并返回结果

---

## 九 · 数据库 Schema 对照

```
表名               字段                                      与 P0-P4 的对应
─────────────────────────────────────────────────────────────────────────
novels            id, title, subculture_package_id,         P0 沙盒实例
                  taboos, style_convention, world_info,
                  status, chapter_count, ...

outlines          novel_id, content (JSON volumes)           P1 总纲

volumes           novel_id, vol_num, summary, character_ids  P1 分卷骨架

cast_relations    novel_id, character_name, relations        P0 角色池 / P1 角色散布

cast_arcs         novel_id, character_name, volume,          P1 角色弧光
                  arc_type, start_state, end_state,
                  key_events

foreshadows       novel_id, description, planted_chapter,    P1 伏笔播种
                  trigger_chapter, resolved_chapter, status

storylines        novel_id, name, start_chapter,             P1 故事线
                  end_chapter, milestones

chapters          novel_id, chapter_number, title,           P2/P3 章节
                  content, scene_description,
                  characters_in_scene, beat_sheet, ...

trails            novel_id, character_name, volume,          P2 动线
                  chapter, location, entry_time,
                  exit_time, purpose

dimensions        package_id, key, label, category,           P0 维度
                  description

── 亚文化包相关 ──
packages          id, name, version, description, ...
documents         package_id, file, content, category, ...
```

---

## 十 · 实施顺序 (依赖图)

```
Phase 0 (0.5d) ── 按钮响应验证 (并行于其他 Phase)
     │
Phase 1 (1d)   ── 维度 CRUD 前端 + 小说创建映射预览
     │
     ▼
Phase 2 (2d)   ── PlotDesign 改造 → VolumeDesign → CastAssign → CastView(arc) → Foreshadow
     │              ↑ 顺序依赖：总纲 → 分卷 → 散布角色 → 细化弧光 → 埋设伏笔
     │
     ▼
Phase 3 (1.5d) ── ChapterPlan(8维) → 枚举 → 动线
     │              ↑ 依赖 P2 的分卷骨架 + 角色弧光
     │
     ▼
Phase 4 (1d)   ── ChapterWrite 上下文注入 → 六维评估 → 伏笔仪表盘
                    ↑ 依赖 P2/P3 的所有数据
```

---

## 十一 · 门禁检查清单 (全流程完成标准)

### P0 门禁
- [ ] 亚文化维度前端可增删改查，操作持久化
- [ ] 创建小说时亚文化映射预览可展开查看
- [ ] 角色种子正确解析到 cast_relations 表
- [ ] 剧情种子正确解析到 storylines 表
- [ ] 文化规则按 category 正确分组到 world_info

### P1 门禁
- [ ] 总纲可分步生成 + 手动编辑 + 持久化
- [ ] 分卷骨架可逐卷生成 + 章节增删调序
- [ ] 分卷角色列表与骨架章节对应
- [ ] 角色弧光有起点/终点/关键事件，无跳级
- [ ] 伏笔双表可操作，每卷密度 ≥ 3 个
- [ ] 涟漪传播零 BLOCKER

### P2 门禁
- [ ] 每章有完整 8 维规划 (8/8 字段有值)
- [ ] 关键冲突章赢面验证 PASS
- [ ] 伏笔覆盖度 ≥70% 章节有伏笔活动
- [ ] 主角 + 主要配角动线已梳理

### P3/P4 门禁
- [ ] 六维评估总分 ≥70
- [ ] 主题一致性 ≥80
- [ ] 伏笔回收率 ≥90%
- [ ] 无未解决涟漪

### 全局
- [ ] 每个模块每个按钮正常响应 (Phase 0)
- [ ] 全流程可操作：创建→选包→骨架→角色→弧光→章节→写作→审查
- [ ] ChatLog 持久化 + 可回看
- [ ] `npm run typecheck` (vue-tsc --noEmit) 通过
- [ ] `npx vite build` 0 err 0 warn
- [ ] Playwright 22 路由回归测试全部通过

---

## 十二 · 约束与注意事项

1. **DOC FIRST** — 功能变更前先更新此文档，改动意图同步到文档
2. **改动要小** — 每个子任务聚焦单一文件/组件，方便审查
3. **不做直接数据库操作** — 所有数据变更走 API → Service → DB
4. **验证门禁不可跳过** — 每个 Phase 完成后跑 pytest + 浏览器冒烟
5. **维度 key 不可变** — 创建后只可改 label/description/category
6. **不胡编路径** — 所有文件路径以实际文件系统为准
7. **先停锁文件进程** — Docker 容器在操作变更前停止
8. **严格按 skill-novel-engine 指导** — 螺旋门禁不可跳过，弧光不可跳级，伏笔不可遗漏
9. **编码 UTF-8 无 BOM** — 所有文件使用 UTF-8 (无 BOM) 编码
10. **Docker 容器内 @ 别名** — 通过 vite.config.ts resolve.alias 解析，packages.json 的 exports 字段不可用

---

## 十三 · 参考文档索引

| 文档 | 用途 |
|------|------|
| `skill-novel-engine/SKILL.md` §0-§2 | 快速启动 + 螺旋门禁模型 |
| `skill-novel-engine/workflows/P0_沙盒定义.md` | 种子→公理→物理→势力→角色 |
| `skill-novel-engine/workflows/P1_骨架搭建.md` | 卷结构→角色弧→冲突网络→伏笔 |
| `skill-novel-engine/workflows/P2_剧情编织.md` | 8维规划→可能性枚举→赢面验证 |
| `skill-novel-engine/agents/plot_orchestrator.md` | 剧情编排 Agent 定义 |
| `skill-novel-engine/references/gate_protocol.md` | 门禁三级制 + Agent 切换协议 |
| `skill-novel-engine/references/ripple_engine.md` | 涟漪传播算法 |
| `skill-novel-engine/references/enumeration_engine.md` | 可能性枚举算法 |
| `skill-novel-engine/references/six_dim_evaluation.md` | 六维评估引擎 |
| `shuxia/docs/plan-v0.4-full-workflow.md` | 前序计划 (v0.4) |
| `shuxia/docs/plan-fullstack-workflow-merged.md` | 历史计划参考 |