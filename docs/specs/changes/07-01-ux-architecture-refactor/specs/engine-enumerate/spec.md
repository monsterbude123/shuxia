# engine-enumerate

> L2-141
> 来源 Proposal: docs/specs/changes/07-01-ux-architecture-refactor/proposal.md §C5.3
> 关联决策: D4 (本 spec 内实现枚举候选矩阵)
> 状态: draft
> 类型: MODIFIED（前端 + 新增 1 个后端端点）

后端 SHALL 新增 `POST /api/v1/writing/{novel_id}/enumerate` 端点，实现枚举候选矩阵（参考 `docs/references/shuxia-novel-engine/scripts/enumerate.py` 的四层约束过滤 + 三维评分逻辑）。前端 SHALL 在 `EngineHubView.vue` 渲染"枚举"Tab，矩阵展示候选 × 评分（逻辑 40% / 惊喜 35% / 主题 25%），每行可点击应用至当前章节。**业务价值**：用户可基于章节当前快照（地点/角色/科技/威胁/目标）生成多个剧情走向候选，按三维评分排序，辅助决策。

## ADDED Requirements

### Requirement: 后端 enumerate 端点

> 来源: backend 0 实现（gitnexus query 0 命中），仅 docs/scripts 参考
> 变更: 新增 `POST /api/v1/writing/{novel_id}/enumerate` 端点（FastAPI 标准 `@router.post`）

#### Scenario: 端点注册

- **GIVEN** 端点注册完成
- **WHEN** 查看路由表
- **THEN** SHALL 注册 `POST /api/v1/writing/{novel_id}/enumerate`
- **AND** 接受 body `{ chapter_num: int, count?: int = 5 }`
- **AND** 返回 `{ candidates: [{ id, title, summary, scores: { logic: int, surprise: int, theme: int, total: int }, constraints_passed: string[] }] }`

#### Scenario: 算法复用

- **GIVEN** 后端实现完成
- **WHEN** 阅读代码
- **THEN** SHALL 复用 `references/shuxia-novel-engine/scripts/enumerate.py` 的 `_extract_snapshot` 逻辑（提取 5 维：location/characters/tech_level/threats/goals）
- **AND** SHALL 复用四层约束过滤（角色存活/地理可达/科技自洽/伏笔不冲突）
- **AND** SHALL 复用三维评分（逻辑 40% / 惊喜 35% / 主题 25%）
- **AND** SHALL NOT 重复实现参考脚本逻辑（DRY）

#### Scenario: 快照提取

- **GIVEN** 章节 5 的章节文件存在
- **WHEN** 调用端点 `POST /writing/novel-001/enumerate` body `{ chapter_num: 5 }`
- **THEN** 后端 SHALL 提取 5 维快照
- **AND** 快照 SHALL 包含 `location`（地点）/ `characters`（出现的角色列表）/ `tech_level`（涉及的科技）/ `threats`（威胁/危机关键词）/ `goals`（目标/计划）

#### Scenario: 候选生成

- **GIVEN** 快照提取成功 + `count=5`
- **WHEN** 端点处理
- **THEN** SHALL 生成 5 个候选（默认 5）
- **AND** 每个候选 SHALL 包含 `id`（uuid）/ `title`（剧情走向标题）/ `summary`（50-200 字概要）
- **AND** SHALL NOT 返回空数组

#### Scenario: 评分计算

- **GIVEN** 候选生成完成
- **WHEN** 端点计算评分
- **THEN** 每个候选 SHALL 包含 `scores: { logic, surprise, theme, total }`
- **AND** `total` SHALL = `logic*0.4 + surprise*0.35 + theme*0.25`（精确到整数）
- **AND** `logic`/`surprise`/`theme` SHALL 各为 0-100 整数
- **AND** SHALL NOT 出现 NaN 或 null

#### Scenario: 约束过滤

- **GIVEN** 候选生成时触发约束检查
- **WHEN** 端点处理
- **THEN** SHALL 检查角色存活约束（候选中不应有已死亡角色作为主角）
- **AND** SHALL 检查地理可达约束（候选场景不应跨大区跳跃）
- **AND** SHALL 检查科技自洽约束（候选不应引用未在快照出现的科技）
- **AND** SHALL 检查伏笔不冲突约束（候选不应解决尚未埋下的伏笔）
- **AND** 通过约束的候选 SHALL 列出 `constraints_passed`（通过的约束名数组）

#### Scenario: 章节不存在

- **GIVEN** 章节 999 不存在
- **WHEN** 调用 `POST /writing/novel-001/enumerate` body `{ chapter_num: 999 }`
- **THEN** SHALL 返回 `404 Not Found` + `{ "error": "chapter_not_found" }`
- **AND** SHALL NOT 返回空候选数组

#### Scenario: count 越界

- **GIVEN** 调用 `count=100`
- **WHEN** 端点处理
- **THEN** SHALL 限制为 `count=10`（最大值保护）
- **AND** SHALL NOT 因性能问题导致超时

#### Scenario: 错误 novelId

- **GIVEN** novelId 不存在
- **WHEN** 调用 `POST /writing/missing-novel/enumerate`
- **THEN** SHALL 返回 `404 Not Found` + `{ "error": "novel_not_found" }`

### Requirement: 前端 EngineEnumeratePanel 组件

> 来源: 新增组件
> 变更: 在 EngineHubView 渲染枚举 Tab

#### Scenario: 组件位置

- **GIVEN** EngineHubView 挂载 + 枚举 Tab 激活
- **WHEN** 渲染完成
- **THEN** SHALL 渲染 `EngineEnumeratePanel.vue`
- **AND** SHALL 显示章节选择器（默认当前章节）
- **AND** SHALL 显示"生成候选"按钮

#### Scenario: 生成候选请求

- **GIVEN** 用户选择章节 5 + 点击"生成候选"
- **WHEN** 交互触发
- **THEN** SHALL 调用 `POST /api/v1/writing/novel-001/enumerate` body `{ chapter_num: 5, count: 5 }`
- **AND** SHALL 显示 loading 态（按钮 disabled + spinner）
- **AND** SHALL NOT 重复触发（防抖）

#### Scenario: 候选矩阵展示

- **GIVEN** 端点返回 5 个候选
- **WHEN** 组件渲染
- **THEN** SHALL 渲染表格（行=候选，列=标题/概要/逻辑分/惊喜分/主题分/总分/约束）
- **AND** SHALL 按总分降序排列
- **AND** SHALL NOT 出现乱序

#### Scenario: 单元格内容

- **GIVEN** 候选 X 评分 `{ logic: 80, surprise: 70, theme: 90, total: 80 }`
- **WHEN** 单元格渲染
- **THEN** 标题列 SHALL 显示候选标题
- **AND** 概要列 SHALL 显示 50-200 字概要
- **AND** 各分项列 SHALL 显示数字 + 进度条
- **AND** 总分列 SHALL 高亮（粗体 + 颜色编码：≥80 绿 / 60-79 黄 / <60 红）

#### Scenario: 约束徽章

- **GIVEN** 候选 X 通过 3 个约束
- **WHEN** 单元格渲染
- **THEN** SHALL 在该行末尾显示约束徽章（"角色存活 ✓" / "地理可达 ✓" / "科技自洽 ✓"）
- **AND** 未通过约束 SHALL 显示灰色"未通过 ✗"
- **AND** SHALL NOT 仅显示数字

#### Scenario: 点击应用候选

- **GIVEN** 候选 X 渲染完成
- **WHEN** 用户点击"应用"按钮
- **THEN** SHALL 弹确认弹窗"应用候选 X 至章节 5 草稿？"
- **AND** 用户确认后 SHALL 调 `PUT /api/v1/writing/novel-001/chapter/5` body `{ draft_outline: candidate.summary }`
- **AND** 成功 SHALL 跳转 `/writing/novel-001/chapter/5` 并显示 toast "已应用候选 X"
- **AND** SHALL NOT 静默修改章节内容

#### Scenario: 错误态

- **GIVEN** 端点返回 5xx
- **WHEN** 前端处理
- **THEN** SHALL 显示错误提示 + "重试"按钮
- **AND** SHALL NOT 闪现空矩阵

#### Scenario: 空态

- **GIVEN** 用户未选章节
- **WHEN** EngineEnumeratePanel 渲染
- **THEN** SHALL 显示"请先选择章节"
- **AND** SHALL 禁用"生成候选"按钮

### Requirement: 与引擎能力统一入口联动

#### Scenario: Tab 切换

- **GIVEN** EngineHubView 渲染
- **WHEN** 用户点击"枚举"Tab
- **THEN** SHALL 切换至 EngineEnumeratePanel
- **AND** SHALL NOT 重新加载其他 Tab 数据

#### Scenario: 章节选择与 ChapterWrite 同步

- **GIVEN** 用户从 ChapterWrite 章节 5 进入 EngineHubView 枚举 Tab
- **WHEN** 渲染完成
- **THEN** EngineEnumeratePanel SHALL 默认选中章节 5
- **AND** SHALL NOT 强制用户重新选择

## Open Questions

- 候选生成是否需要 LLM 调用（基于快照生成概要）？proposal 未明确，倾向**模板化生成**（基于约束 + 主题库组合），避免 LLM 依赖。列为 Open Question。
- 候选"应用"是直接覆盖章节草稿还是插入"备选大纲"区？proposal 未明确，倾向**覆盖**（用户主动选择）。
- 枚举矩阵是否需要支持"自定义 count"（如下拉 5/10/20）？初版固定 5，列 P2。
- 候选生成耗时较长时（>5s）是否需要"后台任务 + 轮询"模式？初版同步等待（≤3s 目标）。
- 评分算法是否需要可视化权重滑块（用户调整逻辑 40%/惊喜 35%/主题 25%）？初版固定权重，列 P2。
