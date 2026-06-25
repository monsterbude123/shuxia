# R2 · GitNexus 索引模式 — 可复用设计模式提取

> 研究日期：2026-06-16
> 源项目：GitNexus (https://github.com/abhigyanpatwari/GitNexus)
> 目标：提取架构模式，适配万古余烬亚文化创作引擎

---

## 一、知识图谱构建模式

### 1.1 多阶段流水线（DAG Pipeline）

GitNexus 将代码索引拆为 14 个有序阶段，每个阶段只做一件事，不跨阶段耦合：

`
structure → parsing → imports → calls → heritage → scopeResolution → communities → processes → enriching → complete
`

**可复用点**：万古余烬的「底层→协议→表示→会话」四层推导链，本质上也是一个有向无环图。可借鉴 GitNexus 的分阶段流水线设计，显式定义每个阶段的输入、输出和验证点。

| GitNexus 阶段 | 万古余烬类比 |
|---|---|
| structure（文件结构扫描） | 底层定义扫描（宪法/术语表/概念注册表） |
| parsing（AST 解析） | 世界观规则解析（公理/物理常数校验） |
| imports（导入解析） | 跨卷/跨章节引用解析 |
| calls（调用解析） | 角色行为→规则触发链 |
| heritage（继承解析） | 功法版本降级链（公理四） |
| processes（执行流检测） | 叙事扩散/伏笔追踪 |
| communities（聚类） | 势力/角色/概念聚类 |

### 1.2 实体-关系分离的图 Schema

GitNexus 使用 **分离节点表 + 统一关系表** 设计：

- **~30 种节点类型**：File, Function, Class, Method, Process, Community, Route 等
- **单一 CodeRelation 表**：所有关系通过 	ype 字段区分（CONTAINS, CALLS, IMPORTS, EXTENDS 等）
- **Process 节点**：表示完整执行流（entryPoint → steps[] → terminal）

**可复用点**：万古余烬的概念注册表（S10）天然适合建模为图：

`
节点类型：角色, 功法, 地点, 势力, 事件, 术语, 章节
关系类型：属于(势力), 掌握(功法), 发生于(地点), 引用(术语), 触发(事件), 降级自(功法版本)
`

### 1.3 Process/执行流检测

GitNexus 自动从调用图中提取 Process 节点——将离散的函数调用链聚合为有意义的业务流程。

**可复用点**：这正是「叙事扩散」的建模方式：
- 一个「伏笔」对应一个 Process，自动追踪它在哪些章节被埋下、展开、回收
- 一个「角色弧」对应一个 Process，自动追踪角色经历的关键事件序列

---

## 二、搜索与检索设计

### 2.1 混合检索（Hybrid BM25 + Vector）

GitNexus 使用 **BM25（关键词）+ 向量嵌入（语义）** 双重检索，通过 **Reciprocal Rank Fusion (K=60)** 合并结果。

**可复用点**：万古余烬的术语检索天然适合混合检索：

| 检索层 | 实现 |
|---|---|
| BM25 关键词 | 精确匹配术语/角色名/功法名 |
| 向量语义 | 语义相似的废弃别名→规范术语映射 |
| RRF 融合 | 合并两路结果，语义相近的废弃术语自动关联到规范定义 |

### 2.2 内容哈希增量更新

GitNexus 使用 SHA1 内容哈希判断哪些节点需要重新嵌入，避免全量重算。

**可复用点**：概念注册表更新时，只有受影响的节点（及其依赖）需要重新验证，而非全量扫描。

---

## 三、多 Agent 协作模式（PR Swarm Review）

### 3.1 七车道并行审查

GitNexus 的 PR Swarm Review 定义 **7 个只读审查 persona**，按依赖顺序执行：

`
L1: PR Facts Historian（事实收集）────┐
                                       ├─→ L3: Risk Architect（风险建模）
L2: Branch Hygiene（分支卫生）─────────┘   L4: Test/CI Verifier（测试验证）
                                          L5: Security Boundary（安全边界）
                                          L6: Docs/DoD（文档/完成标准）
                                               ↓
                                          L7: Synthesis Critic（综合批判·硬闸门）
`

### 3.2 双模式执行

| 模式 | 适用 | 行为 |
|---|---|---|
| Swarm（蜂群） | 支持并行 subagent 的 CLI（Claude Code） | L1→L2 串行，L3-L6 并行，L7 最后 |
| Solo（独奏） | 单 agent CLI（Codex, Gemini, Cursor） | 所有 lane 顺序执行，但输出契约相同 |

### 3.3 严格的输出契约

- **枚举分类**：merge-state / branch-hygiene / final-verdict 全部是严格枚举值
- **证据锚定**：每条 finding 必须引用文件+行号+具体命令
- **硬闸门**：L7 的「Required corrections before posting」非空时，禁止输出最终 review

**可复用点——创意内容的多 Agent 审核**：

将 PR Swarm Review 模式改造为「章节审核蜂群」：

`
L1: 世界观一致性检查（宪法公理/物理规则）
L2: 术语合规检查（废弃术语扫描/注册表同步）
L3: 角色行为锚点检查（人格一致性/禁止行为）
L4: 赢面公式检查（对抗场景的 10 因子乘积）
L5: 叙事扩散检查（伏笔埋设/回收追踪）
L6: 修改影响面检查（依赖树传播）
L7: 综合批判（硬闸门——任一问题未修复则禁止通过）
`

---

## 四、变更影响面分析机制

### 4.1 深度分级的影响面

GitNexus 的 impact() 工具按深度分级：

| 深度 | 风险等级 | 含义 |
|---|---|---|
| d=1 | WILL BREAK | 直接调用者/导入者 |
| d=2 | LIKELY AFFECTED | 间接依赖 |
| d=3 | MAY NEED TESTING | 传递效应 |

对应风险评估：<5 符号 LOW，5-15 MEDIUM，>15 HIGH，关键路径 CRITICAL。

**可复用点**：万古余烬第三章的「影响面计算」可借鉴深度分级：

`
修改宪法公理 → d=1: 所有骨架文件, d=2: 所有章节规划, d=3: 审计报告
修改角色核心设定 → d=1: 角色档案+相关章节, d=2: 骨架, d=3: 审计
修改术语 → d=1: 术语注册表, d=2: 触发残留的章节
`

### 4.2 detect_changes（变更检测）

GitNexus 的 detect_changes() 将 git diff 映射到受影响的符号和执行流。

**可复用点**：万古余烬的修改协议第六步——python -m skf.cli check——正是这个概念。可进一步增强为：修改后自动列出受影响的概念、章节、角色，而非仅做术语扫描。

### 4.3 Contract Bridge（跨仓库契约桥）

GitNexus 的 group 模式通过 Contract Registry 实现跨仓库的 provider/consumer 追踪：

`
Repo A (provider) ──contracts.json── Repo B (consumer)
                    ↑
              cross-impact.ts 自动穿越边界
`

**可复用点**：万古余烬的跨卷一致性——五卷之间的角色状态、功法演化、伏笔传递——天然适合 Contract Bridge 模式。

---

## 五、涟漪传播 / 依赖图设计

### 5.1 scope-resolution 多趟解析

GitNexus 的调用解析不是一次完成，而是多趟（passes）逐步精化：

1. 第一趟：收集所有作用域内的符号
2. 第二趟：解析简单调用
3. 第三趟：解析继承链（preEmitInheritanceEdges → emitHeritageEdges）
4. 第四趟：MRO 计算（MethodDispatchIndex）

**可复用点**：万古余烬的修改协议「从底向上，先算影响面」本质相同——修改底层定义后，逐层涟漪传播到骨架→剧情→章节。

### 5.2 MRO 策略模式

不同语言使用不同 MRO 策略（first-wins / C3 / ruby-mixin），通过 ScopeResolver 接口注入。

**可复用点**：万古余烬的不同「卷」可能有不同的叙事规则权重——可通过策略模式注入，而非硬编码。

---

## 六、安全与护栏设计

### 6.1 GUARDRAILS.md + Signs 模式

GitNexus 使用「Signs」模式记录可重复的失败模式：

`
Trigger → 触发条件
Do → 修复步骤
Why → 原因解释
`

**可复用点**：万古余烬第十章「常见错误模式」已经是 Signs 的雏形。可进一步规范化：

| Trigger | Do | Why |
|---|---|---|
| AI 写了「调监控」 | 替换为「神识追踪」 | 现代官僚化错误模式 |
| AI 写了「运气好」 | 重写为赢面公式 10 因子推导 | 主角光环错误模式 |

### 6.2 非协商项

GitNexus 定义了 5 条不可绕过规则，违反即阻止。

**可复用点**：万古余烬的「宪法公理速查」6 条公理正是非协商项——任何创作不得违反。

---

## 七、关键洞察与建议

### 7.1 万古余烬已有基建，缺的是「工程化」

万古余烬的 AGENTS.md 已经定义了：
- 四层思维模型 ≈ GitNexus 的分阶段 pipeline
- 影响面计算 ≈ GitNexus 的 impact() 
- 修改协议 ≈ GitNexus 的 detect_changes()
- 宪法公理 ≈ GitNexus 的 GUARDRAILS

**差距在工程化程度**：GitNexus 把概念变成了**可执行工具**（MCP tools），而万古余烬目前靠 AI 记忆规则。下一步方向是将「影响面速查矩阵」「术语扫描」「赢面公式校验」工具化。

### 7.2 最值得立即借鉴的 3 个模式

1. **Process/执行流建模**：将「叙事扩散+伏笔追踪」建模为有向无环图，automate 影响面计算
2. **Swarm Review 改编**：将 7 车道 PR 审查改造为「章节审核蜂群」，用 persona 分工替代全量人工审查
3. **Contract Bridge**：为跨卷一致性建立显式的契约注册表

### 7.3 不适用/需调整的部分

| GitNexus 概念 | 不适用的原因 | 调整方向 |
|---|---|---|
| AST 解析 | 万古余烬是 Markdown/文本，非代码 | 改用 Markdown 结构化解析 + 概念注册表 YAML |
| 向量嵌入 384D | 万古余烬概念空间远小于代码库 | 降维或使用更轻量的语义匹配 |
| LadybugDB 图数据库 | 依赖太重 | 可用 YAML/SQLite 替代，或直接基于 S10 概念注册表做内存图 |

---

## 八、总结

GitNexus 的核心架构决策——**分阶段 pipeline + 实体关系图 + 混合检索 + 多 agent 蜂群审查 + 深度分级的影响面分析**——构成了一套完整的「知识索引与一致性保障系统」。

万古余烬的亚文化创作引擎面临的问题本质上相同：**如何在修改一个概念时，精确追踪其涟漪影响，并保障全局一致性**。GitNexus 给出了一个经过工程验证的答案。

建议路线：
1. 短期：将现有「影响面速查矩阵」工具化（类似 impact()）
2. 中期：构建「叙事 Process 图」自动追踪伏笔和角色弧
3. 长期：实施「章节审核蜂群」替代人工全量审查
