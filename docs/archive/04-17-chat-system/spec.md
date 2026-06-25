# Spec: 对话系统

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.5.5
> 关联: ide-workspace §四

---

## 目标

持久化存储写作过程中所有 AI 交互记录——包括管线生成、审查反馈、AI 建议等，以 session_id 分组管理，支持分页回溯查看和虚拟滚动。对话历史是作者回顾创作决策过程的关键信息源。

## 非目标

- 不做对话的全文搜索（使用全局搜索间接覆盖）
- 不做对话的导出为外部格式（v0.7）
- 不做对话的 AI 摘要/分析（v0.7）

---

## 一、数据模型

### 1.1 DDL

```sql
CREATE TABLE IF NOT EXISTS chat_logs (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    session_id TEXT NOT NULL,          -- 会话分组
    agent TEXT NOT NULL,               -- Agent 名称
    type TEXT NOT NULL,                -- generation | review | suggestion | system
    role TEXT NOT NULL,                -- user | assistant | system
    content TEXT NOT NULL,
    detail TEXT DEFAULT '',            -- 扩展信息 JSON
    timestamp INTEGER NOT NULL,
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_chat_logs_novel_session
    ON chat_logs(novel_id, session_id, timestamp);
```

### 1.2 用户故事

- 作为作者，我想要回溯之前与 AI 的对话，以便回顾创作讨论和决策过程
- 作为作者，我想要按 session 分组查看对话，以便快速定位特定创作阶段的对话

### 1.3 API

```
GET    /api/chat/{novel_id}/sessions                     — 列出所有 session
GET    /api/chat/{novel_id}/sessions/{session_id}        — 获取 session 对话（分页）
GET    /api/chat/{novel_id}/sessions/{session_id}?before={timestamp}&limit=20 — 分页加载
POST   /api/chat/{novel_id}/sessions                     — 创建新 session
DELETE /api/chat/{novel_id}/sessions/{session_id}        — 删除 session
```

**session 列表响应**:
```json
{
  "sessions": [
    {
      "session_id": "sess_001",
      "type": "chapter_writing",
      "started_at": 1719123456,
      "last_message_at": 1719127890,
      "message_count": 15,
      "summary": "第3章：断崖对峙"
    }
  ]
}
```

---

## 二、Session 分组

### 2.1 Session 类型

| Session 类型 | 触发时机 | 分组依据 |
|-------------|---------|---------|
| `outline_design` | 总纲设计 7 步管线 | novel_id + 同一轮生成 |
| `chapter_writing` | 章节写作 10 步管线 | novel_id + 同一章 |
| `chapter_review` | 章节审查修正 | novel_id + 同一章 |
| `arc_suggestion` | 弧光 AI 建议 | novel_id + 角色 |
| `foreshadow_plan` | 伏笔播种计划 | novel_id + 同一轮 |
| `free_chat` | 用户自由问答 | novel_id + 时间段 |

### 2.2 验收标准

- [ ] session_id 正确分组
- [ ] 不同类型的 session 不混淆
- [ ] session 列表按 last_message_at 倒序

---

## 三、前端

### 3.1 ChatHistory 面板（右侧面板集成）

- 时间倒序列表，每项显示：时间 + 类型 + 前 80 字摘要
- 点击展开完整会话内容
- 分页加载（每页 20 条）
- 虚拟滚动（vue-virtual-scroller）

### 3.2 ChatDetail 视图

- 聊天气泡风格（user 右对齐 / assistant 左对齐）
- 支持 Markdown 渲染
- 显示时间戳和 Agent 名称

### 验收标准

- [ ] ChatHistory 面板分页加载正常
- [ ] 虚拟滚动在 1000+ 条记录时流畅
- [ ] 聊天气泡风格正确区分 user/assistant

---

## 四、影响范围

| 文件 | 变更 |
|------|------|
| `backend/infrastructure/persistence/schema/writing.sql` | chat_logs 表（已存在，需加 session_id/role 字段） |
| `backend/interfaces/api/v1/chat.py` | **新增** 对话路由 |
| `frontend/src/components/chat/ChatHistory.vue` | **新增** 对话历史面板 |
| `frontend/src/views/chat/ChatDetail.vue` | **新增** 对话详情视图 |

---

## 五、风险

| 风险 | 对策 |
|------|------|
| 对话日志数据量大导致查询慢 | 索引 (novel_id, session_id, timestamp) + 分页 |
| 长时间使用后 SQLite 膨胀 | 定期清理 N 天前的旧 session（可配置） |
| 对话内容包含敏感信息 | 不记录 API Key、不记录完整上下文 hunk |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：对话系统独立 spec |
