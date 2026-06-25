# Spec: 角色弧光

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.3.2
> 关联: volume-skeleton §二 拖拽排序 | character-trail
> 来源: 从 writing-pipeline §三 拆分独立

---

## 目标

为每个角色定义从起点状态经关键事件到终点状态的完整成长弧线——支持 4 种弧光类型、手动编辑、AI 建议、状态变化曲线可视化，并通过章节号交叉引用确保弧光事件与章节序列一致。

## 非目标

- 不做弧光自动生成（用户可手动创建 + AI 建议辅助）
- 不做角色间弧光对比/叠加（v0.7）
- 不做弧光版本历史（v0.7）

---

## 一、弧光数据模型

### 1.1 DDL

```sql
CREATE TABLE IF NOT EXISTS character_arcs (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    character_name TEXT NOT NULL,
    volume INTEGER NOT NULL,                 -- 所属卷
    arc_type TEXT NOT NULL DEFAULT '',       -- 成长型/堕落型/救赎型/平弧
    start_state TEXT NOT NULL,               -- JSON: {personality, ability, relationship, goal}
    end_state TEXT NOT NULL,                 -- JSON: {personality, ability, relationship, goal}
    key_events TEXT NOT NULL DEFAULT '[]',   -- JSON: [{chapter, event, emotional_shift}]
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
    UNIQUE(novel_id, character_name, volume)
);
```

### 1.2 弧光类型

| 类型 | 英文 | 说明 | 情绪趋势 |
|------|------|------|---------|
| 成长型 | growth | 角色能力/心智持续提升 | 低→高 |
| 堕落型 | fall | 角色逐渐走向黑暗面 | 高→低 |
| 救赎型 | redemption | 先堕落后觉醒回升 | 高→低→高 |
| 平弧 | flat | 角色核心保持不变，影响周围 | 平缓 |

### 1.3 用户故事

- 作为作者，我希望为每个角色规划成长弧线，以便确保角色有合理发展轨迹
- 作为作者，我希望 AI 基于起点状态建议弧光事件，以便加速规划
- 作为作者，我希望弧光关键事件的章节号与分卷骨架一致，以便发现不一致及时修正

### 1.4 API

```
GET    /api/writing/{novel_id}/arcs                    — 列出所有弧光（可按卷/角色过滤）
POST   /api/writing/{novel_id}/arcs                    — 创建弧光
GET    /api/writing/{novel_id}/arcs/{id}               — 获取弧光详情
PUT    /api/writing/{novel_id}/arcs/{id}               — 更新弧光
DELETE /api/writing/{novel_id}/arcs/{id}               — 删除弧光
POST   /api/writing/{novel_id}/arcs/{id}/suggest       — AI 弧光建议
POST   /api/writing/{novel_id}/arcs/validate           — 章号交叉引用验证
```

**suggest 请求体**:
```json
{
  "character_name": "林岳",
  "volume": 1,
  "arc_type": "growth",
  "start_state": {"personality": "冷漠", "ability": "筑基期", "relationship": "孤身一人", "goal": "复仇"}
}
```

**validate 响应**:
```json
{
  "valid": false,
  "issues": [
    {"arc_id": "arc_001", "event": "突破金丹", "expected_chapter": 12, "actual_chapter": 15},
    {"arc_id": "arc_001", "event": "结识女主", "chapter": 8, "missing_in_skeleton": true}
  ]
}
```

---

## 二、AI 弧光建议

### 2.1 功能

AI 基于以下输入生成弧光建议：
- 角色起点状态（personality + ability + relationship + goal）
- 弧光类型（决定情绪趋势方向）
- 分卷骨架（章节序列供事件锚定）
- 题材包角色模型（genre-packs spec）

### 2.2 验收标准

- [ ] AI 建议包含 ≥3 个关键事件
- [ ] 建议事件的章节号在分卷骨架范围内
- [ ] 用户可逐个采纳/修改/拒绝建议事件

---

## 三、章号交叉引用验证

### 3.1 验证规则

| 检查项 | 规则 | 严重程度 |
|--------|------|---------|
| 章号存在 | key_event.chapter 必须在 volume_skeleton.chapter_sequence 中 | 严重 |
| 章号顺序 | key_events 按 chapter 升序排列 | 高 |
| 卷范围 | key_event.chapter 在弧光所属 volume 的章节范围内 | 严重 |

### 3.2 触发时机

- 分卷骨架章节重新排序后自动触发验证
- 弧光保存时自动触发验证
- 用户手动点击"验证"按钮

### 验收标准

- [ ] 弧光关键事件章号与分卷骨架交叉引用正确
- [ ] 分卷排序变更后自动触发验证
- [ ] 验证失败时给出具体 issue 列表

---

## 四、弧光可视化

### 4.1 状态变化曲线

- 横轴 = 章节号
- 纵轴 = 综合状态值（归一化评分: -10 ~ +10，基于 personality/ability/relationship/goal 加权）
- 曲线上节点 = key_events（点击展开事件详情）
- 支持多角色叠加对比（不同颜色曲线）

### 4.2 前端

- **CastView** 弧光编辑 Tab：角色选择 → 弧光类型 → 起点/终点状态 → 关键事件时间线
- **ArcEditor** 弧光可视化组件：ECharts 状态变化曲线 + AI 建议按钮

### 验收标准

- [ ] 弧光可创建/编辑/删除
- [ ] AI 建议基于角色起点状态 + 分卷骨架生成
- [ ] 弧光关键事件与章节号交叉引用正确
- [ ] 弧光编辑 Tab 前端交互闭环（保存→刷新→显示）
- [ ] 弧光曲线可视化正确渲染（节点数 ≥ 2）

---

## 五、影响范围

| 文件 | 变更 |
|------|------|
| `backend/interfaces/api/v1/writing.py` | 弧光 CRUD + suggest + validate 路由 |
| `backend/engine/services/arc_validator.py` | **新增** 章号交叉引用验证 |
| `backend/infrastructure/persistence/schema/writing.sql` | character_arcs 表（已存在） |
| `frontend/src/views/writing/CastView.vue` | 弧光编辑 Tab |
| `frontend/src/components/writing/ArcEditor.vue` | **新增** 弧光可视化组件 |

---

## 六、风险

| 风险 | 对策 |
|------|------|
| 弧光关键事件章号漂移 | 分卷排序变更自动触发验证 |
| 弧光状态曲线归一化算法主观 | 提供手动拖拽调整节点位置 |
| 多角色弧光数据量大 | 按卷分页加载 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 从 writing-pipeline §三 拆分独立 |
