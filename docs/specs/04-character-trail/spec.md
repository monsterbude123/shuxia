# Spec: 角色动线

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.3.4
> 关联: character-arc | volume-skeleton

---

## 目标

以时间轴为基础，叠加情绪曲线和位置/动作标记，可视化展示角色的全篇动线——包括逐章位置变化、情绪波动、关键动作事件，支持多角色叠加对比和手动调整节点。

## 非目标

- 不做动线的 AI 自动生成（v0.7 可基于章节正文自动提取）
- 不做动线数据的批量导入（v0.7）
- 不做动线与伏笔的关联分析（v0.7）

---

## 一、动线数据模型

### 1.1 DDL

```sql
CREATE TABLE IF NOT EXISTS character_trails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    novel_id TEXT NOT NULL,
    character_name TEXT NOT NULL,
    volume INTEGER NOT NULL,
    chapter INTEGER NOT NULL,
    location TEXT NOT NULL,
    location_key TEXT DEFAULT '',          -- 地点 key（用于颜色映射）
    emotion_score REAL DEFAULT 0.0,       -- 情绪值 -10 ~ +10
    action_summary TEXT DEFAULT '',        -- 关键动作/事件摘要
    event_summary TEXT DEFAULT '',
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);
```

### 1.2 用户故事

- 作为剧情策划，我想要看到每个角色的情绪变化和位置移动，以便发现不合理的角色行为
- 作为作者，我想要手动调整情绪节点，以便细化角色心理弧线

### 1.3 API

```
GET    /api/writing/{novel_id}/trails                     — 列出所有动线数据
GET    /api/writing/{novel_id}/trails?character=林岳      — 按角色过滤
GET    /api/writing/{novel_id}/trails?volume=1            — 按卷过滤
POST   /api/writing/{novel_id}/trails                     — 创建动线记录
PUT    /api/writing/{novel_id}/trails/{id}               — 更新动线记录
DELETE /api/writing/{novel_id}/trails/{id}               — 删除
POST   /api/writing/{novel_id}/trails/batch              — 批量创建（AI 建议）
PUT    /api/writing/{novel_id}/trails/emotion             — 调整情绪值
```

---

## 二、动线可视化

### 2.1 图表设计

使用 ECharts 自定义复合图表：

| 图层 | 数据 | 渲染方式 |
|------|------|---------|
| 底轴 | 章节号（横轴） | 线性轴 |
| 情绪曲线 | emotion_score（纵轴 1） | 平滑曲线 + 节点标记 |
| 位置色带 | location_key（底部带状） | 颜色矩形（每个位置一种颜色） |
| 事件标记 | action_summary | 曲线节点 tooltip |
| 对比曲线 | 其他角色的 emotion_score | 不同颜色叠加曲线 |

### 2.2 交互

| 交互 | 行为 |
|------|------|
| 拖拽节点 | 手动调整情绪值（纵轴拖拽） |
| 悬停节点 | tooltip 显示：章号 + 位置 + 情绪分数 + 动作摘要 |
| 点击节点 | 跳转到对应章节 |
| 角色选择 | 多选下拉，叠加对比曲线 |
| 缩放平移 | 横轴区域缩放（ECharts dataZoom） |

### 2.3 验收标准

- [ ] 情绪曲线正确渲染（横轴章号/纵轴情绪值）
- [ ] 位置色带按 location_key 颜色映射
- [ ] 节点 tooltip 显示完整信息
- [ ] 多角色叠加对比曲线可区分
- [ ] 节点可拖拽调整情绪值
- [ ] 拖拽后数据持久化

---

## 三、情绪曲线编辑

### 3.1 情绪评分范围

| 分数范围 | 情绪标签 | 颜色 |
|---------|---------|------|
| 8 ~ 10 | 狂喜/振奋 | 亮金 |
| 5 ~ 7 | 积极/期待 | 绿色 |
| 2 ~ 4 | 平静/中性 | 蓝色 |
| -1 ~ 1 | 迷茫/摇摆 | 灰色 |
| -5 ~ -2 | 低落/焦虑 | 橙色 |
| -10 ~ -6 | 绝望/暴怒 | 红色 |

### 3.2 验收标准

- [ ] 情绪值范围 -10 ~ +10 校验
- [ ] 颜色映射正确

---

## 四、前端

- **TrailView**：角色动线图主视图（ECharts 复合图表 + 角色选择器）
- **TrailEditor**：动线节点编辑面板（表格形式：章号/位置/情绪/动作）

### 验收标准

- [ ] TrailView 正确渲染复合图表
- [ ] 角色选择器支持多选叠加
- [ ] TrailEditor 表格可编辑（位置/情绪/动作）

---

## 五、影响范围

| 文件 | 变更 |
|------|------|
| `backend/interfaces/api/v1/writing.py` | 动线路由 |
| `backend/engine/services/trail_service.py` | **新增** 动线数据管理 |
| `backend/infrastructure/persistence/schema/writing.sql` | character_trails 表（已存在，需加 emotion_score/action_summary 字段） |
| `frontend/src/views/chars/TrailView.vue` | **新增** 动线可视化 |
| `frontend/src/components/chars/TrailEditor.vue` | **新增** 节点编辑器 |

---

## 六、风险

| 风险 | 对策 |
|------|------|
| 长篇小说章数多（500+）导致图表密集 | dataZoom 区域缩放 + 默认显示当前卷 |
| 多角色叠加时曲线重叠难以阅读 | 不同角色用不同颜色 + 线型 + 可切换显示/隐藏 |
| 情绪值手动调整主观 | 提供 AI 基于章节内容的情绪建议 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：角色动线独立 spec |
