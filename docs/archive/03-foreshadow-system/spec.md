# Spec: 伏笔系统

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.3.3
> 关联: volume-skeleton §四 | chapter-plan §二 | audit-system §一

---

## 目标

建立科学的伏笔管理机制——按五卷比例自动分配伏笔数量，按四种分类控制分布，追踪 planted→triggered→resolved 全生命周期，在章节写作中标记伏笔操作（★埋设/→推进/✓回收），并通过全局审计检测遗漏和超期未回收伏笔。

## 非目标

- 不做伏笔的 AI 自动生成正文内容（仅生成播种计划建议）
- 不做伏笔之间依赖图/因果链分析（v0.7）
- 不做伏笔的读者视角影响评分（v0.7）

---

## 一、伏笔数据模型

### 1.1 DDL

```sql
CREATE TABLE IF NOT EXISTS foreshadows (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',      -- character|event|worldbuilding|emotional
    planted_chapter INTEGER NOT NULL,        -- 埋设章号
    trigger_chapter INTEGER,                 -- 推进章号（可选）
    resolved_chapter INTEGER,                -- 回收章号（可选）
    status TEXT NOT NULL DEFAULT 'planted',  -- planted | triggered | resolved
    created_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);
```

**约束**:
- `status` 状态机: planted → triggered → resolved（单向）
- `resolved_chapter` SET 时 status 自动 = 'resolved'
- 一条伏笔可有多个 trigger_chapter（多次推进），用 JSON 数组存储

### 1.2 比例算法

当用户在总纲阶段设定伏笔总数 N 后：

| 卷 | 比例 | 数量（例: N=100） |
|---|------|------------------|
| 卷一 | 40% | 40 |
| 卷二 | 20% | 20 |
| 卷三 | 20% | 20 |
| 卷四 | 15% | 15 |
| 卷五 | 5%  | 5  |

### 1.3 分类分布

| 分类 | 比例 | 说明 |
|------|------|------|
| character | 30% | 人物伏笔（身份谜团/关系/成长） |
| event | 30% | 事件伏笔（阴谋/冲突/转折） |
| worldbuilding | 25% | 世界观伏笔（规则揭示/历史真相） |
| emotional | 15% | 情感伏笔（情感线/抉择铺垫） |

**约束**: AI 生成的伏笔播种计划必须满足以上比例（±5% 容差），不满足则门禁不通过。

### 1.4 用户故事

- 作为作者，我希望按科学比例分配伏笔到各卷，以便前期铺设足够、后期有序回收
- 作为作者，我希望追踪每条伏笔的状态变化，以便确保不遗漏
- 作为作者，我希望在章节规划时标记伏笔操作（埋设/推进/回收），以便章节写作时自动注入

### 1.5 API

```
GET    /api/writing/{novel_id}/foreshadows                    — 列出所有伏笔
GET    /api/writing/{novel_id}/foreshadows?status=planted     — 按状态过滤
GET    /api/writing/{novel_id}/foreshadows?category=character — 按分类过滤
POST   /api/writing/{novel_id}/foreshadows                    — 创建伏笔
PUT    /api/writing/{novel_id}/foreshadows/{id}              — 更新伏笔
DELETE /api/writing/{novel_id}/foreshadows/{id}              — 删除伏笔
POST   /api/writing/{novel_id}/foreshadows/generate-plan      — AI 生成播种计划
GET    /api/writing/{novel_id}/foreshadows/stats              — 统计信息
```

**stats 响应**:
```json
{
  "total": 100,
  "by_status": {"planted": 60, "triggered": 25, "resolved": 15},
  "by_category": {"character": 30, "event": 28, "worldbuilding": 25, "emotional": 17},
  "by_volume": {"1": 40, "2": 20, "3": 18, "4": 15, "5": 7},
  "unresolved_ratio": 0.85,
  "coverage_pct": 72
}
```

---

## 二、状态机与追踪

### 2.1 状态流转

```
planted ──(章节写作中推进)──→ triggered ──(章节写作中回收)──→ resolved
   │                              │
   └──(直接回收，无推进)──────────┘
```

### 2.2 章节伏笔标记

每章 8 维模板中（参见 chapter-plan spec），伏笔操作使用标记：

| 标记 | 含义 | 对应状态变化 |
|------|------|------------|
| ★ 埋设 | 本章新种伏笔 | INSERT foreshadows (status=planted) |
| → 推进 | 本章推进已种伏笔 | UPDATE status=triggered |
| ✓ 回收 | 本章回收伏笔 | UPDATE status=resolved |

### 验收标准

- [ ] 伏笔 CRUD 全生命周期可用
- [ ] 比例算法正确分配（例: N=100, 卷=40/20/20/15/5）
- [ ] 分类分布比例在 ±5% 容差内
- [ ] 状态机流转正确（planted→triggered→resolved）
- [ ] stats 统计信息准确
- [ ] 播种计划生成按钮可触发 AI 建议

---

## 三、与分卷骨架的关联

### 3.1 关联点

- 分卷骨架生成时，`POST /volume/{n}/foreshadows/generate` 可为该卷生成伏笔播种计划
- 伏笔的 planted_chapter 必须在分卷骨架的章节号范围内
- 卷完成后，门禁检查：该卷 planted 伏笔数是否符合比例分配

### 验收标准

- [ ] 分卷骨架生成后可为该卷生成伏笔计划
- [ ] 伏笔 planted_chapter 超出卷范围时报错
- [ ] 卷级门禁正确检查伏笔比例

---

## 四、前端

- **ForeshadowList**：伏笔列表视图（按状态/分类/卷过滤）
- **ForeshadowPlan**：播种计划视图（卷比例柱状图 + 分类饼图）
- **ForeshadowDetail**：伏笔详情面板（描述/状态/关联章节/操作历史）

### 验收标准

- [ ] ForeshadowList 支持三条件过滤
- [ ] ForeshadowPlan 比例图表正确渲染
- [ ] 伏笔详情可编辑状态和关联章节

---

## 五、影响范围

| 文件 | 变更 |
|------|------|
| `backend/interfaces/api/v1/writing.py` | 伏笔 CRUD + 播种计划路由 |
| `backend/engine/services/foreshadow_service.py` | **新增** 比例算法 + 状态机 + 统计 |
| `backend/infrastructure/persistence/schema/writing.sql` | foreshadows 表（已存在，需加 category 字段） |
| `frontend/src/views/writing/ForeshadowList.vue` | 伏笔列表视图 |
| `frontend/src/components/writing/ForeshadowPlan.vue` | **新增** 播种计划图表 |

---

## 六、风险

| 风险 | 对策 |
|------|------|
| 用户手动调整章节顺序导致 planted_chapter 漂移 | 章节排序变更后自动重算关联伏笔章号 |
| 分类分布偏差过大 | 生成计划时用贪心算法逼近目标比例，±5% 容差 |
| 伏笔过多导致列表性能下降 | 分页 + 虚拟滚动 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：伏笔系统独立 spec |
