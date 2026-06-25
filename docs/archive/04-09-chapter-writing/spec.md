# Spec: 章节写作

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.2.3
> 关联: context-engine | review-system | chapter-plan | foreshadow-system

---

## 目标

提供 10 步 AI 管线驱动的章节写作流程——从门禁检查到上下文构建、节拍分析、伏笔注入、文风匹配、正文生成、多维审查到最多 5 轮修正循环，支持 SSE 流式输出、LangGraph Checkpoint 断点续写、DOC SYNC GATE。这是写作管线的执行层（不同于 outline-design 的设计层）。

## 非目标

- 不做全自动连续多章生成（ADR-102 分步迭代）
- 不做章节正文版本对比/diff（v0.7）
- 不做多章节并行生成（v0.7）

---

## 一、章节数据模型

### 1.1 DDL

```sql
-- chapters 表 (writing.sql)
CREATE TABLE IF NOT EXISTS chapters (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    number INTEGER NOT NULL,                   -- 章号
    title TEXT DEFAULT '',
    scene_description TEXT DEFAULT '',         -- 场景描述
    characters_in_scene TEXT NOT NULL DEFAULT '[]', -- JSON [角色名]
    plan_data TEXT NOT NULL DEFAULT '{}',      -- JSON 8 维模板数据
    status TEXT NOT NULL DEFAULT 'pending',    -- pending | drafting | reviewing | completed
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
    UNIQUE(novel_id, number)
);

-- chapter_drafts 表 (writing.sql)
CREATE TABLE IF NOT EXISTS chapter_drafts (
    id TEXT PRIMARY KEY,
    chapter_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    content TEXT NOT NULL,
    word_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE,
    UNIQUE(chapter_id, version)
);

-- chapter_reviews 表 (writing.sql)
CREATE TABLE IF NOT EXISTS chapter_reviews (
    id TEXT PRIMARY KEY,
    chapter_id TEXT NOT NULL,
    draft_id TEXT,
    passed BOOLEAN NOT NULL,
    overall_score REAL DEFAULT 0.0,            -- 0-100
    dimensions TEXT NOT NULL DEFAULT '{}',     -- JSON {维度名: 得分}
    failed_dimensions TEXT NOT NULL DEFAULT '[]', -- JSON [违规维度名]
    critique TEXT DEFAULT '',
    revision_number INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE,
    FOREIGN KEY (draft_id) REFERENCES chapter_drafts(id)
);
```

### 1.2 用户故事

- 作为作者，我希望 AI 逐章生成正文内容，以便在保持控制的同时提高写作效率
- 作为作者，我希望 AI 在写作前自动加载相关上下文（设定/角色/伏笔），以便写出的内容前后一致
- 作为作者，我希望中断写作后重新打开能继续，以便不丢失进度
- 作为作者，我希望 AI 生成的正文经过审查和自动修正，以便减少手动修改量

### 1.3 API

```
POST   /api/writing/{novel_id}/chapter/{n}/write  — 启动章节写作（SSE 流式）
GET    /api/writing/{novel_id}/chapter/{n}         — 获取章节
GET    /api/writing/{novel_id}/chapter/{n}/drafts  — 获取所有草稿版本
GET    /api/writing/{novel_id}/chapter/{n}/drafts/{version} — 获取特定版本正文
POST   /api/writing/{novel_id}/chapter/{n}/resume  — 从断点恢复写作
```

---

## 二、10 步 AI 管线

### 2.1 管线流程

```
门禁检查(1) → 上下文构建(2) → 节拍分析(3) → 伏笔注入(4)
                                              ↓
                                        文风匹配(5)
                                              ↓
                                        正文生成(6) [SSE 流式]
                                              ↓
                                        多维审查(7)
                                          ↓
                              ┌─ 全部通过 → 定稿(10)
                              │
                              └─ 有未通过 → 修正(8)
                                              ↓
                                        审查(9)
                                          ↓
                              ┌─ 通过 → 定稿(10)
                              └─ 未通过 → 修正(8) ←─ 最多 5 轮
                                              │
                                         5 轮后仍不通过 → 人工接管
```

### 2.2 各步说明

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 门禁检查 | 验证前置条件：总纲已锁定、前一章已完成、章节规划已通过门禁 |
| 2 | 上下文构建 | T0-T3 四层上下文洋葱（参见 context-engine spec） |
| 3 | 节拍分析 | 加载 beat_sheets 表数据，解析本章叙事节拍 |
| 4 | 伏笔注入 | 注入本章应播种/推进/回收的伏笔（参见 foreshadow-system spec） |
| 5 | 文风匹配 | 加载题材包文风公约 + 作者历史文风特征 |
| 6 | 正文生成 | AI 流式生成章节正文，SSE 实时渲染 |
| 7 | 多维审查 | 6 维审查（参见 review-system spec） |
| 8 | 修正 | 基于审查反馈的定向修正 |
| 9 | 再审查 | 修正后重新审查 |
| 10 | 定稿 | 所有审查通过，章节 status=completed |

---

## 三、上下文洋葱调用

### 3.1 T0-T3 加载顺序（参见 context-engine spec）

| 层级 | 名称 | 加载时机 | 内容 |
|------|------|---------|------|
| T0 | 硬约束 | 步骤 2 开始 | taboos + 角色锚点 + 宪法公理 |
| T1 | 触发匹配 | 步骤 2 | load_triggers 匹配文档 |
| T2 | 分类门控 | 步骤 2 | BGE-M3 + ChromaDB 每类独立搜索 |
| T3 | 动态填充 | 步骤 5-6 | 前文摘要/未回收伏笔/弧光进度 |

### 验收标准

- [ ] T0 硬约束正确加载（taboos + 角色锚点）
- [ ] T1 触发匹配正确关联文档
- [ ] T2 分类门控按维度正确搜索
- [ ] T3 动态填充上下文正确注入到生成提示词

---

## 四、断点续写

### 4.1 LangGraph Checkpoint

利用 LangGraph 的 `checkpoint-sqlite` 在每个管线节点完成后自动保存检查点。

**检查点内容**:
- 当前步骤编号
- WriterState 完整快照（16 字段）
- 已完成步骤的输出缓存
- 上下文构建结果

### 4.2 恢复流程

1. 前端 GET `/chapter/{n}` 检查 status
2. 若 status = 'drafting' 或 'reviewing'，展示"恢复写作"按钮
3. 用户点击 → POST `/chapter/{n}/resume`
4. 后端从 LangGraph checkpointer 恢复 State
5. 从上次断点步骤继续

### 验收标准

- [ ] 中断后恢复不丢上下文
- [ ] 恢复后从正确步骤继续
- [ ] 检查点数据损坏时回退到上一个有效检查点

---

## 五、5 轮修正 + 人工接管

### 5.1 修正循环

| 轮次 | 策略 | 触发条件 |
|------|------|---------|
| 1 | 基于 critique 全文重生成 | 首轮审查有未通过项 |
| 2 | 针对性修正（仅修复 failed_dimensions） | 第 1 轮修正后仍不通过 |
| 3 | 降低生成温度 + 针对性修正 | 第 2 轮修正后仍不通过 |
| 4 | 切换 AI Provider（如有备用） | 第 3 轮修正后仍不通过 |
| 5 | 最后一次重试 | 第 4 轮修正后仍不通过 |

### 5.2 人工接管

5 轮后仍未通过：
- 章节 status = 'reviewing'
- 标记为"需人工处理"
- 通知作者手动编辑正文
- 作者编辑后可手动触发再审查

### 验收标准

- [ ] 5 轮修正循环正确计数
- [ ] 每轮修正后审查结果写入 chapter_reviews
- [ ] 5 轮后自动标记 status='reviewing' + 人工接管提示

---

## 六、DOC SYNC GATE

### 6.1 门禁定义

章节定稿时，自动检查：
- 本章对应的 chapter_plan 是否已通过门禁（赢面公式 + 伏笔覆盖度）
- 本章 draft 是否已通过 6 维审查（全部 passed=true）
- 本章的伏笔操作是否已同步到 foreshadows 表

### 验收标准

- [ ] DOC SYNC GATE 三项检查齐全
- [ ] 任何一项不通过则阻止定稿
- [ ] 门禁结果在前端可见

---

## 七、影响范围

| 文件 | 变更 |
|------|------|
| `backend/interfaces/api/v1/writing.py` | 章节写作路由 |
| `backend/engine/graph/chapter_writing_graph.py` | 10 步管线 LangGraph |
| `backend/engine/graph/states.py` | WriterState 16 字段 |
| `backend/engine/services/revision_loop.py` | **新增** 修正循环控制 |
| `backend/infrastructure/persistence/schema/writing.sql` | chapters/chapter_drafts/chapter_reviews 表（已存在） |
| `frontend/src/views/writing/ChapterWritingView.vue` | 章节写作视图（SSE 流式 + 审查结果） |

---

## 八、风险

| 风险 | 对策 |
|------|------|
| 10 步管线 token 消耗大 | 上下文裁剪 + 上一步摘要复用 |
| 修正循环陷入死循环 | 5 轮上限 + 每轮策略变换 |
| 断点数据过大 | LangGraph checkpoint 只存 State，不存完整正文 |
| SSE 流式中断 | 已生成部分写入 chapter_drafts 版本 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：章节写作执行层独立 spec |
