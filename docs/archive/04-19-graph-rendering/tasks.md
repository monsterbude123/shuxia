# Tasks: 引用图渲染性能与断裂可视化

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1
> 状态: 部分实现 → 优化中

---

## 任务分解

### 阶段一：后端图数据增强

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| G1.1 | 🔴RED 循环引用检测测试 | `tests/test_graph_service.py` | 🔴 | DFS + visited set |
| G1.2 | 🟢GREEN 后端循环检测 | `backend/subculture/services/graph_service.py` | 🟢 | DFS 遍历 |
| G1.3 | 🟢GREEN 边类型标记 | `backend/subculture/services/graph_service.py` | 🟢 | 正常(灰实线)/断裂(红虚线)/自引用(紫环)/循环(橙高亮) |
| G1.4 | 🟢GREEN 大图采样 `?limit=N` 参数 | `backend/subculture/services/graph_service.py` | 🟢 | > 200 节点采样显示 |

### 阶段二：前端渲染优化

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| G2.1 | 🟢GREEN GraphView 重写渲染逻辑 | `frontend/src/views/GraphView.vue` | 🟢 | 采样 + 动画优化 |
| G2.2 | 🟢GREEN 边类型可视化 | `frontend/src/views/GraphView.vue` | 🟢 | 四种边类型不同样式 |
| G2.3 | 🟢GREEN hover 高亮关联节点 | `frontend/src/views/GraphView.vue` | 🟢 | ECharts emphasis 状态 |
| G2.4 | 🟢GREEN 点击节点跳转文档 | `frontend/src/views/GraphView.vue` | 🟢 | router.push 跳转 |
| G2.5 | 🟢GREEN 布局切换 | `frontend/src/views/GraphView.vue` | 🟢 | 力导向/同心圆/树形 |
| G2.6 | 🟢GREEN 过滤器组件 | `frontend/src/components/GraphToolbar.vue` | 🟢 | 按 category/断裂/入度过滤 |

### 阶段三：性能达标

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| G3.1 | 🔴RED 500 节点性能测试 | `tests/test_graph_perf.py` | 🔴 | 渲染时间 ≤ 3s |
| G3.2 | 🟢GREEN 性能优化达标 | `frontend/src/views/GraphView.vue` | 🟢 | ECharts 虚拟化/采样 |
| G3.3 | 🟢GREEN GraphLegend 图例组件 | `frontend/src/components/GraphLegend.vue` | 🟢 | 四种边类型图例 |

---

## 依赖顺序

```
G1.1 → G1.2 → G1.3 → G1.4
                    ↓
G2.1 → G2.2 → G2.3 → G2.4 → G2.5 → G2.6
                                        ↓
                        G3.1 → G3.2 → G3.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 spec.md 提取任务 |
