# Spec: 小说管理

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.2.1
> 关联: dimension-management §三 映射预览

---

## 目标

提供小说项目的完整生命周期管理——通过三步向导创建小说（选题材包→选亚文化包→填写标题），支持小说 CRUD、设置修改和 world_info 维度化映射预览。小说是创作管线的根节点，所有下游产出（总纲/分卷/章节）均挂载于小说之下。

## 非目标

- 不做小说间数据迁移/合并（v0.7）
- 不做小说模板/克隆（v0.7）
- 不做批量删除/归档（v0.7）
- 不做小说级别的权限管理（本地单用户）

---

## 一、小说 CRUD

### 1.1 数据模型

```sql
-- novels 表 (writing.sql)
CREATE TABLE IF NOT EXISTS novels (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    subculture_package_id TEXT NOT NULL,
    genre_pack_id TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'draft',      -- draft | planning | writing | completed
    taboos TEXT NOT NULL DEFAULT '[]',         -- JSON [约束规则]，从亚文化包 meta 文档导入
    style_convention TEXT NOT NULL DEFAULT '{}', -- JSON {style, tone, pov, ...}
    characters TEXT NOT NULL DEFAULT '[]',       -- JSON [{name, description, traits}]
    world_info TEXT NOT NULL DEFAULT '{}',       -- JSON {category: [{title, summary, keywords}]}
    foreshadows TEXT NOT NULL DEFAULT '[]',      -- JSON [{description, planted_chapter, ...}]
    review_rules TEXT NOT NULL DEFAULT '[]',     -- JSON [审查规则]
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (subculture_package_id) REFERENCES packages(id)
);
```

**约束**:
- `title` 不可为空（API 层校验）
- `subculture_package_id` 必须指向已导入的亚文化包（外键约束）
- `status` 状态机: draft → planning → writing → completed（单向，不可逆跳）

### 1.2 用户故事

- 作为作者，我希望通过三步向导快速创建小说项目，以便立即进入创作
- 作为作者，我希望查看和编辑已有小说的基本信息，以便管理多个作品
- 作为作者，我希望删除不再需要的小说项目，以便保持工作区整洁

### 1.3 API

```
POST   /api/novels                    — 创建小说（含三步表单数据）
GET    /api/novels                    — 列出所有小说
GET    /api/novels/{novel_id}         — 获取小说详情
PUT    /api/novels/{novel_id}         — 更新小说设置
DELETE /api/novels/{novel_id}         — 删除小说（级联删除所有关联数据）
```

**创建请求体**:
```json
{
  "title": "万古余烬",
  "subculture_package_id": "pkg_001",
  "genre_pack_id": "xuanhuan"
}
```

**创建流程**:
1. 系统校验 `subculture_package_id` 存在
2. 从亚文化包导入 taboos / style_convention / characters / world_info / review_rules 到 novels 表
3. 初始化 status = 'draft'
4. 触发总纲设计就绪状态

### 1.4 前端

- **NovelManage** 小说列表视图：卡片网格 + 新建按钮
- **NovelCreateWizard** 三步创建弹窗：
  - Step 1: 题材包选择（展示禁忌表/文风公约/反模式摘要）
  - Step 2: 亚文化包选择（展示映射预览面板，参见 §二）
  - Step 3: 填写标题 + 简介
- **NovelSettings** 小说设置面板：标题编辑、状态切换、删除（二次确认）

### 验收标准

- [ ] 三步创建表单可完整走通，校验失败有明确提示
- [ ] 创建后 novels 表正确导入 taboos/style_convention/world_info
- [ ] 列表/详情/更新/删除 API 全通过
- [ ] 删除小说后所有级联数据（outlines/chapters/arcs 等）同步清除
- [ ] title 为空的请求返回 422

---

## 二、映射预览

### 2.1 功能描述

在小说创建 Step 2（选择亚文化包）时，展开映射预览面板，展示选定亚文化包将被怎样映射到小说上下文。

**预览内容**（参见 dimension-management §三）:

| 映射项 | 数据源 | 展示方式 |
|--------|--------|---------|
| 世界观规则 | dimensions + category=physics/faction 文档 | 按维度分组卡片 |
| 角色种子 | category=character 文档 | 角色卡片列表 |
| 剧情种子 | category=plot 文档 | storyline 骨架摘要 |
| 文化禁忌 | taboos 列表 | 红色标签 |
| 文风约定 | style_convention | 文本块 |
| 审查规则 | review_rules | 折叠面板 |

### 2.2 API

复用 `GET /api/packages/{pkg_id}/preview`（dimension-management §三），无需新增端点。

### 验收标准

- [ ] 创建小说 Step 2 中，选择亚文化包后映射预览可展开
- [ ] 预览面板展示六类映射内容（调用 GET /packages/{pkg_id}/preview）
- [ ] world_info 按维度 key 正确分组

---

## 三、题材包选择联动

### 3.1 功能描述

小说创建 Step 1 选择题材包后，系统展示该题材的禁忌表摘要、文风公约摘要、反模式指南摘要，并在后续写作中生效。

### 3.2 联动逻辑

1. 用户选择题材包 → 前端调用 `GET /api/genre-packs/{gp_id}` 获取详情（参见 genre-packs spec）
2. 展示摘要信息，用户确认后进入 Step 2
3. 创建小说时 `genre_pack_id` 写入 novels 表
4. 上下文引擎 T0 层加载该题材包的 taboos 作为硬约束

### 验收标准

- [ ] 题材包列表从 genre-packs 配置加载
- [ ] 选择题材包后摘要面板实时更新
- [ ] 创建小说后 genre_pack_id 正确写入

---

## 四、影响范围

| 文件 | 变更 |
|------|------|
| `backend/interfaces/api/v1/novels.py` | 新增 novels CRUD 路由 |
| `backend/infrastructure/persistence/schema/writing.sql` | novels 表 DDL（已存在，需验证字段对齐） |
| `frontend/src/api/novels.ts` | 新增 novels API 调用 |
| `frontend/src/views/writing/NovelManage.vue` | 小说列表视图 |
| `frontend/src/views/writing/NovelCreateWizard.vue` | **新增** 三步创建弹窗 |
| `frontend/src/views/writing/NovelSettings.vue` | **新增** 小说设置面板 |

---

## 五、风险

| 风险 | 对策 |
|------|------|
| novels 表现有字段与三层映射需求不对齐 | 创建时从 packages 表 JOIN 查询亚文化包数据，不做字段冗余 |
| 删除小说级联数据量大（SQLite 无原生 CASCADE 优化） | 业务层逐表 DELETE + 文件系统清理，加事务保护 |
| 映射预览数据量大导致弹窗卡顿 | 摘要截断（每项 ≤ 200 字），前端懒加载 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 PRD §3.2.1 和 dimension-management §三 提取需求 |
