---
AIGC: {"Label":"1","ContentProducer":"001191110108MA01KP2T5U00000","ProduceID":"1ba3a3f23d0bf651d58b9ab867a74971","ReservedCode1":"","ContentPropagator":"001191110108MA01KP2T5U00000","PropagateID":"1ba3a3f23d0bf651d58b9ab867a74971","ReservedCode2":""}
---

# Spec: 引用图渲染性能与断裂可视化

**版本**：v0.1
**状态**：部分实现
**痛点优先级**：P1

---

## 目标

`GraphView` 在 500+ 文档大包下不卡顿，断裂/循环/自引用在图上一眼可辨。

## 非目标

- 不做引用图编辑（只读）
- 不做图导出（PNG/SVG）
- 不做搜索高亮（0.3.0）

## 当前完成情况

**已落地：**
- ECharts 力导向图基础渲染：`src/views/GraphView.vue`
- 后端图数据接口：`GET /api/packages/{id}/graph` → `subculture/services/graph_service.py`
- 架构文档：`docs/architecture.md §6.3`

**已知问题：**
- < 100 文档流畅，100-300 首次渲染 2-3s，> 300 卡死 5s+
- 断裂引用只在验证报告列出，图上无视觉提示
- 节点重叠严重，交互卡顿

**待补：**
- [ ] 大图采样（> 200 节点时采样显示，提供"显示更多"）
- [ ] 边类型可视化：正常（灰实线）/ 断裂（红虚线）/ 自引用（紫环）/ 循环（橙高亮）
- [ ] 后端循环检测（DFS + visited set）
- [ ] hover 高亮关联节点
- [ ] 点击节点跳转文档阅读器
- [ ] 布局切换（力导向/同心圆/树形）
- [ ] 过滤器（按 category / 按断裂 / 按入度）
- [ ] 性能基准达标（500 节点 ≤ 3s）

## 后续计划

1. `graph_service.py` 加循环检测 + 边类型标记 + 采样
2. `/graph` 端点加 `?limit=N` 参数
3. `GraphView.vue` 重写渲染逻辑（采样 + 动画优化）
4. 新增 `GraphToolbar.vue` / `GraphLegend.vue` 组件

## 影响范围

- `subculture/services/graph_service.py`
- `src/views/GraphView.vue`

---
*AI生成*
