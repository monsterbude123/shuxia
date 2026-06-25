# Spec — IDE 工作台 AI 透明化升级 (对标 Trae IDE)

> **版本**: 0.2.1
> **状态**: approved
> **创建**: 2026-06-24
> **最后更新**: 2026-06-24
> **关联**: [ui-ux-upgrade-vsc](../04-04-ui-ux-upgrade-vsc/spec.md)（视觉基础层，独立并行）
> **父需求**: 书侠产品 PRD §写作工作台
> **对标参考**: Trae IDE 工作范式（Agent-first + Skill-driven + 透明可控 + 用户主导）
> **v0.2→v0.2.1 变更**: 解决反馈中 16 个问题：Builder 方案明确(前端 DAG)、并发 diff 简化策略、撤销栈、上下文权重机制、锁语义、作者标记、DB 规范化、快捷键表、AI 主动建议(P1)、多 Agent 协作(P2)

---

## 1. 背景与目标

### 1.1 背景

书侠当前工作台的**根本问题不是视觉**，而是**工作范式缺失**。对比 Trae IDE：

| 维度 | Trae IDE | 书侠当前 | 差距 |
|------|----------|---------|------|
| 用户角色 | 主导者——发指令、审结果、随时干预 | 旁观者——点按钮、看输出、被动接受 | **用户无法指挥 AI** |
| AI 角色 | 执行者——被调用、可中断、可纠正 | 黑盒——管线跑完、输出全文、不可逆 | **AI 不可控** |
| 交互模式 | Chat（单步）+ Builder（批量编排）两种模式 | 只有"一键生成"一种模式 | **缺少任务编排** |
| 透明性 | 可看 Prompt、可编辑上下文、可锁定规则 | 只能看结果，不能改过程 | **只读透明** |
| 资源管理 | Skill/Agent/Model/Index/Rule 五维可配置 | 只有题材配置和设置页 | **基础设施缺失** |

这个 Spec 不是"在现有页面上加面板"，而是**从工作范式层面重建人机协作模型**。

### 1.2 核心原则

1. **用户主导、AI 执行、全程透明、可随时干预** — Trae 范式
2. **双模式并存** — Chat 模式（单步操作）+ Builder 模式（批量编排）
3. **Agent 可配置** — 不是"一个 AI 写所有"，而是多个 Agent 各司其职
4. **上下文可控** — 不只是"看 AI 用了什么"，而是能改、能锁、能加权
5. **协作编辑** — 用户和 AI 在同一个编辑器里交替工作，不是"AI 写完用户看"

### 1.3 非目标

- **不修改 LangGraph 管线拓扑**：后端 Agent 编排逻辑不变。Builder 模式 = 前端维护任务 DAG + 循环调用单 Agent Chat 接口。不引入服务端 Task Scheduler。
- **不新增 AI 模型能力**：Skill/Agent 是 UI 层的组织与调度，不改变 LLM 调用底层
- **不做实时多人协作**：单用户工具
- **不做移动端适配**：桌面 Tauri，最低分辨率 1920×1080。1366×768 下自动折叠检查器+任务面板。
- **不替换现有全屏页面**：`CastView`、`GraphView` 等独立页面保留为"全屏模式"，工作台内新增"内嵌模式"
- **v0.2 不做 Agent 间互相调用**：多 Agent 协作（Agent A 调用 Agent B）是 P2 远期目标，v0.2 每个 Agent 独立执行。

---

## 2. 范围定义

### 2.1 P0 — 工作范式（必须，决定是否"差很多意思"）

#### A. 任务面板（Task Panel）—— Chat 模式 + Builder 模式

**对标**：Trae IDE 的 Chat 面板 + Builder/Task 模式

**定位**：工作台的"指挥中心"。位于左下角或底部，始终可见。

**双模式设计**：

```
┌─────────────────────────────────────────┐
│ 📋 任务                         [_][□][×]│
├─────────────────────────────────────────┤
│ [💬 Chat] [📋 Builder]                  │  ← 模式切换
├─────────────────────────────────────────┤
│                                         │
│  Chat 模式：                             │
│  ┌─────────────────────────────────┐    │
│  │ > 给这一段对话加个伏笔，指向第2章   │    │
│  │                                  │    │
│  │ 🔧 chapter-reviewer 执行中...     │    │
│  │    已调用: get_context,            │    │
│  │           write_suggestion        │    │
│  │  ┌─ 建议：在"他推开门"后插入——  │    │
│  │  │  "门轴发出刺耳的吱呀声，像     │    │
│  │  │   某种不祥的预兆…"             │    │
│  │  └────────────────────────────  │    │
│  │  [接受] [拒绝] [追问…]            │    │
│  └─────────────────────────────────┘    │
│  ┌─────────────────────────────────┐    │
│  │ > @chapter-reviewer 检查本章节奏   │    │
│  │ 🔧 执行完成 | 3 个建议   [展开]    │    │
│  └─────────────────────────────────┘    │
│  ┌─ 输入框 ─────────────────────────┐   │
│  │ > _                              │   │
│  └──────────────────────────────────┘   │
│                                         │
│  Builder 模式：                          │
│  ┌─────────────────────────────────┐    │
│  │ 📋 任务编排                       │    │
│  │                                  │    │
│  │ 任务 1: ✅ 检查第1章伏笔    完成   │    │
│  │ 任务 2: 🔧 重写第3章对话    执行中  │    │
│  │ 任务 3: ⏳ 润色第5章描写    等待   │    │
│  │ 任务 4: ⬜ 全文一致性审计   排队   │    │
│  │                                  │    │
│  │ [+ 添加任务] [▶ 全部执行] [⏸ 暂停] │    │
│  └─────────────────────────────────┘    │
└─────────────────────────────────────────┘
```

**Chat 模式**：逐条对话，每次调用一个 Agent/Skill，结果行内展示 diff，可接受/拒绝/追问。

**Builder 模式**：前端维护任务 DAG，循环调用单 Agent Chat 接口。每个任务调用 `task/chat`（与 Chat 模式共用后端），前端负责依赖调度、状态管理和 diff 排队。

**任务依赖模型**：
```typescript
interface BuilderTask {
  id: string
  label: string
  agentId: string
  skillId?: string
  instruction: string
  dependsOn: string[]         // 依赖的前置任务 ID 列表（DAG 边）
  dataFlow?: {                // 数据流：上游任务输出如何注入
    fromTaskId: string
    injectAs: 'context' | 'instruction_suffix'
  }
  status: 'pending' | 'waiting_deps' | 'running' | 'completed' | 'failed' | 'cancelled'
  onFailure: 'stop_all' | 'skip_continue' | 'retry'  // 失败策略
  maxRetries: number          // 默认 1
  result?: TaskResult
}

interface TaskResult {
  diffs: DiffSuggestion[]
  tokenUsage: { prompt: number; completion: number }
  duration: number
  error?: string
}
```

**依赖语义**：
- `dependsOn: []` → 立即执行（无依赖）
- `dependsOn: ["task-1"]` → 等待 task-1 完成后执行
- `onFailure: "stop_all"` → 失败时停止所有后续任务
- `dataFlow` → 将上游任务的输出作为下游任务的额外上下文注入

**简化策略**（v0.2 限定）：
- 不支持条件分支（if task-1 succeeds → A else → B）
- 不支持回滚
- 任务列表可保存为模板（"章节审查套装"）

**后端依赖**（需要后端先改）：
- `POST /api/v1/writing/{novelId}/task/chat` — 单步 Agent 调用（输入: agent+skill+context+instruction，输出: SSE 流式 diff）。Chat 和 Builder 共用此端点，Builder 由前端循环调用。
- `POST /api/v1/writing/{novelId}/task/{taskId}/cancel` — 取消正在执行的任务
- `GET /api/v1/writing/{novelId}/task/{taskId}/status` — 任务状态轮询
- `POST /api/v1/writing/{novelId}/task/templates` — 保存/加载 Builder 任务模板

#### B. Agent Builder（Agent 配置面板）

**对标**：Trae IDE 的 Agent 定义

**定位**：Agent 是可配置的 AI 角色实体，不是硬编码的管线节点。每个 Agent = Persona + Skills + Tools + Rules + Context Scope。

```
Agent 定义模型：
┌────────────────────────────────────────────┐
│ Agent: chapter-reviewer                     │
│ ┌──────────────────────────────────────────┐│
│ │ Persona:                                 ││
│ │ 你是一位资深的网文编辑，擅长节奏把控……     ││
│ ├──────────────────────────────────────────┤│
│ │ Skills:                                  ││
│ │ [x] 伏笔检查  [x] 节奏分析  [ ] 对话润色  ││
│ │ [ ] 武力值校验 [x] 情感线追踪              ││
│ ├──────────────────────────────────────────┤│
│ │ Tools:                                   ││
│ │ [x] get_chapter_context                  ││
│ │ [x] search_foreshadows                   ││
│ │ [x] write_diff_suggestion                ││
│ │ [ ] generate_full_rewrite                ││
│ ├──────────────────────────────────────────┤│
│ │ Rules:                                   ││
│ │ [x] global-rules (题材约束)               ││
│ │ [x] project-rules (本书规则)              ││
│ │ [ ] inline-rules (临时注入)               ││
│ ├──────────────────────────────────────────┤│
│ │ Context Scope:                           ││
│ │ 关联范围: [当前章节] [+前1章] [+后大纲]   ││
│ │ 角色过滤: [x] 本章出场角色  [ ] 全部角色   ││
│ │ 伏笔范围: [x] 未回收  [x] 本章触发  [ ] 全部││
│ │ Max tokens: [8000]                       ││
│ ├──────────────────────────────────────────┤│
│ │ Model: [deepseek-v3 ▾]                   ││
│ └──────────────────────────────────────────┘│
│ [保存 Agent] [测试运行] [复制 Agent]         │
└────────────────────────────────────────────┘
```

**Agent 类型**：

| 系统预设 Agent | 对应 Skill | 用途 |
|---------------|-----------|------|
| `chapter-reviewer` | 伏笔检查 + 节奏分析 + 情感追踪 | 章节审查 |
| `dialogue-polisher` | 对话润色 + 口吻一致 + 信息密度 | 对话打磨 |
| `plot-designer` | 大纲生成 + 冲突设计 + 节奏规划 | 剧情设计 |
| `world-builder` | 设定一致性 + 术语校验 + 规则推导 | 世界观构建 |
| `style-cop` | 文风检查 + 用词规范 + 亚文化梗校验 | 风格审查 |

用户可基于预设 Agent 修改参数创建自定义 Agent，也可从零新建。

**后端依赖**：
- `CRUD /api/v1/settings/agents` — Agent 定义存储
- `POST /api/v1/settings/agents/{id}/test` — Agent 测试运行

#### C. 主区域多视图 + 多标签

**对标**：Trae IDE 的编辑器区域（多标签 + 分屏）

**问题**：当前中间区是单标签 `<router-view>`，关系图和角色表必须跳转到独立全屏页面。用户无法同时看章节内容 + 角色关系图 + 角色属性表。

**方案**：主区域支持 3 种视图模式 + 多标签：

```
主区域布局：
┌────────────────────────────────────────────┐
│ [第3章.md ×] [角色关系图 ×] [凌霄·角色卡 ×] │  ← 多标签
├────────────────────────────────────────────┤
│                                            │
│  当前标签页内容                              │
│                                            │
│  (编辑器 / 关系图 / 数据表 / 管线图)         │
│                                            │
├────────────────────────────────────────────┤
│ 标签类型: [📝 编辑] [🔗 关系图] [📊 数据表]  │  ← 视图切换
│           [🔧 管线]                         │
└────────────────────────────────────────────┘
```

**标签类型**：
- **编辑视图**：Markdown 编辑器（当前 ChapterWrite.vue 升级版），支持 `@agent` 和 `/skill` 行内召唤
- **关系图视图**：全尺寸 ECharts 力导向图（复用 CastView），可并排对照编辑视图
- **数据表视图**：全尺寸 `<n-data-table>`（角色/伏笔/设定），支持排序/筛选/内联编辑
- **管线视图**：LangGraph Superviser 节点图，实时运行状态

**交互**：
- 侧边栏双击文件 → 新标签打开
- 标签右键菜单：关闭/关闭其他/关闭右侧/分屏（左右/上下）
- 标签可拖拽排序
- 分屏时两边的标签独立管理

**涉及文件**：
- `src/layouts/WorkbenchLayout.vue` — 主区域改为多标签容器
- `src/components/workbench/TabBar.vue` — **新增** 标签栏
- `src/components/workbench/SplitPane.vue` — **新增** 分屏容器
- `src/views/writing/ChapterWrite.vue` — 升级为编辑视图（支持 @agent / /skill）

#### D. 行内 AI 协作编辑

**对标**：Trae IDE 的 Inline Edit + Diff 接受/拒绝

**工作流**：

```
1. 用户选中段落
2. 触发 AI 操作（Chat 面板发送指令 / 右键菜单选择 Agent / 行内 @agent 召唤）
3. AI 返回 diff 建议（绿色=新增，红色=删除，黄色=修改）
4. 用户逐条审核：接受 / 拒绝 / 追问修改
5. 全部接受后，diff 合入正文
6. 编辑标记 author: 'user' | {agent: 'chapter-reviewer', skill: 'foreshadow-check'}

编辑器示意：
┌──────────────────────────────────────────┐
│ 他推开那扇沉重的木门，走了进去。            │
│ ┌─ 🤖 chapter-reviewer 建议 ─────────┐   │
│ │ + 门轴发出刺耳的吱呀声，             │   │
│ │   像某种不祥的预兆，在空旷的        │   │
│ │   大厅里回荡。                     │   │
│ │ - 走了进去。                       │   │
│ │ + 他顿了顿，才迈步跨过门槛。        │   │
│ │ [接受] [拒绝] [修改建议…]          │   │
│ └────────────────────────────────────┘   │
│ 走廊尽头，一盏孤灯摇曳不定。              │
└──────────────────────────────────────────┘
```

**@agent 召唤语法**（文档内直接召唤 AI）：

```
在编辑器中输入：
@chapter-reviewer 检查这段的节奏
@dialogue-polisher 把这段对话改成叶辰的口吻
/style-check 检查有没有违禁词
```

**并发 diff 简化策略（v0.2 限定）**：
- **同一时刻只允许 1 个未决 diff**：新的 AI 调用在前一个 diff 未被处理（接受/拒绝）前进入队列等待
- **手动编辑使 diff 失效**：用户在 AI diff 挂起期间修改了同一段落 → diff 标记为 "内容已变更，建议已过期"
- **不再 rebase**：不自动合并 diff 到新文本，用户需重新召唤 AI
- Builder 模式多个任务完成后，diff 按任务完成顺序逐个呈现（不并发展示）

**撤销栈策略**：
- AI diff 接受 = 1 次编辑操作，进入撤销栈
- `Ctrl+Z` 撤销最近一次操作（不分 AI 还是人工），撤销到 diff 接受前的状态
- 接受 diff 后撤销栈不清空，后续编辑继续追加
- v0.2 不实现"撤销已接受多步前的 AI 编辑"（标准 Undo 行为已足够）

**段落作者标记**：
```
每个段落的 metadata：
{
  author: 'user' | { agent: string, skill?: string },
  timestamp: ISO8601,
  revision: number  // 该段落的编辑次数
}
编辑器可选开启"作者着色"模式：
- 用户写的段落 = 默认颜色
- AI 写的段落 = 浅蓝色左边框
- AI 修改过的段落 = 浅黄色左边框
```

**后端依赖**：
- `POST /api/v1/writing/{novelId}/chapter/{n}/inline-edit` — 行内编辑请求（输入: 选中文本 + 指令 + agent/skill，输出: diff）
- 需要与 Chat 模式的 `task/chat` 端点共用底层逻辑

#### E. AI 上下文可控面板

**问题**：v0.1 的 AI 上下文面板是**只读**的——只能看 Prompt，不能改。

**升级**：右侧面板（360px）升级为"上下文检查器"（Inspector），不仅展示，还能干预：

```
右侧 Inspector (360px)：
┌─────────────────────────────────┐
│ 🔍 上下文检查器                  │
├─────────────────────────────────┤
│ ▼ 角色上下文          [锁定] [✎] │
│  ├ 🔒 凌霄·主角     权重: 1.0   │  ← 锁定=AI不能改这个角色的信息
│  ├ 🔓 魔尊·反派     权重: 0.8   │  ← 可调权重滑块
│  └ 🔓 灵儿·配角     权重: 0.5   │
│                                 │
│ ▼ 伏笔上下文          [锁定全部] │
│  ├ #12 神秘玉佩 → 本章触发       │
│  └ #7  灭门真相 → 强制忽略  [✕]  │  ← 可移除不想要的伏笔
│                                 │
│ ▼ 世界观规则                     │
│  ├ 灵力体系·等级压制  [✎ 编辑]   │  ← 可临时修改规则措辞
│  └ [+ 临时注入规则]              │  ← 可加临时约束
│                                 │
│ ▼ 参考资料 (向量检索)  [刷新]     │
│  ├ 世界观设定集.md  (0.87) [✕]   │
│  ├ 前章摘要.md      (0.72)      │
│  └ [+ 手动添加文档]              │
│                                 │
│ ▼ 完整 Prompt          [复制]    │
│  ┌─────────────────────────┐    │
│  │ (实时显示当前上下文拼接   │    │
│  │  后的完整 Prompt)        │    │
│  └─────────────────────────┘    │
│                                 │
│ [▶ 以当前上下文重新生成]          │
│ [💾 保存为上下文快照]            │
└─────────────────────────────────┘
```

**可干预操作**：
- **锁定/解锁**：锁定某项上下文 = 该条信息在 prompt 中标记 `[LOCKED]` 前缀，指示 AI "不可修改此条信息的描述或属性"。具体含义：锁定角色 → AI 生成内容中该角色的设定不可变更，避免 OOC；锁定伏笔 → AI 不可建议删除或改写该伏笔；锁定规则 → 规则强制生效，不可被其他上下文覆盖。
- **权重调节**：调整某项上下文在 prompt 中的**物理实现**——高权重(0.8-1.0)→ 放在 prompt 最前面 + 加前缀"以下信息至关重要，务必严格遵守"；中权重(0.3-0.7)→ 放在 prompt 中部；低权重(0.0-0.3)→ 放在 prompt 末尾作为"参考"。权重滑块 0.0~1.0，每 0.1 为一个档位。
- **移除**：临时移除某项上下文（如不想让 AI 参考某条伏笔），不影响数据库中的实际数据
- **临时注入**：手动添加一段临时指令或规则，仅本次生效
- **编辑**：直接修改上下文中的规则措辞（修改的是 prompt 中注入的副本，不影响原始规则）
- **快照**：保存当前上下文配置为快照，下次可一键恢复

**后端依赖**：
- `PUT /api/v1/writing/{novelId}/chapter/{n}/context` — 更新章节上下文配置（锁定/权重/注入）
- `POST /api/v1/writing/{novelId}/chapter/{n}/context/snapshot` — 保存上下文快照
- `GET /api/v1/writing/{novelId}/context/snapshots` — 获取快照列表

---

### 2.2 P0.5 — 展示层基础（从旧 P0 降级，依赖 P0 完成后才有意义）

#### F. 归档式文件树（升级版）

**问题**：v0.1 的"维度切换"只是同一份数据按不同视角显示，不是真正的归档。

**升级**：
- **嵌套文件夹**：文件夹里可以再建文件夹（无限嵌套），用户自由组织
- **多标签归属**：一份文档可以同时标记为"角色"+"第一卷"+"主线"
- **拖拽改归属**：拖拽文件到文件夹 → 更新真实归属关系（调用 API 持久化）
- **文件夹类型**：普通文件夹 / 阶段文件夹（含阶段状态流转） / 智能文件夹（按标签自动聚合）
- **版本快照**：文件右键 → 查看历史版本 → 恢复

#### G. 主区域视图系统（图/表/管线在主场）

**问题**：v0.1 把关系图塞进 360px 右侧面板——完全不可行。力导向图至少需要 600px。

**方案**（在 P0-C 中已定义主区域多视图，此处细化各视图规格）：

| 视图 | 位置 | 最小尺寸 | 说明 |
|------|------|---------|------|
| 编辑视图 | 主区域标签 | 400px | Markdown 编辑器 + @agent / /skill |
| 关系图视图 | 主区域标签 | 600px | ECharts 全尺寸力导向图 |
| 数据表视图 | 主区域标签 | 500px | n-data-table + 筛选/排序/内联编辑 |
| 管线视图 | 主区域标签 | 500px | LangGraph 节点图 + 运行状态 |
| 上下文检查器 | 右侧面板 | 360px | P0-E 定义的可控上下文面板 |

---

### 2.3 P1 — 基础设施（P0 完成后的下一批）

#### H. Skill 重定义（从提示词模板 → 可执行工作流）

**问题**：v0.1 的 Skill = 提示词模板 + 简单变量。这比 Trae Skill 差了三个层级。

**升级**：Skill = 提示词 + 工具链 + 上下文选择器 + 输出后处理 + 触发条件。

```typescript
interface Skill {
  id: string
  name: string
  description: string
  category: 'writing' | 'review' | 'worldbuilding' | 'style' | 'custom'
  
  // 提示词模板（支持 {{variable}} 和 @context 引用）
  promptTemplate: string
  
  // 变量定义（升级版）
  variables: SkillVariable[]
  
  // 工具链：Skill 执行时需要依次调用的工具
  toolChain: ToolStep[]
  
  // 上下文选择器：决定哪些数据进入 AI 上下文
  contextSelector: ContextSelector
  
  // 输出后处理：AI 输出后执行的处理逻辑
  postProcess: PostProcessConfig
  
  // 触发条件：什么场景下这个 Skill 可用
  triggerConditions: TriggerCondition[]
  
  enabled: boolean
  isSystem: boolean
}

interface SkillVariable {
  name: string
  label: string
  type: 'string' | 'select' | 'number' | 'boolean' 
       | 'context_selector'    // 选择哪些设定文档进上下文
       | 'character_selector'  // 选择哪些角色
       | 'chapter_range'       // 章节范围 (1-5, 7, 9-12)
       | 'style_ref'           // 引用亚文化风格
       | 'tool_chain'          // 绑定的工具序列
  options?: string[]
  defaultValue: any
  required: boolean
}

interface ContextSelector {
  characters: 'all' | 'in_chapter' | 'manual' | 'none'
  characterIds?: string[]
  foreshadows: 'all' | 'unresolved' | 'triggered_in_chapter' | 'manual' | 'none'
  foreshadowIds?: string[]
  worldRules: 'all' | 'genre_pack' | 'manual' | 'none'
  ruleIds?: string[]
  vectorReferences: { enabled: boolean; maxCount: number; threshold: number }
  chapters: 'current' | 'current_and_prev' | 'current_and_next' | 'all' | 'manual'
  chapterNums?: number[]
  maxContextTokens: number
}

interface ToolStep {
  tool: string           // 工具名称，如 'get_chapter_context'
  args: Record<string, any>
  condition?: string     // 执行条件表达式
}

interface PostProcessConfig {
  format: 'diff' | 'inline' | 'append' | 'replace'
  validateAgainst?: string  // 验证规则 ID
  autoApply?: boolean       // 是否自动应用（false = 必须人工审核）
}

interface TriggerCondition {
  type: 'context' | 'selection' | 'keyword' | 'schedule'
  value: string
}
```

**后端依赖**：
- `CRUD /api/v1/settings/skills` — Skill 存储（DDL 需要新建 `skills` 表）
- `POST /api/v1/settings/skills/{id}/preview` — 预览渲染后的 Prompt + 上下文

#### I. 亚文化库（独立资源域）

**对标**：Trae IDE 没有直接对标，但这是书侠的核心差异化——网文创作必须有"圈层知识库"。

**定义**：亚文化库是创作资源的集合，可被 Skill、Agent、Prompt 引用。

| 资源类型 | 内容示例 | 引用方式 |
|---------|---------|---------|
| **术语库** | 修真境界（练气→筑基→金丹→元婴→化神）、机甲型号、魔法体系 | `@terminology:修真境界` |
| **梗库** | "莫欺少年穷""三十年河东""恐怖如斯" | `@meme:打脸流` |
| **风格库** | 白描/华丽/口语化/古风/翻译腔 | `@style:白描` |
| **参考作品集** | 关联作品的风格、设定、桥段分析 | `@ref:斗破苍穹` |
| **圈层偏好** | 读者预期、爽点模式、避雷指南 | `@preference:男频玄幻` |

**数据模型**：
```sql
CREATE TABLE subculture_library (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,           -- terminology|meme|style|reference|preference
    name TEXT NOT NULL,
    content TEXT NOT NULL,        -- JSON: {entries: [{key, value, tags, examples}]}
    tags TEXT DEFAULT '[]',       -- JSON array of tag strings
    source_package_id TEXT,       -- 来源亚文化包（可为空）
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (source_package_id) REFERENCES packages(id)
);
```

**功能**：
- 从亚文化包自动提取术语/梗/风格
- 手动增删改条目
- 在 Skill 变量中按 `@terminology:修真境界` 引用
- 在 AI 上下文中自动注入（当章节匹配到相关 tags 时）

**后端依赖**：
- `CRUD /api/v1/subculture-library` — 亚文化库管理
- `POST /api/v1/subculture-library/extract` — 从亚文化包自动提取

#### J. 模型路由

不同任务自动选择不同模型：

| 任务类型 | 推荐模型 | 理由 |
|---------|---------|------|
| 长篇写作 | deepseek-v3 / gpt-4 | 长上下文 + 创作质量 |
| 润色/修改 | claude-3.5-sonnet | 精细指令遵循 |
| 审查/检查 | gpt-4o-mini / deepseek-chat | 快速 + 低成本 |
| Embedding 向量化 | text-embedding-3-small / bge-m3 | 专有模型 |
| 大纲/规划 | claude-3.5-sonnet | 结构化输出 |

每个 Agent 可绑定默认模型，也可在 Agent Builder 中覆盖。

#### K. 索引健康面板

| 指标 | 说明 |
|------|------|
| 索引覆盖率 | 已索引文档数 / 总文档数 × 100% |
| 未索引文档列表 | 列出所有未入库的文档，支持批量索引 |
| 过期索引 | 文档已修改但索引未更新，标记"需重建" |
| 增量重建 | 仅重建变更文档的索引 |
| 向量检索测试 | 输入 query 文本，返回 top-K 结果 + 相似度分数（调试用） |

#### N. AI 主动建议

**对标**：Trae IDE 中 AI 不等用户问，主动检测问题并提示。

**触发条件**：

| 检测项 | 触发时机 | 提示内容 |
|--------|---------|---------|
| 伏笔未回收 | 切换到已标记"伏笔触发"的章节 | "本章触发伏笔 #12'神秘玉佩'，但 #7'灭门真相'已超过 10 章未回收" |
| 角色长期未出场 | 连续 5+ 章未出现 | "角色'叶辰'已连续 6 章未出场，建议在本章或下章安排回归" |
| 世界观违反 | 编辑器内容匹配到违禁模式 | "检测到'元婴压制金丹'——与本书规则'元婴期不可对低境界者出手'冲突" |
| 上下文空洞 | 打开无上下文的空白章节 | "本章默认上下文为空。建议：1)关联角色 2)引用前章摘要 3)加载世界观规则" |
| 词频异常 | 全文统计 | "'冷笑'在本章出现 15 次，全文已出现 87 次，建议替换" |

**展示位置**：BottomBar 右侧通知区，为一条可点击的黄色/红色提示条。
```
BottomBar (28px):
● main | 字数:3.2万 | ⚠ 伏笔#7已10章未回收 | ⚠ '冷笑'×87 | ⚡
```

点击 → 跳转到对应位置（伏笔详情/角色卡/违禁段落/统计面板）。

**后端依赖**：
- `GET /api/v1/writing/{novelId}/suggestions` — 获取当前小说的主动建议列表
- 检测逻辑在后端定时任务中执行（每 5 分钟或文档保存时触发）

---

### 2.4 P2 — 深化（远期）

#### L. 规则分层

| 层级 | 范围 | 示例 | 优先级 |
|------|------|------|--------|
| Global | 全局默认 | 禁止涉黄涉政 | 最高（不可覆盖） |
| Project | 当前小说 | 战力天花板=元婴期 | 高 |
| File-scoped | 当前文档 | 本章禁用"恐怖如斯" | 中 |
| Inline | 选中段落 | 这段用白描风格 | 低（最高优先，临时） |

冲突解决：高优先级覆盖低优先级，Inline 覆盖 File，但 Global 不可被任何层级覆盖。

#### M. 管线深度可视（升级版）

在 P0-C 的管线视图基础上增强：
- 节点点击 → 查看该 Agent 的输入/输出、耗时、Token 消耗
- Checkpoint 历史 → 可回滚到任意 checkpoint 重新执行
- SSE 流式输出 → 实时展示 Agent 的思考过程
- 错误节点 → 红色标记 + 错误详情 + 重试按钮

#### O. 多 Agent 协作（远期）

**对标**：Trae IDE 多 Agent 之间互相调用。

**v0.2 不做**，但 v0.3+ 的规划方向：

```typescript
// 未来模型：Agent A 可以调用 Agent B 作为子任务
interface AgentCallAgent {
  caller: Agent          // 调用方
  callee: Agent          // 被调用方
  trigger: 'manual' | 'condition' | 'always'  // 触发方式
  condition?: string     // 条件表达式，如 "result.confidence < 0.7"
  timeout: number        // 子任务超时
}
```

**典型场景**：
- `plot-designer` 生成大纲后自动调用 `world-builder` 校验世界观一致性
- `chapter-reviewer` 发现对话质量低时自动调用 `dialogue-polisher`
- `style-cop` 发现违禁词后自动调用 `chapter-reviewer` 建议替换

v0.2 通过 Builder 任务依赖（TaskDependency）间接实现跨 Agent 编排，但不支持 Agent 自动互相调用。

---

## 3. Trae IDE 对标矩阵（完整版）

| Trae IDE 功能 | 书侠对标 | 优先级 | v0.1 状态 | v0.2 状态 |
|--------------|---------|--------|----------|----------|
| **Chat 面板** | 任务面板·Chat 模式 (A) | P0 | ❌ | ✅ |
| **Builder/Task 模式** | 任务面板·Builder 模式 (A) | P0 | ❌ | ✅ |
| **Agent Builder** | Agent Builder (B) | P0 | ❌ | ✅ |
| **多标签编辑** | 主区域多标签 (C) | P0 | ❌ | ✅ |
| **Inline Edit + Diff** | 行内 AI 协作 (D) | P0 | ❌ | ✅ |
| **Context Inspector** | AI 上下文可控面板 (E) | P0 | ❌（只读） | ✅（可控） |
| **Explorer / File Tree** | 归档式文件树 (F) | P0.5 | ✅（弱） | ✅（升级） |
| **Split View** | 分屏 (C) | P0.5 | ❌ | ✅ |
| **@-mention 召唤** | @agent / /skill (D) | P0 | ❌ | ✅ |
| **Skill 面板** | Skill 管理 (H) | P1 | ❌（弱） | ✅（升级） |
| **Model 选择器** | 模型路由 (J) + TopBar | P1 | ✅（弱） | ✅（升级） |
| **Index 状态** | 索引健康面板 (K) | P1 | ❌ | ✅ |
| **Rule 配置** | 规则分层 (L) | P2 | ❌（弱） | ✅ |
| **Agent 状态/管线可视** | 管线深度可视 (M) | P2 | ❌ | ✅（升级） |
| **Context Picker** | 上下文可控面板 (E) + "选中文本→添加上下文" | P0 | ❌ | ✅ |
| **Tool Use 可视** | 任务面板 (A) + 管线视图 (M) | P0/P2 | ❌ | ✅ |
| **Search (Ctrl+K)** | Command Palette | 已有 | ✅ | ✅ |
| **Extensions** | Skill 导入/导出 (H) | P1 | ❌ | ✅ |
| **Terminal/Output** | BottomBar + 管线日志 | P1 | ✅（弱） | ✅ |
| **AI 主动建议** | BottomBar 通知 (N) | P1 | ❌ | ✅ |
| **多 Agent 协作** | Builder DAG (v0.2) / Agent 间调用 (v0.3+) | P2 | ❌ | 🔶 v0.3 |
| **快捷键体系** | §6.5 完整快捷键表 | P0 | ❌ | ✅ |

---

## 4. 数据模型（后端需先建）

### 4.1 新增表：`task_history`

```sql
-- backend/infrastructure/persistence/writing.sql 新增
CREATE TABLE IF NOT EXISTS task_history (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    mode TEXT NOT NULL CHECK(mode IN ('chat', 'batch')),
    agent_id TEXT,
    skill_id TEXT,
    instruction TEXT NOT NULL,
    context_snapshot JSON,            -- 执行时的上下文快照
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','running','completed','failed','cancelled')),
    result JSON,                     -- {diffs: [], suggestions: [], errors: []}
    token_usage JSON,                -- {prompt_tokens, completion_tokens, total_tokens}
    started_at TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id)
);
```

### 4.2 新增表：`agents`

```sql
CREATE TABLE IF NOT EXISTS agents (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    persona TEXT NOT NULL,
    context_config JSON NOT NULL,      -- ContextSelector 配置（JSON 用于复杂嵌套结构）
    default_model TEXT DEFAULT 'deepseek-v3',
    is_system INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- 关联表：Agent 与 Skill 多对多
CREATE TABLE IF NOT EXISTS agent_skills (
    agent_id TEXT NOT NULL,
    skill_id TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0,      -- 执行顺序
    PRIMARY KEY (agent_id, skill_id),
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
);

-- 关联表：Agent 与 Tool 多对多
CREATE TABLE IF NOT EXISTS agent_tools (
    agent_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,           -- 工具名称（与 Tools 模块注册名一致）
    PRIMARY KEY (agent_id, tool_name),
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE
);

-- 关联表：Agent 与 Rule 多对多
CREATE TABLE IF NOT EXISTS agent_rules (
    agent_id TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    PRIMARY KEY (agent_id, rule_id),
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE,
    FOREIGN KEY (rule_id) REFERENCES rules(id) ON DELETE CASCADE
);
```

### 4.3 新增表：`skills`（升级版）

```sql
CREATE TABLE IF NOT EXISTS skills (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    category TEXT NOT NULL DEFAULT 'custom',  -- writing|review|worldbuilding|style|custom
    prompt_template TEXT NOT NULL,
    variables JSON DEFAULT '[]',              -- SkillVariable[]
    tool_chain JSON DEFAULT '[]',             -- ToolStep[]
    context_selector JSON NOT NULL,           -- ContextSelector
    post_process JSON DEFAULT '{}',           -- PostProcessConfig
    trigger_conditions JSON DEFAULT '[]',     -- TriggerCondition[]
    enabled INTEGER DEFAULT 1,
    is_system INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

### 4.4 新增表：`context_snapshots`

```sql
CREATE TABLE IF NOT EXISTS context_snapshots (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    chapter_num INTEGER,
    label TEXT NOT NULL,
    context_config JSON NOT NULL,      -- 完整的上下文配置（锁定/权重/注入）
    prompt_preview TEXT,               -- 当时生成的完整 Prompt
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id)
);
```

### 4.5 新增表：`subculture_library`

```sql
CREATE TABLE IF NOT EXISTS subculture_library (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL CHECK(type IN ('terminology','meme','style','reference','preference')),
    name TEXT NOT NULL,
    content JSON NOT NULL,              -- {entries: [{key, value, tags, examples}]}
    tags JSON DEFAULT '[]',
    source_package_id TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (source_package_id) REFERENCES packages(id)
);
```

### 4.6 新增表：`rules`（规则分层）

```sql
CREATE TABLE IF NOT EXISTS rules (
    id TEXT PRIMARY KEY,
    scope TEXT NOT NULL CHECK(scope IN ('global','project','file','inline')),
    novel_id TEXT,                      -- NULL for global scope
    file_path TEXT,                     -- file-scoped
    priority INTEGER NOT NULL DEFAULT 100,  -- 越低越优先
    label TEXT NOT NULL,
    content TEXT NOT NULL,
    enabled INTEGER DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (novel_id) REFERENCES novels(id)
);
```

### 4.7 新增表：`task_templates`（Builder 任务模板）

```sql
CREATE TABLE IF NOT EXISTS task_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    tasks_json JSON NOT NULL,            -- BuilderTask[]
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

---

## 5. 后端改造优先级（必须先做）

### 5.1 Phase 0 — 基础数据表 + API（后端先改）

| 序号 | 任务 | 文件 | 说明 |
|------|------|------|------|
| BE-01 | 建表 `task_history` | `backend/infrastructure/persistence/writing.sql` | 任务历史 |
| BE-02 | 建表 `agents` | 同上 | Agent 定义 |
| BE-03 | 建表 `agent_skills` `agent_tools` `agent_rules` | 同上 | Agent 关联表（规范化） |
| BE-04 | 建表 `skills` (v2) | 同上 | Skill 升级版 |
| BE-05 | 建表 `context_snapshots` | 同上 | 上下文快照 |
| BE-06 | 建表 `subculture_library` | `backend/infrastructure/persistence/subculture.sql` | 亚文化库 |
| BE-07 | 建表 `rules` | `backend/infrastructure/persistence/writing.sql` | 规则分层 |
| BE-08 | 建表 `task_templates` | 同上 | Builder 任务模板 |
| BE-09 | 实现 `POST /api/v1/writing/{novelId}/task/chat` | `backend/interfaces/api/v1/writing.py` | Chat 模式（Chat + Builder 共用） |
| BE-10 | 实现 `POST /api/v1/writing/{novelId}/task/{taskId}/cancel` | 同上 | 取消任务 |
| BE-11 | 实现 `GET /api/v1/writing/{novelId}/task/{taskId}/status` | 同上 | 任务状态轮询 |
| BE-12 | 实现 `CRUD /api/v1/settings/agents` | 新路由 `backend/interfaces/api/v1/agents.py` | Agent 管理 |
| BE-13 | 实现 `CRUD /api/v1/settings/skills` (v2) | 新路由 `backend/interfaces/api/v1/skills.py` | Skill 管理 |
| BE-14 | 实现 `CRUD /api/v1/settings/rules` | 新路由 `backend/interfaces/api/v1/rules.py` | 规则管理 |
| BE-15 | 实现 `POST /api/v1/writing/{novelId}/task/templates` | `writing.py` | Builder 任务模板 CRUD |
| BE-15 | 实现 `POST /api/v1/writing/{novelId}/task/templates` | `writing.py` | Builder 任务模板 CRUD |

### 5.2 Phase 1 — 上下文 + 亚文化（后端）

| 序号 | 任务 | 文件 | 说明 |
|------|------|------|------|
| BE-16 | 实现 `PUT /api/v1/writing/{novelId}/chapter/{n}/context` | `writing.py` | 更新上下文配置 |
| BE-17 | 实现 `POST/GET context/snapshots` | `writing.py` | 上下文快照 |
| BE-18 | 实现 `CRUD /api/v1/subculture-library` | `interfaces/api/v1/subculture.py` | 亚文化库 |
| BE-19 | 实现 `POST /api/v1/subculture-library/extract` | 同上 | 自动提取 |
| BE-20 | 实现 `GET /api/v1/settings/index/status` | `settings.py` | 索引状态 |
| BE-21 | 实现 `GET /api/v1/writing/{novelId}/suggestions` | `writing.py` | AI 主动建议 |

---

## 6. 界面布局（完整目标态）

```
┌──────────────────────────────────────────────────────────────────────────┐
│ TopBar (36px): ⊞ 书侠 | SOLO ▾ | 写作/SOLO/第3章 | [deepseek-v3 ▾] [📊92%] ⚙ │
├────┬────────────────────────────────────────────┬────────────────────────┤
│ A  │  Sidebar (220px)                            │  Main Area             │
│ c  │  ┌────────────────────────────────────┐     │  (flex-1, 多标签)       │
│ t  │  │ 📁 文件归档       [+] 新建  [🔍]    │     │  ┌──────────────────┐  │
│ i  │  ├────────────────────────────────────┤     │  │ 第3章.md × │ 🔗 × │  │
│ v  │  │ ▼ 📂 构思阶段           (3)        │     │  ├──────────────────┤  │
│ b  │  │  ├ 📂 世界观设定                  │     │  │                   │  │
│ a  │  │  │  ├ 📄 灵力体系.md              │     │  │  (编辑器/关系图/   │  │
│ r  │  │  │  └ 📄 宗门制度.md              │     │  │   数据表/管线)     │  │
│    │  │  ├ 📂 角色设定                    │     │  │                   │  │
│ (  │  │  │  ├ 👤 凌霄  🏷角色 🏷主线       │     │  │                   │  │
│ 4  │  │  │  └ 👤 叶辰  🏷角色             │     │  │                   │  │
│ 8  │  │  └ 📄 剧情大纲.md  🏷主线         │     │  │                   │  │
│ p  │  │                                   │     │  │                   │  │
│ x  │  │ ▼ 📂 大纲阶段           (5)       │     │  │                   │  │
│ )  │  │  ├ 📄 第1章·开篇  ○ drafting      │     │  │                   │  │
│    │  │  ├ 📄 第2章·冲突  ● completed     │     │  └──────────────────┘  │
│    │  │  └ ...                            │     │                        │
│    │  │                                   │     │  [📝编辑][🔗关系图]    │
│    │  │ ▼ 📂 修订阶段           (2)       │     │  [📊数据表][🔧管线]    │
│    │  │ ▼ 📂 亚文化库                    │     │                        │
│    │  │  ├ 🏷 修真术语                    │     │                        │
│    │  │  ├ 😂 网文梗                      │     │                        │
│    │  │  └ 📖 参考作品                    │     │                        │
│    │  └────────────────────────────────────┘     │                        │
│    │                                             │                        │
├────┴─────────────────────────────────────────────┴────────────────────────┤
│ ┌────────────────────────────┐ ┌────────────────────────────────────────┐ │
│ │ 📋 任务                     │ │ BottomBar (28px)                       │ │
│ │ [💬 Chat] [📋 Builder]     │ │ ● main | 字数: 3.2万 | 第3章.md | ⚡   │ │
│ │ > @chapter-reviewer 检查.. │ │                                        │ │
│ └────────────────────────────┘ └────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────┘
```

**关键变化 vs v0.1**：
- 右侧 360px 不再是"万能塞"，改为**上下文检查器**（只做检查和干预）
- 关系图/数据表/管线 → 搬到**主区域多标签**（有足够空间）
- 左下角新增**任务面板**（Chat + Builder 双模式）
- 文件树支持**嵌套文件夹 + 多标签归属**

---

## 6.5 键盘快捷键

| 快捷键 | 作用 | 对标 Trae |
|--------|------|----------|
| `Ctrl+K` | Command Palette | ✅ |
| `Ctrl+J` | 切换上下文检查器（右侧面板） | Toggle Sidebar |
| `Ctrl+\`` | 切换任务面板（底部） | Toggle Terminal |
| `Ctrl+Enter` | 发送 Chat 消息 | Send Message |
| `Ctrl+N` | 新建文件 | New File |
| `Ctrl+S` | 保存当前文件 | Save |
| `Ctrl+W` | 关闭当前标签页 | Close Tab |
| `Ctrl+Shift+T` | 恢复上次关闭的标签 | Reopen Tab |
| `Ctrl+1/2/3/4` | 切换视图：编辑/关系图/数据表/管线 | — |
| `Ctrl+Shift+E` | 聚焦文件树 | Focus Explorer |
| `Ctrl+Shift+A` | 聚焦 Agent Builder | — |
| `Ctrl+Shift+K` | 聚焦 Skill 面板 | — |
| `Alt+↑/↓` | 在 diff 建议间跳转 | — |
| `Alt+Enter` | 接受当前 diff | Accept Suggestion |
| `Alt+Backspace` | 拒绝当前 diff | Reject Suggestion |
| `Ctrl+/` | 行内 `/skill` 补全触发 | Slash Command |
| `Ctrl+Shift+F` | 全文搜索 | Search |
| `F2` | 重命名文件/文件夹 | Rename |
| `Ctrl+Shift+D` | 分屏（左右） | Split Editor |

---

## 7. 验收标准

### 7.1 P0 — 工作范式

- [ ] **AC-P0-01** 任务面板存在 Chat 模式和 Builder 模式，可切换
- [ ] **AC-P0-02** Chat 模式下，输入指令 → 调用 Agent/Skill → 返回 diff 建议 → 可接受/拒绝/追问
- [ ] **AC-P0-03** Builder 模式下，可创建多步骤任务列表，支持拖拽排序、暂停、单独重试
- [ ] **AC-P0-04** Agent Builder 可创建/编辑 Agent，配置 Persona + Skills + Tools + Rules + Context Scope
- [ ] **AC-P0-05** 主区域支持多标签（同时打开 ≥2 个文档/视图）
- [ ] **AC-P0-06** 主区域支持视图切换：编辑/关系图/数据表/管线
- [ ] **AC-P0-07** 编辑器中 @agent 或 /skill 可召唤 AI，返回行内 diff
- [ ] **AC-P0-08** AI 上下文面板可锁定/解锁项、调节权重、移除项、临时注入规则
- [ ] **AC-P0-09** AI 上下文面板可保存/恢复快照
- [ ] **AC-P0-10** 选中段落 → 右键菜单 → 可召唤指定 Agent/Skill

### 7.2 P0.5 — 展示层

- [ ] **AC-P0.5-01** 文件树支持嵌套文件夹（≥2 层），支持拖拽文件到文件夹
- [ ] **AC-P0.5-02** 文件支持多标签归属（如同时标记"角色"+"第一卷"），按标签筛选
- [ ] **AC-P0.5-03** 关系图视图在主区域全尺寸渲染（≥600px），节点可点击查看详情

### 7.3 P1 — 基础设施

- [ ] **AC-P1-01** Skill 定义支持 toolChain、contextSelector、postProcess、triggerConditions
- [ ] **AC-P1-02** 亚文化库存在独立页面，支持术语/梗/风格/参考作品的 CRUD
- [ ] **AC-P1-03** Agent 可绑定默认模型，不同任务使用不同模型
- [ ] **AC-P1-04** 索引健康面板显示覆盖率、未索引文档、过期索引，支持增量重建

### 7.4 P2

- [ ] **AC-P2-01** 规则存在 Global/Project/File/Inline 四种层级，冲突时按优先级解决
- [ ] **AC-P2-02** 管线视图显示 Agent 节点详情（输入/输出/耗时/Token），支持 checkpoint 回滚

### 7.5 非功能

- [ ] **AC-N-01** `npm run build` 通过，0 error
- [ ] **AC-N-02** `npx vue-tsc --noEmit` 0 error
- [ ] **AC-N-03** 现有 Playwright E2E smoke test 全部通过
- [ ] **AC-N-04** Chat 模式响应时间 ≤ 3s（从发送指令到收到第一个 diff）
- [ ] **AC-N-05** 多标签切换 ≤ 100ms

---

## 8. 依赖关系图

```
后端 Phase 0 (BE-01~BE-11)
    ↓
前端 P0-A 任务面板 (Chat + Builder)
前端 P0-B Agent Builder
    ↓
前端 P0-C 多标签 + 多视图
前端 P0-D 行内 AI 协作
    ↓
前端 P0-E AI 上下文可控
    ↓
前端 P0.5-F 归档文件树
前端 P0.5-G 主区域视图细化
    ↓
后端 Phase 1 (BE-12~BE-16)
    ↓
前端 P1-H Skill 重定义
前端 P1-I 亚文化库
前端 P1-J 模型路由
前端 P1-K 索引面板
    ↓
前端 P2-L 规则分层
前端 P2-M 管线深度可视
```

---

## 9. 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| 后端改造量过大（6 张新表 + 11 个新端点），可能阻塞前端 | **CRITICAL** | 先做最小可行后端（task/chat + task/batch + agents CRUD），其余可 mock 先行 |
| 多标签编辑器复杂度远超当前单 `<router-view>` 架构 | HIGH | 渐进实现：先用 `keep-alive` + 组件缓存，再迭代到完整标签系统 |
| 行内 diff 渲染（accept/reject）在 Markdown 编辑器中实现复杂 | HIGH | v0.2.0 先用纯文本 diff（绿色/红色行），Markdown 富文本 diff 延后到 v0.3 |
| Chat 模式的 SSE 流式 diff 对后端实时性要求高 | MEDIUM | 复用现有 SSE 基础设施（ChapterWriting 已有 SSE），diff 计算放后端 |
| 亚文化库与现有 `packages` 体系重叠 | MEDIUM | 亚文化库是从 packages 中"提取"高频使用的片段，不是替代 packages；引用关系用 source_package_id 追溯 |
| 300px 任务面板 + 220px 侧边栏 + 360px 检查器同时打开 → 内容区过窄 | LOW | 任务面板和检查器可折叠；默认只开一个；用户可拖拽面板宽度 |

---

## 10. 变更记录

| 日期 | 版本 | 变更 | 作者 |
|------|------|------|------|
| 2026-06-24 | 0.1.0 | 初始草稿：对标 Trae UI 元素 | AI Spec-Writer |
| 2026-06-24 | 0.2.0 | 重构：从"UI 对标"转为"工作范式对标"。新增 P0 任务面板/Agent Builder/多标签/行内协作/上下文可控；旧 P0 降级为 P0.5；Skill 重定义为可执行工作流；新增亚文化库/模型路由/索引面板/规则分层；新增后端改造优先级清单 | AI Spec-Writer |
| 2026-06-24 | 0.2.1 | 解决反馈 16 项：Builder 明确为前端 DAG + 单 Agent 调用；新增 TaskDependency 模型；并发 diff 简化(单 pending)；撤销栈策略；上下文权重物理实现机制；锁语义明确；段落作者标记；DB 规范化(关联表替代 JSON 数组)；键盘快捷键表(§6.5)；新增 P1 AI 主动建议(§2.3-N)；新增 P2 多 Agent 协作(§2.4-O)；Task 模板表；Builder 端点简化为 Chat 共用；后端 BE 列表更新为 21 项 | AI Spec-Writer |
