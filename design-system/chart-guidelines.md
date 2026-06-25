# 图表设计规范

> **版本**: 1.0.0
> **状态**: approved
> **创建**: 2026-06-23
> **依赖**: MASTER.md §3（色彩系统）

---

## 1. 概览

书侠 ShuXia 使用 ECharts 作为统一图表库。所有图表遵循深色主题，使用统一的色彩映射。

### 图表类型覆盖

| 图表类型 | 使用场景 | 所属页面 |
|---------|---------|---------|
| 力导向图 | 文档引用关系、角色关系网 | graph-view, cast-view |
| 雷达图 | 五维验证、六维审查 | package-detail, audit-view |
| 折线图 | 角色动线、情绪曲线 | character-trail |
| 饼图 | 伏笔状态分布 | foreshadow-view |
| 热力图 | 角色-章节矩阵 | volume-skeleton |
| 树图 | 剧情层级 | outline-design |
| 柱状图 | 审查结果可视化 | audit-view |

---

## 2. 通用色彩映射

所有 ECharts 实例使用以下统一主题变量：

```js
const CHART_THEME = {
  backgroundColor: "transparent",
  textStyle: {
    color: "#94A3B8",
    fontSize: 11,
    fontFamily: 'system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif',
  },
  axisLine: { lineStyle: { color: "rgba(148,163,184,0.12)" } },
  splitLine: { lineStyle: { color: "rgba(148,163,184,0.06)" } },
  legend: { textStyle: { color: "#94A3B8", fontSize: 11 } },
}
```

### 色板

| 序号 | 色值 | 用途 |
|------|------|------|
| 1 | `#818CF8` | 主色（Indigo） |
| 2 | `#10B981` | 成功 |
| 3 | `#F59E0B` | 警告 |
| 4 | `#EF4444` | 错误 |
| 5 | `#3B82F6` | 信息 |
| 6 | `#A78BFA` | 辅助紫 |
| 7 | `#F472B6` | 辅助粉 |
| 8 | `#34D399` | 辅助绿 |

---

## 3. 力导向图（引用关系 / 角色关系）

**使用场景：**
- GraphView：文档引用关系图
- CastView：角色关系网络图

**ECharts 配置要点：**

| 属性 | 值 | 说明 |
|------|-----|------|
| `type` | `force` | |
| `layoutAnimation` | `false` | 静态布局，避免动画干扰 |
| `roam` | `true` | 支持缩放和拖拽 |
| `draggable` | `true` | 节点可拖拽 |
| `force.repulsion` | `500` | 节点排斥力 |
| `force.edgeLength` | `[80, 250]` | 连线长度范围 |
| `force.friction` | `0.1` | 摩擦力 |
| `emphasis.focus` | `adjacency` | 悬停高亮邻接节点 |

### 节点样式

| 角色 | 颜色 | 半径 |
|------|------|------|
| 普通文档节点 | `#818CF8` | 8 |
| 核心文档节点 | `#A5B4FC` | 12 |
| 断裂引用节点 | `#EF4444` | 10 |
| 角色节点 | `#10B981` | 10 |
| 悬停节点 | 加发光 `shadowBlur: 15` | — |

### 连线样式

| 类型 | 颜色 | 样式 |
|------|------|------|
| 正常引用 | `rgba(148,163,184,0.3)` | `solid` |
| 断裂引用 | `#EF4444` | `dashed`, width 2 |
| 双向引用 | `#A78BFA` | `solid`, width 1.5 |

### 数据规模约束

| 节点数 | 策略 |
|--------|------|
| ≤ 100 | 全量渲染 |
| 101–200 | 全量渲染，降低 repulsion 到 300 |
| > 200 | **采样**：核心节点 + 度数 topN（N=200），其余折叠为聚合节点 |

---

## 4. 雷达图（五维验证 / 六维审查）

**使用场景：**
- PackageDetail：五维验证评分
- AuditView：六维审查报告

**ECharts 配置要点：**

| 属性 | 值 | 说明 |
|------|-----|------|
| `type` | `radar` | |
| `shape` | `circle` | 圆形雷达 |
| `radius` | `"65%"` | |
| `center` | `["50%", "55%"]` | |
| `splitNumber` | `5` | 5 段刻度 |
| `splitArea.areaStyle.color` | `["rgba(129,140,248,0.02)", "rgba(129,140,248,0.02)"]` | 交替透明 |
| `axisLine.lineStyle.color` | `"rgba(148,163,184,0.12)"` | |

### 五维验证维度
`completeness`, `consistency`, `playability`, `depth`, `originality`

### 六维审查维度
`consistency`, `completeness`, `pacing`, `conflict`, `character`, `theme`

### 视觉效果
- 填充区域：`color: "rgba(129,140,248,0.15)"`
- 描边：`color: "#818CF8"`, `width: 2`
- 节点：`symbol: "circle"`, `symbolSize: 4`
- 数值标签：`fontSize: 11`, `color: "#94A3B8"`

---

## 5. 时间轴 + 折线图（角色动线）

**使用场景：** CharacterTrailView — 角色情绪曲线、动线时间轴

**ECharts 配置要点：**

| 属性 | 值 |
|------|-----|
| `xAxis.type` | `time` 或 `category`（按章节） |
| `yAxis` | 情绪值 `[-1, 1]` 或自定义度量 |
| `smooth` | `true` |
| `lineStyle.width` | `2` |
| `symbol` | `circle` |
| `symbolSize` | `5` |

### 多角色叠加
- 每条线使用色板不同颜色
- Legend 可点击切换显示
- Tooltip 显示章节名 + 情绪值 + 关键事件

### 关键事件标记
- 使用 `markPoint` 标注关键事件点
- 标记样式：`symbol: "pin"`, `symbolSize: 30`
- 不同角色使用对应颜色

### 性能
- 数据点 > 500 → 按章节聚合（取平均值）
- 超过 10 个角色 → 默认只显示前 5 个，其余 Legend 关闭

---

## 6. 饼图（伏笔状态分布）

**使用场景：** ForeshadowView — 伏笔状态饼图

**ECharts 配置要点：**

| 属性 | 值 |
|------|-----|
| `type` | `pie` |
| `radius` | `["45%", "70%"]`（环形饼图） |
| `center` | `["50%", "50%"]` |
| `label.show` | `true` |
| `label.position` | `"outside"` |
| `emphasis.label.fontSize` | `14` |

### 数据项颜色映射

| 伏笔状态 | 颜色 | 标签 |
|---------|------|------|
| `planted` | `#3B82F6` | 已播种 |
| `triggered` | `#F59E0B` | 已触发 |
| `resolved` | `#10B981` | 已回收 |
| `abandoned` | `#64748B` | 已废弃 |

---

## 7. 热力图（角色-章节矩阵）

**使用场景：** VolumeSkeleton — 角色在各章节的出场热力图

**ECharts 配置要点：**

| 属性 | 值 |
|------|-----|
| `type` | `heatmap` |
| `xAxis` | 角色名（`type: "category"`） |
| `yAxis` | 章节号（`type: "category"`, 从下到上） |
| `visualMap` | `min: 0`, `max: 3`（0=不出场, 3=核心出场） |
| `visualMap.inRange.color` | `["#0B1120", "#1A2235", "#818CF8", "#A5B4FC"]` |
| `label.show` | `false`（密集矩阵不显示标签） |
| `itemStyle.borderWidth` | `1` |
| `itemStyle.borderColor` | `"rgba(148,163,184,0.06)"` |

---

## 8. 树图（剧情层级）

**使用场景：** OutlineDesign — 总纲剧情层级树

**ECharts 配置要点：**

| 属性 | 值 |
|------|-----|
| `type` | `tree` |
| `layout` | `orthogonal`（直角）或 `radial`（径向） |
| `orient` | `"LR"`（左到右） |
| `symbolSize` | `8` |
| `edgeShape` | `curve` |
| `initialTreeDepth` | `3`（默认展开 3 层） |
| `expandAndCollapse` | `true` |
| `leaves.label.position` | `"right"` |

### 节点颜色映射

| 节点层级 | 颜色 |
|---------|------|
| 总纲根节点 | `#818CF8` |
| 卷节点 | `#A78BFA` |
| 章节点 | `#3B82F6` |
| 场景节点 | `#94A3B8` |

---

## 9. 柱状图（审查可视化）

**使用场景：** AuditView — 审查结果对比柱状图

**ECharts 配置要点：**

| 属性 | 值 |
|------|-----|
| `type` | `bar` |
| `barWidth` | `"40%"` |
| `barGap` | `"30%"` |
| `xAxis` | 审查维度 |
| `yAxis` | 评分 (0–100) |
| `color` | 按通过/警告/失败着色 |

### 颜色规则
- 评分 ≥ 80：`#10B981`（通过）
- 评分 60–79：`#F59E0B`（警告）
- 评分 < 60：`#EF4444`（失败）

### 交互
- 点击柱子下钻到具体问题列表
- Tooltip 显示具体问题和建议

---

## 10. 图表全局约束

### 10.1 性能约束

| 约束 | 阈值 |
|------|------|
| 力导向图节点上限 | 200（超过采样） |
| 折线图数据点上限 | 500（超过聚合） |
| 单页图表实例上限 | 3 个 |
| 图表初始渲染延迟 | ≤ 500ms |
| Resize 防抖 | 200ms |

### 10.2 响应式

- 所有图表监听容器 resize → `chart.resize()`
- resize 防抖 200ms
- 最小容器宽度 300px，低于则隐藏图表切换为表格

### 10.3 无障碍

- 图表不是唯一的数据展示方式，配套数据表格
- 色盲友好：关键图表使用图案填充辅助色彩区分（`pattern`）

---

## 11. 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | 1.0.0 | 初始创建图表设计规范，覆盖 7 种图表类型 |
