# Spec: 总纲设计

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.2.2
> 关联: context-engine §T0 硬约束 | cpms §设计提示类别
> 来源: 从 writing-pipeline §一 拆分独立

---

## 目标

提供 7 步 AI 管线驱动的总纲设计流程——从核心创意到章节节拍的完整创意展开，每一步产出可持久化、可编辑、可通过 SSE 流式实时观察，且每步之间设置人工审阅门禁（interrupt_before），确保 AI 辅助但不替代作者决策。

## 非目标

- 不做全自动一口气生成（ADR-102 分步迭代）
- 不做并行分支/多结局总纲（v0.7）
- 不做总纲版本对比/diff（v0.7）
- 不做总纲导出为外部格式（v0.7）

---

## 一、总纲数据模型

### 1.1 DDL

```sql
CREATE TABLE IF NOT EXISTS outlines (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL UNIQUE,
    content TEXT NOT NULL DEFAULT '',            -- 总纲正文（Markdown），7 步聚合
    volumes_data TEXT NOT NULL DEFAULT '[]',     -- JSON: [{volume, theme, chapter_count, hook}]
    step_outputs TEXT NOT NULL DEFAULT '{}',     -- JSON: {step_1: "...", step_2: "...", ...}
    created_at TEXT,
    updated_at TEXT,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);
```

**字段说明**:
- `content`: 最终总纲 Markdown 全文，用户可手动编辑
- `volumes_data`: 结构化分卷信息，先于分卷骨架 spec 产出一份概要
- `step_outputs`: 7 步管线每步的原始输出，用于回溯和重生成

### 1.2 用户故事

- 作为作者，我希望 AI 从标题展开为完整总纲，以便快速搭建故事骨架
- 作为作者，我希望在每步 AI 输出后审核并修改，以便确保符合我的意图
- 作为作者，我希望流式观察 AI 逐段生成过程，以便在生成中发现问题及时中断

### 1.3 API

```
POST   /api/writing/{novel_id}/outline/generate  — 启动 7 步总纲生成（SSE 流式）
GET    /api/writing/{novel_id}/outline            — 获取总纲
PUT    /api/writing/{novel_id}/outline            — 保存编辑（Markdown + volumes_data）
POST   /api/writing/{novel_id}/outline/step/{n}/regenerate — 重新生成第 n 步
```

**SSE 事件类型**:

| 事件 | 说明 |
|------|------|
| `step_start` | 步骤开始: `{step: 1, name: "核心创意"}` |
| `chunk` | 流式内容块: `{step: 1, content: "..."}` |
| `step_complete` | 步骤完成: `{step: 1, output: "..."}` |
| `interrupt` | 等待人工审阅: `{step: 1, output: "..."}` |
| `resume` | 审阅通过，继续: `{step: 2}` |
| `rejected` | 审阅驳回: `{step: 1, feedback: "..."}` |
| `complete` | 全流程完成 |
| `error` | 错误: `{step: n, message: "..."}` |

---

## 二、7 步 AI 管线

### 2.1 管线流程

```
  核心创意(1)
      ↓ [人工审阅]
  故事大纲(2)
      ↓ [人工审阅]
  分卷主题(3)
      ↓ [人工审阅]
  章节拆分(4)
      ↓ [人工审阅]
  节拍分配(5)
      ↓ [人工审阅]
  高潮设计(6)
      ↓ [人工审阅]
  最终确认(7)
```

### 2.2 各步说明

| 步骤 | 名称 | 输入 | 输出 |
|------|------|------|------|
| 1 | 核心创意 | 小说标题 + 题材包 + 亚文化包 | 一句话核心创意 |
| 2 | 故事大纲 | 核心创意 + 世界观摘要 | 三幕式大纲 |
| 3 | 分卷主题 | 故事大纲 + volumes_data 预设 | 每卷主题句 |
| 4 | 章节拆分 | 分卷主题 + 目标篇幅 | 章节序列 |
| 5 | 节拍分配 | 章节序列 + 题材节奏约定 | 每章节拍 |
| 6 | 高潮设计 | 节拍分配 + 角色种子 | 每卷/全书高潮点 |
| 7 | 最终确认 | 汇总 1-6 步全部输出 | 锁定总纲 |

### 2.3 提示词依赖

每一步使用的提示词来自 CPMS（参见 cpms spec）的设计类别（design 15 个节点），通过 `{var}` 模板注入上下文变量。

---

## 三、人工审阅门禁

### 3.1 门禁规则

| 约束 | 说明 |
|------|------|
| 不可跳过 | 没有任何开关可以绕过门禁 |
| 不可自动化 | 不能配置"自动通过"规则 |
| 无超时 | 门禁等待无上限，不会自动通过 |
| 驳回附带反馈 | 驳回时必须附修改意见，作为重新生成的上下文 |

### 3.2 门禁交互

1. AI 步骤完成 → SSE 发送 `interrupt` 事件
2. 前端弹出审阅面板（当前步骤输出 + 操作按钮）
3. 用户操作: 通过 / 驳回（附反馈）/ 手动编辑后通过
4. 发送 `POST /outline/step/{n}/review` 携带操作结果
5. 后端继续或重生成

### 验收标准

- [ ] 7 步管线可完整走通，每步 SSE 流式输出
- [ ] 每步人工审阅门禁不可跳过
- [ ] 驳回时附带反馈，重生成使用反馈作为上下文
- [ ] SSE 中断后（用户关闭/token 耗尽）可恢复
- [ ] 总纲生成后自动落库 outlines 表
- [ ] PUT 保存后 GET 返回最新版本

---

## 四、前端

- **DesignOverview** 总纲视图：概要展示（卷数/部数/主线/支线）+ 分步生成按钮
- **PlotDesign** 分步视图：当前步骤输出 + 操作栏（继续/驳回/编辑）+ SSE 流式渲染区
- **OutlineEditor** Markdown 编辑器：总纲全文编辑 + volumes_data JSON 编辑器

### 验收标准

- [ ] DesignOverview 正确展示总纲概要
- [ ] PlotDesign 分步视图流式渲染正常
- [ ] 人工审阅面板三种操作（通过/驳回/编辑）均可执行
- [ ] Markdown 编辑器保存后 outlines 表更新

---

## 五、影响范围

| 文件 | 变更 |
|------|------|
| `backend/interfaces/api/v1/writing.py` | 总纲生成/获取/编辑路由 |
| `backend/engine/graph/plot_design_graph.py` | 7 步管线 LangGraph 实现 |
| `backend/engine/graph/states.py` | PlotDesignState 定义 |
| `backend/infrastructure/persistence/schema/writing.sql` | outlines 表（已存在） |
| `frontend/src/views/writing/DesignOverview.vue` | 总纲概览视图 |
| `frontend/src/views/writing/PlotDesign.vue` | 分步生成视图 |
| `frontend/src/components/writing/OutlineEditor.vue` | **新增** Markdown 编辑器 |

---

## 六、风险

| 风险 | 对策 |
|------|------|
| AI 生成与用户意图偏差大 | 分步生成 + 每步人工审阅（interrupt） |
| SSE 连接中断导致进度丢失 | LangGraph Checkpoint 自动保存每步状态 |
| 7 步 LLM 调用 token 消耗大 | 每步独立上下文裁剪，复用上一步摘要 |
| 用户手动编辑后覆盖 AI 生成 | step_outputs 保留原始输出，content 为用户编辑版本 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 从 writing-pipeline §一 拆分独立 |
