# Spec: 上下文引擎

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.2.6
> 关联: genre-packs §三 | llm-provider | chapter-writing §三

---

## 目标

提供四层渐进式上下文构建机制（T0-T3 洋葱模型），确保每次 AI 调用获得精确、相关、不超 token 预算的世界观上下文。上下文引擎是写作管线的关键基础设施——总纲设计、章节写作、审查修正均依赖其输出。

## 非目标

- 不做上下文缓存策略优化（v0.7）
- 不做上下文的 A/B 对比（v0.7）
- 不做上下文质量自动评估（v0.7）

---

## 一、T0-T3 洋葱模型

### 1.1 模型总览

```
     ┌──────────────────────┐
     │  T3 动态填充（按需）    │  ← token 预算余量填充
     │  ┌──────────────────┐ │
     │  │ T2 分类门控搜索    │ │  ← BGE-M3 + ChromaDB
     │  │ ┌──────────────┐ │ │
     │  │ │ T1 触发匹配   │ │ │  ← load_triggers
     │  │ │ ┌──────────┐ │ │ │
     │  │ │ │ T0 硬约束 │ │ │ │  ← taboos + 角色锚点 + 宪法公理
     │  │ │ └──────────┘ │ │ │
     │  │ └──────────────┘ │ │
     │  └──────────────────┘ │
     └──────────────────────┘
```

### 1.2 四层定义

| 层级 | 名称 | 优先级 | 内容 | 加载方式 | Token 占比 |
|------|------|--------|------|---------|-----------|
| T0 | 硬约束 | 最高 | 题材禁忌表 + 角色核心锚点 + 宪法公理 | 直接从 novels 表 + genre-packs 配置加载 | ≤15% |
| T1 | 触发匹配 | 高 | load_triggers 匹配到的亚文化文档 | 遍历触发词注册表 → 拉取关联文档 | ≤25% |
| T2 | 分类门控 | 中 | BGE-M3 语义搜索补充设定 | ChromaDB 按维度独立搜索，每类取 top-K | ≤35% |
| T3 | 动态填充 | 低 | 前 3 层未覆盖的缺口 + 进度相关上下文 | 前文摘要/未回收伏笔/弧光进度/角色状态 | ≤25% |

### 1.3 用户故事

- 作为作者，我希望 AI 在写作时自动引用相关设定，以便写到的内容自动关联世界观
- 作为开发者，我希望上下文构建可独立于管线测试，以便确保搜索精度

### 1.4 API

```
POST   /api/context/build                      — 构建上下文
GET    /api/context/config/{novel_id}           — 获取上下文配置
PUT    /api/context/config/{novel_id}           — 更新配置
GET    /api/context/triggers/{novel_id}         — 获取触发词注册表
POST   /api/context/triggers/{novel_id}         — 注册触发词
DELETE /api/context/triggers/{novel_id}/{key}   — 删除触发词
```

**build 请求体**:
```json
{
  "novel_id": "nov_001",
  "mode": "chapter_writing",          -- outline_design | chapter_writing | review
  "chapter_number": 12,
  "current_content": "林岳站在断崖边...",
  "token_budget": 8000,
  "layers": ["t0", "t1", "t2", "t3"]
}
```

**build 响应**:
```json
{
  "t0": {
    "taboos": ["禁止现代科技词汇"],
    "character_anchors": [{"name": "林岳", "core_trait": "偏执猎人"}],
    "constitution": ["灵气衰减法则不可违"]
  },
  "t1": {
    "matched_docs": [
      {"title": "灵气衰减法则", "snippet": "...", "trigger": "灵压"},
      {"title": "万古山脉地理", "snippet": "...", "trigger": "断崖"}
    ]
  },
  "t2": {
    "semantic_results": {
      "physics": [{"title": "...", "score": 0.92}],
      "faction": [{"title": "...", "score": 0.85}]
    }
  },
  "t3": {
    "prev_summary": "上一章林岳从古墓中...",
    "unresolved_foreshadows": ["f_001 古墓秘宝"],
    "arc_progress": {"林岳": {"current_stage": "突破前期"}},
    "character_status": [{"name": "林岳", "location": "断崖", "emotion": "决绝"}]
  },
  "token_usage": {"t0": 350, "t1": 1200, "t2": 2100, "t3": 1800, "total": 5450}
}
```

---

## 二、T0 硬约束

### 2.1 数据源

| 约束类型 | 来源 | 加载方式 |
|---------|------|---------|
| 题材禁忌表 | novels.taboos (from genre-pack) | 小说创建时自动导入 |
| 角色核心锚点 | novels.characters JSON | 总是全文携带 |
| 宪法公理 | novels.world_info 中 category=constitutional 的条目 | 按优先级排序 |

### 2.2 验收标准

- [ ] T0 层总是最先构建，内容不可裁剪
- [ ] taboos 从 novels.taboos 正确加载
- [ ] 角色锚点从 novels.characters 正确提取
- [ ] 宪法公理从 world_info 正确分组

---

## 三、T1 触发匹配

### 3.1 触发词注册

触发词注册表存储在当前小说的 novels 表上下文快照中。

**触发词结构**:
```json
{
  "灵压": {
    "docs": ["doc_pressure_system"],
    "priority": "high",
    "context_mode": "always"
  },
  "断崖": {
    "docs": ["doc_wangu_geography"],
    "priority": "medium",
    "context_mode": "chapter_only"
  }
}
```

### 3.2 匹配逻辑

1. 遍历当前内容文本，匹配触发词注册表中的 key
2. 对命中 key，根据 context_mode 决定是否加载：
   - `always`: 总是加载
   - `chapter_only`: 仅当前章节内容匹配时加载
   - `volume_only`: 当前卷内任一章节匹配时加载
3. 按 priority 排序，高优先级优先占 token 预算

### 验收标准

- [ ] 触发词注册表 CRUD 正常
- [ ] 匹配时三种 context_mode 正确生效
- [ ] 高优先级触发词优先占用 token 预算

---

## 四、T2 分类门控

### 4.1 搜索架构

使用 BGE-M3 embedding 模型 + ChromaDB，按维度独立搜索：

| 维度 | Collection 名称 | 搜索内容 |
|------|----------------|---------|
| physics | `novel_{id}_physics` | 物理法则相关设定 |
| faction | `novel_{id}_faction` | 势力版图 |
| geography | `novel_{id}_geography` | 地理设定 |
| culture | `novel_{id}_culture` | 文化禁忌 |
| character | `novel_{id}_character` | 角色设定 |

### 4.2 搜索策略

- 每类独立搜索 top-K（K 由 token 预算动态分配）
- 使用章节标题 + 波次描述 + 章节场景描述 作为联合查询
- 结果去重（同文档在不同维度均可能命中）
- 相似度阈值过滤（score ≥ 0.65）

### 验收标准

- [ ] 每类独立搜索正确执行
- [ ] 搜索结果按 score 降序排列
- [ ] 去重逻辑正确（同文档不重复返回）
- [ ] 相似度低于阈值的结果被过滤

---

## 五、T3 动态填充

### 5.1 填充内容

| 内容 | 来源 | 构建方式 |
|------|------|---------|
| 前文摘要 | chapter_drafts 最近 N 章 | 取 title + 前 200 字摘要 |
| 未回收伏笔 | foreshadows.status=planted/triggered | 按 planted_chapter 排序 |
| 弧光进度 | character_arcs.key_events | 匹配当前章号前后事件 |
| 角色状态 | character_trails 最近记录 | 取最新位置 + 情绪 + 关键动作 |
| 世界观缺口 | T0-T2 覆盖不到的 world_info 分类 | 按分类补充未命中维度 |

### 5.2 预算分配

T3 层填充使用 token 预算余量（总预算 - T0 - T1 - T2），按优先级填充：
1. 未回收伏笔（必须填充，占 T3 预算的 40%）
2. 弧光进度（占 T3 预算的 30%）
3. 前文摘要（占 T3 预算的 20%）
4. 世界观缺口（占 T3 预算的 10%）

### 验收标准

- [ ] T3 层正确引用 chapter_drafts 前文摘要
- [ ] 未回收伏笔全部注入
- [ ] 弧光进度匹配当前章号前后事件
- [ ] token 预算超限时按优先级裁剪

---

## 六、分类门控配置

### 6.1 可配置项

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `semantic_top_k` | 5 | 每类搜索返回数 |
| `semantic_threshold` | 0.65 | 相似度最低阈值 |
| `token_budget_default` | 8000 | 默认 token 预算 |
| `t3_priority_weights` | [40,30,20,10] | 各子项预算占比 |

### 验收标准

- [ ] 分类门控配置可读写
- [ ] 配置变更即时生效

---

## 七、影响范围

| 文件 | 变更 |
|------|------|
| `backend/engine/context/` | **新增** 上下文引擎模块（builder/trigger_gate/semantic_gate/dynamic_fill） |
| `backend/interfaces/api/v1/context.py` | **新增** 上下文路由 |
| `backend/infrastructure/ai/llm_client.py` | 集成上下文构建器 |
| `frontend/src/components/context/ContextPreview.vue` | **新增** 上下文预览面板 |

---

## 八、风险

| 风险 | 对策 |
|------|------|
| T2 语义搜索延迟高影响管线速度 | ChromaDB 本地运行 + 预建索引 |
| token 预算超限 | 层级裁剪（T3→T2→T1 逆序裁剪） |
| 触发词冲突（两文档同触发词） | 优先级排序 + 全部返回（允许冗余） |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：上下文引擎独立 spec |
