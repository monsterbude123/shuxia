# Tasks: 引擎工具生态系统

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1
> 状态: 设计规范 → 待实现

---

## 任务分解

### 阶段一：统一工具后端

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| T1.1 | 🔴RED 工具调用集成测试 | `tests/test_tools.py` | 🔴 | 7 工具全部通过统一 API 调用 |
| T1.2 | 🟢GREEN ToolRunner 子进程调用器 | `backend/infrastructure/tools/runner.py` | 🟢 | subprocess 调用 + 超时 + 错误分拣 |
| T1.3 | 🟢GREEN ToolRegistry 注册表 | `backend/infrastructure/tools/registry.py` | 🟢 | TOOL_REGISTRY 可扩展 |
| T1.4 | 🟢GREEN 统一工具路由 POST /tools/{name}/run | `backend/interfaces/api/v1/tools.py` | 🟢 | 请求/响应统一格式 |
| T1.5 | 🟢GREEN 错误分拣 INVALID_INPUT/TIMEOUT/SCRIPT_ERROR | `backend/infrastructure/tools/runner.py` | 🟢 | 4 种错误类型 |

### 阶段二：各工具脚本适配

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| T2.1 | 🟢GREEN check.py 适配统一输出 | `scripts/check.py` | 🟢 | JSON 输出 score/issues/categories |
| T2.2 | 🟢GREEN ripple.py 适配统一输出 | `scripts/ripple.py` | 🟢 | JSON 输出 affected 四层分层 |
| T2.3 | 🟢GREEN enumerate.py 适配统一输出 | `scripts/enumerate.py` | 🟢 | 5 候选 + 评分明细 |
| T2.4 | 🟢GREEN evaluate.py 适配统一输出 | `scripts/evaluate.py` | 🟢 | 六维评分 + 改进清单 |
| T2.5 | 🟢GREEN combat_narrative.py 适配统一输出 | `scripts/combat_narrative.py` | 🟢 | 四维分 + 建议 |
| T2.6 | 🟢GREEN drama_narrative.py 适配统一输出 | `scripts/drama_narrative.py` | 🟢 | 温度分 + 组件明细 |
| T2.7 | 🟢GREEN theme_check.py 适配统一输出 | `scripts/theme_check.py` | 🟢 | 信号密度 + 偏离报告 |

### 阶段三：前端工具面板

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| T3.1 | 🟢GREEN ToolPanel 主面板 | `frontend/src/components/tools/ToolPanel.vue` | 🟢 | 左侧工具列表 + 右侧操作区 + 进度条 |
| T3.2 | 🟢GREEN CheckResult 评分圆环 + 柱状图 | `frontend/src/components/tools/CheckResult.vue` | 🟢 | ECharts 评分圆环 + 问题分类 |
| T3.3 | 🟢GREEN RippleResult 实体树图 | `frontend/src/components/tools/RippleResult.vue` | 🟢 | 四层分组 + 严重度着色 |
| T3.4 | 🟢GREEN EnumerateResult 候选卡片 | `frontend/src/components/tools/EnumerateResult.vue` | 🟢 | 5 候选排序 + 评分雷达图 |
| T3.5 | 🟢GREEN EvaluateResult 六维雷达图 | `frontend/src/components/tools/EvaluateResult.vue` | 🟢 | 六维雷达 + 改进清单 |
| T3.6 | 🟢GREEN GlobalAuditView 增加"工具"Tab | `frontend/src/views/writing/GlobalAuditView.vue` | 🟢 | 工具 Tab 集成 |

---

## 依赖顺序

```
T1.1 → T1.2 → T1.3 → T1.4 → T1.5
                              ↓
T2.1..T2.7 (并行)
          ↓
T3.1 → T3.2..T3.5 (并行) → T3.6
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 spec.md 提取任务 |
