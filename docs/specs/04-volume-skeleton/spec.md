# Spec: 分卷骨架

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.2.5
> 关联: outline-design §一 | foreshadow-system | character-arc
> 来源: 从 writing-pipeline §二 拆分独立

---

## 目标

基于总纲生成五卷骨架结构——每卷独立主题句、章节序列、高潮收尾和卷间衔接钩子，支持拖拽排序章节、角色分配矩阵、卷间主题演进校验。分卷骨架是总纲到章节写作的中继层。

## 非目标

- 不做不以五卷为单位的灵活分卷数（v0.6 固定五卷模型）
- 不做分卷分支/平行叙事（v0.7）
- 不做分卷级别的版本对比（v0.7）

---

## 一、分卷骨架数据模型

### 1.1 DDL

```sql
CREATE TABLE IF NOT EXISTS volume_skeletons (
    id TEXT PRIMARY KEY,
    novel_id TEXT NOT NULL,
    volume_number INTEGER NOT NULL,
    theme TEXT NOT NULL DEFAULT '',           -- 卷主题句
    parts_data TEXT NOT NULL DEFAULT '[]',    -- JSON: [{part, title, chapters: []}]
    chapter_sequence TEXT NOT NULL DEFAULT '[]', -- JSON: [{chapter_num, title, hook_end, position_index}]
    hook_end TEXT NOT NULL DEFAULT '',        -- 结尾钩子（衔接下一卷）
    created_at TEXT,
    updated_at TEXT,
    UNIQUE (novel_id, volume_number),
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
);
```

### 1.2 章节-角色映射

```sql
CREATE TABLE IF NOT EXISTS chapter_cast (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    novel_id TEXT NOT NULL,
    volume INTEGER NOT NULL,
    chapter INTEGER NOT NULL,
    character_name TEXT NOT NULL,
    role TEXT DEFAULT '',                    -- 主角/配角/背景/未出场
    notes TEXT DEFAULT '',
    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
    UNIQUE(novel_id, volume, chapter, character_name)
);
```

### 1.3 用户故事

- 作为作者，我希望 AI 根据总纲生成五卷骨架，以便在开写前有清晰路线图
- 作为作者，我希望拖拽排序章节，以便灵活调整叙事节奏
- 作为作者，我希望以矩阵形式管理每章角色出场，以便控制角色戏份分布
- 作为作者，我希望卷间主题演进自动校验，以便发现结构性问题

### 1.4 API

```
POST   /api/writing/{novel_id}/volume/{n}/generate     — AI 生成分卷骨架
GET    /api/writing/{novel_id}/volume/{n}              — 获取分卷
PUT    /api/writing/{novel_id}/volume/{n}              — 保存编辑
GET    /api/writing/{novel_id}/volumes                 — 列出所有分卷
PUT    /api/writing/{novel_id}/volume/{n}/sort         — 更新章节排序（拖拽后）
POST   /api/writing/{novel_id}/volume/{n}/cast-assign  — AI 生成角色分配建议
GET    /api/writing/{novel_id}/volume/{n}/cast         — 获取角色分配矩阵
PUT    /api/writing/{novel_id}/volume/{n}/cast         — 更新角色分配
```

**sort 请求体**:
```json
{
  "chapter_sequence": [
    {"chapter_num": 1, "position_index": 0},
    {"chapter_num": 3, "position_index": 1},
    {"chapter_num": 2, "position_index": 2}
  ]
}
```

---

## 二、拖拽排序

### 2.1 功能

- 前端 ChapterSequence 列表支持 drag & drop
- 释放后 `position_index` 重新计算并 PUT sort 端点
- 排序变更触发弧光章号一致性重新验证（参见 character-arc spec）

### 2.2 验收标准

- [ ] 章节拖拽排序后 position_index 正确更新
- [ ] 排序变更持久化到 volume_skeletons.chapter_sequence
- [ ] 拖拽排序前端流畅（≤ 100 章列表无卡顿）

---

## 三、角色分配矩阵

### 3.1 功能

- 矩阵行 = 角色，列 = 本卷章节
- 单元格开关：绿色 = 出场（role 非空），灰色 = 不出场
- 点击切换 role 状态
- 实时更新：章节出场角色计数、角色出场章节分布
- 主要角色连续多章未出场时标记提醒

### 3.2 验收标准

- [ ] 矩阵开关交互正常（点击切换 role）
- [ ] 行列计数实时更新
- [ ] 主要角色长期未出场时黄色提醒
- [ ] AI 角色分配建议可一键应用

---

## 四、卷间主题演进校验

### 4.1 校验规则

| 校验项 | 规则 | 不通过后果 |
|--------|------|-----------|
| 独立主题句 | 每卷 theme 非空且各卷不重复 | 标红提示 |
| 结尾钩子链 | 卷 N 的 hook_end 与卷 N+1 的 theme 逻辑衔接 | 标黄警告 |
| 高潮分布 | 每卷至少 1 个高潮章 | 标黄警告 |

### 4.2 验收标准

- [ ] 主题句为空时标红
- [ ] 相邻卷主题重复时标红
- [ ] hook_end 为空时标黄
- [ ] 无高潮章时标黄

---

## 五、前端

- **VolumeDesignView**：卷主题 + 部/章序列 + 拖拽排序 + 主题校验结果
- **CastAssignView**：角色分配矩阵（行=角色，列=章节，单元格=开关）

### 验收标准

- [ ] VolumeDesignView 正确渲染卷/部/章三级结构
- [ ] 拖拽排序可用且持久化
- [ ] 主题演进校验结果实时显示
- [ ] CastAssignView 矩阵正常渲染，开关交互正常

---

## 六、影响范围

| 文件 | 变更 |
|------|------|
| `backend/interfaces/api/v1/writing.py` | 分卷 CRUD + sort + cast 路由 |
| `backend/engine/services/volume_validator.py` | **新增** 卷间主题演进校验 |
| `backend/infrastructure/persistence/schema/writing.sql` | volume_skeletons + chapter_cast 表（已存在） |
| `frontend/src/views/writing/VolumeDesignView.vue` | 分卷设计视图 |
| `frontend/src/views/writing/CastAssignView.vue` | 角色分配矩阵视图 |

---

## 七、风险

| 风险 | 对策 |
|------|------|
| 分卷骨架与总纲 volumes_data 不一致 | 生成时以总纲 volumes_data 为基准，用户手动偏离后标黄 |
| 章节拖拽排序后弧光事件章号漂移 | 排序变更自动触发弧光章号重新验证 |
| 角色矩阵列数过多（>50 章） | 横向滚动 + 固定角色名列 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 从 writing-pipeline §二 拆分独立 |
