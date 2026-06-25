# CodeGraph 架构分析：可复用的图遍历与知识图谱模式

> 研究日期：2026-06-16
> 源项目：CodeGraph（代码语义知识图谱 / AI 代码导航工具）
> 目的：提取可复用的架构模式，应用于《万古余烬》亚文化创作引擎

---

## 一、项目定位

CodeGraph 是一个 **本地优先的代码语义知识图谱**。它解析任意代码库的 AST（通过 tree-sitter），提取符号（函数、类、方法等）作为**节点**、关系（调用、继承、引用等）作为**边**，存入 SQLite，然后通过 MCP 协议向 AI Agent 暴露搜索和遍历能力。

**核心命题**：如何让 AI 在大型代码库中精确找到"相关代码"？ —— 这与我们的问题"如何在复杂世界观中精确找到相关概念/约束"**同构**。

---

## 二、核心架构：分层管道

```
文件系统 → 提取(Extraction) → 解析(Resolution) → 图谱(Graph) → MCP工具
  │            │                    │                │              │
  │    tree-sitter AST       两阶段解析        BFS/DFS/影响面   explore/node
  │    21种语言钩子          回调合成/链式调用   死代码/循环检测   自适应输出
  │    FTS5索引             框架解析器                          staleness标记
  │
  └─ 文件监听器 → 增量索引 → 文件锁 → 延迟同步 → 一致性维护
```

---

## 三、五大可复用模式

### 模式 1：多分类节点 / 富语义边模型

**CodeGraph 做法**：

- 节点 22 种 `NodeKind`（`file`/`class`/`function`/`method`/`variable`/...）
- 边 12 种 `EdgeKind`（`contains`/`calls`/`imports`/`extends`/`implements`/`references`/`type_of`/`returns`/`instantiates`/`overrides`/`decorates`）
- 每条边带 `provenance`（`tree-sitter` 静态提取 / `heuristic` 合成推断 / `scip` 外部索引）
- 节点 ID = `hash(filePath + qualifiedName)`，天然去重

**对我们创作引擎的映射**：

我们已有的四层架构天然适合这种节点分类。建议定义：

| 层级 | 节点类型 | 边类型 |
|------|---------|--------|
| 底层 | `公理`、`物理常数`、`L场` | `定义`、`推导`、`约束` |
| 协议层 | `公式`、`转换规则`、`灵压梯度` | `输入`、`输出`、`依赖` |
| 表示层 | `能量形态`、`境界`、`势力`、`资质` | `归属`、`实现`、`等价` |
| 会话层 | `角色`、`功法`、`道具`、`场景` | `拥有`、`使用`、`触发`、`前驱` |

边 `provenance` 区分：`宪法定稿`（类似 tree-sitter，权威）/ `叙事推导`（类似 heuristic，由剧情推断）/ `外部引用`（类似 scip，如参考古籍）。

**关键教训**：CodeGraph 的边种类从最初 6 种逐步增加到 12 种——**尽量用异构边替代属性标记**。例如"金钟罩属于防御类功法"，不要用 `category: defense` 属性，而是建立 `金钟罩 -[属于]-> 防御体系` 边。

---

### 模式 2：两阶段解析 + conformance pass（先建边，再验证）

**CodeGraph 做法**：

解析管线分两阶段：

```
Phase 1: 逐文件解析引用（resolveViaImport, name-match）
  ↓
Phase 2（conformance pass）: 等 extends/implements 边全部建完后，
  对 Phase 1 构建中因看不到超类而失败的引用，重新按超类链 BFS 解析
```

例如：`Foo.create().bar()` 先解析 `bar` → 如果目标类通过继承获得 `bar`（非直接定义），Phase 1 失败 → Phase 2 沿 `extends` 边向上 BFS 查找。

**对我们创作引擎的映射**：

这正是我们"修改协议"中"按依赖顺序修改（底层→顶层）"的**自动化版本**。

建议实现"两阶段一致性检查"：

```
Phase 1: 逐文件扫描术语残留 → 标记疑似冲突
Phase 2 (conformance pass): 等所有文件扫描完后，
  对 Phase 1 无法判定归属的引用（如跨层引用），沿着"四层依赖链"向上查找
```

当前 `python -m skf.cli check` 是单阶段扫描——如果在 Phase 2 加入"依赖链传播"，可以自动判定：
- "这个术语在协议层使用了底层尚未定义的概念"（缺失依赖）
- "这句话违反了公理三"（依赖链违规）

---

### 模式 3：多策略评分 + 质量反馈循环

**CodeGraph 做法**：

搜索排序不是简单的关键字匹配，而是**多策略复合打分**：

```
score = FTS匹配度
      + nameMatchBonus (精确80/前缀10+30×ratio/全部术语匹配15/子串10)
      + kindBonus (function+10, variable+2, ...)
      + pathRelevance (路径相关性)
      + stemVariants (词干扩展: caching→cache)
      - projectNameDownweight (项目名压低)
      - testFilePenalty (测试文件惩罚)
```

同时包含**自适应输出**：

- 根据项目规模分档（<150/500/5000/15000 files）
- 对于"多态兄弟文件"（≥3 个同接口实现），非脊柱文件做骨架化（仅保留签名，省略实现体）
- 实际效果：OkHttp 探索成本降低 28%，Django 降低 14-17%

**对我们创作引擎的映射**：

当前的 `skf check` 只做二元匹配（有残留/无残留），缺少**质量评分**。建议增加：

| 评分维度 | 说明 |
|---------|------|
| 术语精确度 | 废弃别名 vs 新术语的匹配度 |
| 宪法违规度 | 公理违反的严重程度（1-10） |
| 层级一致性 | 概念是否跨层跳用（逻辑断层） |
| 赢面合理性 | 对抗场景是否通过 10 因子验证 |
| 叙事密度 | 章节中"推导链断裂"的数量 |

同时引入**自适应审查**：对于高风险改动（底层定义/公理），自动扩大扫描范围；对于低风险改动（角色对话），缩小范围。类似 CodeGraph 按项目规模自动调整 explore 预算。

---

### 模式 4：增量更新 + 文件监听 + staleness 标记

**CodeGraph 做法**：

```
文件监听器 (fs.watch)
  ├─ macOS/Windows: 单个递归 watch (O(1) 描述符)
  ├─ Linux: 按目录 watch (O(目录数))
  ├─ 延迟同步: 收集 pending 文件 → debounce → 触发增量索引
  ├─ 跨进程文件锁: 防止并发写入损坏
  ├─ git hooks: watch 不可用时（WSL2）的降级方案
  └─ staleness banner: MCP 工具返回结果时标记"此文件待索引"
```

锁重试机制：指数退避（debounceMs × 2^(n-1)），超过 MAX_LOCK_RETRIES 后降解并明确告知原因。

**对我们创作引擎的映射**：

当前 `S00_项目工作台.md` 和 `S01_会话上下文.md` 需要**手动同步**——每次会话结束必须更新。CodeGraph 的模式提供了自动化思路：

1. **文件监听** → 当创作正文目录中任何 `.md`/`.yaml` 文件变更时，自动触发一致性检查
2. **stale 标记** → 类似 MCP 返回 pending files 列表，在 `S00_项目工作台.md` 中自动列出"自上次验证以来变更过但未重新扫描的文件"
3. **锁机制** → 防止多个 AI 会话同时修改注册表（虽然当前单会话，但防备未来）
4. **增量验证** → 只验证变更过的文件，而不是每次全量扫描 86 章

---

### 模式 5：图传播——回调合成 / 链式调用 / 函数引用

这是 CodeGraph 最精妙的设计，单独成节。

#### 5a. 回调边合成（Callback Edge Synthesis）

**问题**：静态 AST 解析无法发现动态分发——`emitter.on('event', handler)` 不会在 AST 中产生 `emitter → handler` 边。

**解法**：**整图后处理 pass**（不是逐文件解析），分三阶段：

```
Phase 1: 字段观察者模式
  ① 按名称模式找候选：注册器 /^(on[A-Z]\w*|subscribe|addListener|...)$/
                     分发器包含 (emit|trigger|notify|dispatch|...)
  ② 按函数体确认（读源文件切片）
  ③ Stage-4 arg 解析（调用树+行号匹配）
  ④ 合成 edge(dispatcher → callback), provenance='heuristic'

Phase 2: EventEmitter 模式
  ① 按事件名字符串匹配（emit('mount') ↔ on('mount', fn)）
  ② fan-out 上限 = 6（避免通用事件名过度链接）
  ③ 同时提取内联命名函数为节点（Phase 3）

Phase 3: 内联回调提取
  在 visitFunctionBody 中为命名嵌套函数创建节点
  （只提取有名字的——匿名箭头不提取，避免爆炸）
```

**对我们创作引擎的映射**：

这是"叙事扩散/伏笔追踪"的完美技术方案。当前伏笔是手动记录——但我们可以用类似方法**自动发现**：

```
Phase 1: 因果合成
  ① 扫描事件模式：陆之一获得道具X → 后续章节中X被使用
  ② 匹配"埋下-使用"对 → 自动生成伏笔边
  ③ provenance='narrative_heuristic'

Phase 2: 能力增长链
  ① 功法/境界升级（炼精化气→炼气化神）
  ② 自动验证：能力增长是否有"物理机制"（宪法六验证）
  ③ 如果没有 → 标记为"魔法般觉醒"违规

Phase 3: 角色影响面
  ① 修改角色核心设定 → 沿依赖链向下传播
  ② 类似 CodeGraph 的 getImpactRadius（入边传播，排除 contains 避免爆炸）
  ③ 但我们要的是"出边传播"：改了一个设定 → 影响哪些章节？
```

#### 5b. 链式调用解析（Chained Call Resolution）

**问题**：`Foo.getInstance().bar()` 中 `bar()` 的 receiver 是调用返回值，静态解析会丢失 receiver 类型，可能匹配到同名但无关的方法。

**解法**：三部分机制（13 种语言已实现）：

```
① getReturnType（每个语言钩子）→ 捕获工厂方法的声明返回类型
② 编码 receiver：把 Foo.getInstance().bar 编码为 "Foo.getInstance().bar"
   （使用 (). 作为标记，普通标识符中不可能出现此字符串）
③ resolveAndValidate：解析时提取返回类型 → 在该类型上查找方法 → 
   必须存在才建边，不存在就不建边（宁可缺边，绝不建错边）
```

此外还有 **conformance pass**：返回类型的超类链上的方法也纳入匹配。

**对我们创作引擎的映射**：

这是"术语消歧"的高级模式。例如"金钟罩"在书中可能有：
- 功法名（万法宗版本）
- 功法名（万象宗阉割版）  
- 泛指"防御类功法"

类似 CodeGraph 的 `resolveMethodOnType`，我们可以：
- 为每个术语建立"上下文作用域"（类似类的作用域）
- 引用术语时，沿"所属体系"链向上查找定义
- 如果找不到精确匹配 → 标记为"歧义引用"而非"错误匹配"

#### 5c. 函数引用捕获（Function-as-Value）

**问题**：`register_callback(my_handler)` 中 `my_handler` 作为值传递，不出现在调用表达式位置，所有语言的 tree-sitter 都漏掉了这种边。

**解法**：表驱动、按语言配置的位置扫描：

```
capture (tree-sitter walker, 按语言配置)
  → gate (同文件函数名 ∪ import 绑定名过滤)
  → unresolved ref (referenceKind='function_ref')
  → resolution (exact name + same-family + same-file 优先 + 
                cross-file only when UNIQUE + 绝不模糊匹配)
  → edge kind='references', metadata { fnRef: true }
```

关键设计：**绝不建错边**。cross-file 只在名字**全局唯一**时才建——宁可缺失也不污染图。

**对我们创作引擎的映射**：

这对应"概念引用"的模式。例如：

- 正文中提及"灵压衰退" → 自动建立到 `底层/灵压衰退定律` 的引用边
- 如果"灵压"在上下文中语义不唯一（功法能量 vs 环境灵子浓度），不自动绑定，标记为待确认

---

## 四、对我们的直接建议

### 短期（可立即实现的）

1. **为 S10_概念注册表 增加 Provenance 字段**

   ```yaml
   concepts:
     灵压衰退定律:
       canonical: "灵子全局熵增，不可逆"
       provenance: "constitutional"  # 宪法定义
       deprecated_aliases: [灵子衰减]
     - 新概念:
       provenance: "narrative_derived"  # 由剧情推导
       source_chapter: "卷三·第42章"
   ```

2. **skf check 增加评分模式**（不止 binary pass/fail）

   ```powershell
   python -m skf.cli check --mode score --min-score 0.8
   # 输出：残留 3 处，宪法违规 1 处（严重度 8），一致性得分 72/100
   ```

3. **自动生成 stale 标记**

   在 `S00_项目工作台.md` 中增加 `## 待同步文件` 区块，由 `skf check` 自动维护。

### 中期（需要一定开发量）

4. **两阶段一致性验证**（conformance pass）

   Phase 1 扫描后 → 对跨文件引用做 Phase 2 超类型链查找。

5. **叙事扩散自动追踪**

   类似 callback synthesis：扫描章节 → 提取"埋下-使用"对 → 自动更新伏笔注册表。

6. **影响面自动计算**

   类似 `getImpactRadius`：改 `底层/灵子定义` → 自动列出所有引用该概念的协议/表示/会话层文件。

### 长期（架构升级）

7. **从 Markdown 注册表迁移到结构化图谱数据库**（SQLite 或 Neo4j）

   当前 YAML+MD 混合存储适合人类读写，但不适合图查询。如果概念数超过 200，考虑迁移。

8. **全量概念图**

   将四层依赖链真正实现为图的 `contains`/`depends_on`/`references` 边，支持 SQL/图查询。

---

## 五、关键教训

| CodeGraph 教训 | 对创作引擎的启示 |
|---------------|-----------------|
| 宁可缺边，绝不建错边 | `skf check` 宁可保留残留标记让人工确认，也不自动批量替换 |
| provenance 区分静态/推断/外部 | 区分宪法定义、叙事推导、参考引用，不同来源不同置信度 |
| conformance pass 解决依赖时序 | 两阶段验证：先扫描，再对跨层引用做依赖链查找 |
| 按项目规模自适应 | 按改动类型和范围自适应扫描深度 |
| file watcher + staleness banner | 自动检测文件变更，标记待验证文件 |
| 表驱动、按语言配置（不是硬编码） | 为不同概念类型（功法/境界/势力）定义各自的解析规则表 |
| 整图后处理 pass 发现隐式关系 | 叙事扩散/伏笔追踪不应嵌入逐章解析，而应作为后处理 pass |
| 锁+指数退避+清楚降解 | 多会话协作时防止注册表并发修改 |

---

> **源文件清单**（CodeGraph 关键文件）：
> - `codegraph/src/types.ts` — 节点/边定义
> - `codegraph/src/db/schema.sql` — SQLite schema (nodes, edges, files, unresolved_refs, FTS5)
> - `codegraph/src/graph/traversal.ts` — BFS/DFS/impact/path
> - `codegraph/src/graph/queries.ts` — 高层图查询（getContext, getFileDependents, findDeadCode, findCircularDependencies）
> - `codegraph/src/context/index.ts` — findRelevantContext 管道（符号提取→语义搜索→图扩展→自适应输出）
> - `codegraph/src/search/query-parser.ts` — field-qualified 查询解析（kind:/lang:/path:/name:）
> - `codegraph/src/search/query-utils.ts` — 评分算法（nameMatchBonus, kindBonus, stemVariants, stopWords）
> - `codegraph/src/resolution/index.ts` — 两阶段解析协调器（resolveAndPersistBatched）
> - `codegraph/src/resolution/callback-synthesizer.ts` — 回调边合成
> - `codegraph/src/sync/watcher.ts` — 文件监听器 + debounce + lock/retry
> - `codegraph/docs/design/adaptive-explore-sizing.md` — 自适应输出骨架化
> - `codegraph/docs/design/callback-edge-synthesis.md` — 动态分发发现
> - `codegraph/docs/design/chained-call-resolution.md` — 链式调用解析（13 语言）
> - `codegraph/docs/design/function-ref-capture.md` — 函数引用捕获
> - `codegraph/docs/SEARCH_QUALITY_LOOP.md` — 语言覆盖验证电池测试
