# Spec: 审查系统

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.2.3 步骤 7、§3.4.2
> 关联: chapter-writing §二 7 | cpms §审查提示类别

---

## 目标

提供 6 维章节审查能力和审查结果可视化——每章正文生成后自动审查宪法/术语/角色/剧情/文风/结构 6 个维度，每维独立评分，最多 5 轮修正循环，超限自动转人工接管。审查结果是章节质量门禁的核心依据。

## 非目标

- 不做全局级别的审查（那是 audit-system 的职责）
- 不做审查规则的 AI 自动优化（v0.7）
- 不做审查历史的趋势分析（v0.7）

---

## 一、6 维审查体系

### 1.1 维度定义

| # | 维度 | 审查内容 | 满分 | 通过阈值 |
|---|------|---------|------|---------|
| 1 | 宪法审查 | 是否遵守题材包的世界观宪法（taboos + anti_guidelines） | 100 | ≥80 |
| 2 | 术语审查 | 是否使用废弃别名/现代词汇（参见 term-redline-accuracy spec） | 100 | ≥90 |
| 3 | 角色审查 | 角色行为/对白是否符合角色锚点 + 弧光进度 | 100 | ≥75 |
| 4 | 剧情审查 | 剧情逻辑自洽、与前章衔接正确、伏笔操作匹配 | 100 | ≥75 |
| 5 | 文风审查 | 文风是否符合 style_convention + 与前章风格一致 | 100 | ≥70 |
| 6 | 结构审查 | 字数、段落结构、场景切换节奏是否合理 | 100 | ≥70 |

### 1.2 评分输出

```json
{
  "passed": false,
  "overall_score": 72.5,
  "dimensions": {
    "constitution": {"score": 85, "passed": true, "issues": []},
    "terminology": {"score": 90, "passed": true, "issues": []},
    "character": {"score": 65, "passed": false, "issues": [
      {"location": "第3段", "detail": "角色林岳对白风格偏离偏执猎人设", "severity": "high"}
    ]},
    "plot": {"score": 70, "passed": false, "issues": [
      {"location": "结尾", "detail": "与前章衔接钩子'古墓秘宝'未呼应", "severity": "medium"}
    ]},
    "style": {"score": 75, "passed": true, "issues": []},
    "structure": {"score": 80, "passed": true, "issues": []}
  },
  "failed_dimensions": ["character", "plot"],
  "critique": "人物对白与设定略有偏差，建议...",
  "revision_number": 1
}
```

### 1.3 用户故事

- 作为作者，我希望 AI 自动审查每章正文质量，以便减少手动校对工作量
- 作为作者，我希望看到每个维度的量化得分和具体 issue，以便针对性修改

### 1.4 API

```
POST   /api/review/{novel_id}/chapter/{n}/review     — 执行审查
GET    /api/review/{novel_id}/chapter/{n}/reviews     — 获取审查历史
GET    /api/review/{novel_id}/chapter/{n}/reviews/{id} — 获取单次审查详情
```

---

## 二、5 轮修正循环

### 2.1 循环逻辑（参见 chapter-writing §五）

| 轮次 | 策略 | 说明 |
|------|------|------|
| 1 | 全文重生成 | 基于全部失败的 dimensions 的 critique |
| 2 | 针对性修正 | 仅修复 failed_dimensions，保持通过维度不变 |
| 3 | 低温 + 针对性 | 降低 temperature 提高稳定性 |
| 4 | 切换 Provider | 如有备用 LLM Provider（参见 llm-provider spec） |
| 5 | 最后一次 | 最后一搏 |

### 2.2 人工接管触发

- 5 轮后任一维度仍不通过
- 任意维度的 score ≤ 30（严重违规）
- 连续 2 轮修正后同一维度得分下降

### 验收标准

- [ ] 每个维度有独立评分（0-100）和通过状态
- [ ] failed_dimensions 正确列出所有不通过维度
- [ ] critique 对每个不通过维度给出具体反馈
- [ ] 5 轮修正循环上限守卫正确
- [ ] 人工接管触发条件正确覆盖

---

## 三、审查结果可视化

### 3.1 图表类型

| 图表 | 数据类型 | 用途 |
|------|---------|------|
| 雷达图 | 单章 6 维得分 | 直观展示各维度均衡性 |
| 柱状图 | 全章各章总得分 | 跨章节质量对比 |
| 热力图 | 维度 × 章节 | 发现系统性问题维度 |

### 3.2 前端

- **ReviewPanel**：单章审查结果面板（雷达图 + issue 列表）
- **ReviewOverview**：全书审查概览（柱状图 + 热力图）
- 点击图表元素可钻取到具体 issue 详情

### 验收标准

- [ ] 雷达图正确渲染 6 维得分
- [ ] 柱状图正确展示所有已完成章节
- [ ] 热力图维度×章节矩阵正确
- [ ] 图表元素可交互钻取

---

## 四、提示词依赖

6 维审查使用 CPMS 的 review 类别提示词（参见 cpms spec），每个维度有独立的审查提示词模板。

### 验收标准

- [ ] 审查提示词从 CPMS 正确加载
- [ ] 变量模板注入当前章节内容 + 上下文

---

## 五、影响范围

| 文件 | 变更 |
|------|------|
| `backend/engine/services/review_service.py` | **新增** 6 维审查核心 |
| `backend/engine/services/revision_loop.py` | 修正循环控制 |
| `backend/interfaces/api/v1/review.py` | **新增** 审查路由 |
| `backend/infrastructure/ai/cpms/` | 审查提示词（已存在） |
| `frontend/src/components/review/ReviewPanel.vue` | **新增** 审查面板 + 雷达图 |
| `frontend/src/views/review/ReviewOverview.vue` | **新增** 全书审查概览 |

---

## 六、风险

| 风险 | 对策 |
|------|------|
| AI 审查评分标准主观 | 与术语红线等确定性规则互补 |
| 修正循环导致 token 消耗激增 | 每轮修正使用上轮 critique 做定向 prompt，不重复全文上下文 |
| 审查粒度太粗漏过问题 | 每维至少 2 个代表性检查用例覆盖 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：审查系统独立 spec |
