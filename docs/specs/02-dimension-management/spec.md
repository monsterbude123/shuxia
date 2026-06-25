# Spec: 亚文化维度管理与知识映射

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: plan-v0.6 §Phase 1 — P0 沙盒定义层
> 关联: product-overview.md §4.1

---

## 目标

亚文化包从"扁平文档列表"升级为"维度化知识体系"。每个亚文化包拥有独立可 CRUD 的维度定义，在创建小说时提供透明的映射预览。

## 非目标

- 不跨亚文化包共享维度（每个包的维度独立）
- 不做维度的 AI 自动生成（v0.7）
- 不做维度间依赖关系图（v0.7）

---

## 一、维度 CRUD

### 1.1 数据模型

```sql
-- dimensions 表 (subculture.sql)
CREATE TABLE IF NOT EXISTS dimensions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id TEXT NOT NULL,
    key TEXT NOT NULL,               -- 不可变标识: physics/faction/geography/...
    label TEXT NOT NULL,             -- 显示名: "物理法则"
    category TEXT DEFAULT '',        -- 对应文档分类
    description TEXT DEFAULT '',     -- 维度说明
    FOREIGN KEY (package_id) REFERENCES packages(id) ON DELETE CASCADE,
    UNIQUE(package_id, key)
);
```

### 1.2 预置维度（亚文化包导入时自动创建）

| Key | Label | Category |
|-----|-------|----------|
| `physics` | 物理法则 | physics |
| `faction` | 势力版图 | faction |
| `geography` | 地理设定 | geography |
| `culture` | 文化禁忌 | culture |
| `items` | 道具装备 | technique |
| `rules` | 规则体系 | meta |
| `economy` | 经济体系 | economy |
| `characters` | 角色种子 | character |
| `storyline` | 剧情种子 | plot |
| `background` | 背景故事底色 | meta |

### 1.3 API

```
GET    /api/packages/{pkg_id}/dimensions       — 列表
POST   /api/packages/{pkg_id}/dimensions       — 创建
PUT    /api/packages/{pkg_id}/dimensions/{id}  — 更新
DELETE /api/packages/{pkg_id}/dimensions/{id}  — 删除
```

**约束**:
- key 创建后不可修改（409 冲突）
- 删除维度不影响已创建的 Novel（维度已映射到 world_info）
- 预置维度删除时给出二次确认

### 1.4 前端

- **PackageDetailView** 新增"维度管理" Tab
- **DimensionPanel** 组件：表格展示（key/label/category/description）+ 操作列（编辑/删除）
- 创建/编辑对话框：key（创建时必填且不可改）/ label / category（下拉）/ description
- 预置维度删除时弹出二次确认

### 验收标准

- [ ] 维度 CRUD 全生命周期测试通过
- [ ] key 不可变性校验：创建后 PUT 修改 key 返回 409
- [ ] 删除维度后关联的 Novel 不受影响
- [ ] PackageDetailView 三 Tab 正常切换：文档列表 / 维度管理 / 依赖图

---

## 二、文档编辑

### 2.1 API

```
PATCH  /api/packages/{pkg_id}/docs/{file_name}
```

请求体:
```json
{
  "content": "更新后的 Markdown 内容",
  "category": "physics",
  "load_triggers": ["灵气", "灵压", "散逸"]
}
```

### 2.2 前端

- **DocViewerView** 新增编辑模式
- 顶栏切换按钮：阅读 / 编辑
- 编辑模式：Markdown textarea + category 下拉 + load_triggers 标签输入
- 保存后同步更新 ChromaDB embedding

### 验收标准

- [ ] PATCH 端点可更新 content / category / load_triggers
- [ ] 编辑后 ChromaDB 向量自动刷新
- [ ] 编辑模式下 category 和 load_triggers 可独立修改
- [ ] 保存失败时前端有 toast 提示，不吞错

---

## 三、映射预览

### 3.1 目标

创建 Novel 选择亚文化包时，用户可预览包将被怎样映射到小说上下文。

### 3.2 预览内容

| 映射项 | 数据源 | 展示方式 |
|--------|--------|---------|
| 世界观规则 | dimensions + category=physics/faction 文档 | 按维度分组卡片 |
| 角色种子 | category=character 文档 | 角色卡片列表 |
| 剧情种子 | category=plot 文档 | storyline 骨架摘要 |
| 文化禁忌 | taboos 列表 | 红色标签 |
| 文风约定 | style_convention | 文本块 |
| 审查规则 | review_rules | 折叠面板 |

### 3.3 API

```
GET /api/packages/{pkg_id}/preview
```

返回:
```json
{
  "dimensions": [
    {"key": "physics", "label": "物理法则", "doc_count": 3, "summary": "灵气衰减体系..."}
  ],
  "characters": [{"name": "林岳", "traits": ["猎人", "偏执"], "source_doc": "characters/linyue.md"}],
  "plot_seeds": [{"title": "清洗司内鬼线", "source_doc": "plot/traitor.md"}],
  "taboos": ["禁止现代科技词汇", "禁止运气驱动"],
  "style_convention": "冷峻工业风",
  "review_rules": ["术语红线 9 组", "赢面公式验证"]
}
```

### 3.4 前端

- **NovelManage** 创建弹窗：选择亚文化包后展开预览面板
- 预览面板采用折叠卡片布局，每个映射项一张卡片
- "确认创建"按钮在底部，预览内容可滚动

### 验收标准

- [ ] 创建 Novel 弹窗中，选择亚文化包后映射预览可展开
- [ ] 预览面板显示六类映射内容
- [ ] world_info 按维度 key 分组（rules/items/geography/culture/background）

---

## 四、影响范围

| 文件 | 变更 |
|------|------|
| `backend/subculture/models/schemas.py` | 新增 DimensionCreate/Update/DimensionOut |
| `backend/subculture/routers/dimensions.py` | 维度 CRUD 路由 |
| `backend/subculture/routers/documents.py` | 新增 PATCH 编辑端点 |
| `backend/subculture/routers/packages.py` | 映射预览 GET 端点增强 |
| `backend/subculture/services/chroma_store.py` | 文档编辑后重新 embedding |
| `backend/infrastructure/persistence/schema/subculture.sql` | 新增 dimensions 表 |
| `frontend/src/views/PackageDetailView.vue` | 增加维度管理 Tab |
| `frontend/src/components/package/DimensionPanel.vue` | **新增** 维度面板组件 |
| `frontend/src/views/DocViewerView.vue` | 增加编辑模式 |
| `frontend/src/views/writing/NovelManage.vue` | 创建弹窗 + 映射预览 |

### 依赖关系

```
dimensions 表 → dimensions.py 路由 → DimensionPanel 组件 → PackageDetailView Tab
documents PATCH → DocViewerView 编辑模式
mapping preview API → NovelManage 创建弹窗预览
```

---

## 五、风险

| 风险 | 对策 |
|------|------|
| 预置维度覆盖用户自定义维度 | key 唯一索引 + 导入时跳过已存在的 key |
| 文档编辑后 ChromaDB 不同步 | PATCH 成功后同步调用 `add_documents()` 更新向量 |
| 映射预览数据量过大 | 摘要截断（每项 ≤ 200 字），前端懒加载 |

---

## 六、变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 plan-v0.6 Phase 1 提取需求 |
