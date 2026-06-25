# Spec: 题材包系统

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.5.3、§3.6.2
> 关联: novel-management §三 | context-engine §T0

---

## 目标

提供题材包配置管理系统——4 预置题材包（玄幻/都市/言情/科幻）的 YAML 格式管理，每包包含禁忌表/文风公约/反模式指南，支持题材包 CRUD 和市集工作流（创作→审核→上架→下载）。题材包是写作管线的第一层硬约束。

## 非目标

- 不做题材包市集的完整后端实现（v2.0，当前仅定义接口和流程）
- 不做题材包的 AI 自动生成（v0.7）
- 不做跨题材混合包（v0.7）

---

## 一、YAML Schema

### 1.1 题材包结构

```yaml
# base/xuanhuan.yaml — 玄幻题材包
id: xuanhuan
name: 玄幻
version: "1.0.0"
description: 东方修真/玄幻类长篇小说的创作规范

# 1. 禁忌表（T0 硬约束）
taboos:
  - 禁止出现现代科技产品名称（手机/电脑/汽车）
  - 禁止出现现代政治/社会术语
  - 禁止出现西方奇幻体系术语（魔法/精灵/龙骑士）

# 2. 文风公约
style_convention:
  tone: "冷峻工业风"         # 整体基调
  pov: "第三人称有限视角"      # 视角
  pacing: "张弛有度"           # 节奏
  detail_level: "打斗详细/日常简练"  # 描写密度
  dialogue_ratio: 0.35        # 对白占比

# 3. 反模式指南
anti_guidelines:
  - name: "废柴逆袭模板化"
    description: "开局废柴捡到金手指"
    severity: "high"
  - name: "战力通货膨胀"
    description: "后期战力体系崩溃"
    severity: "high"
  - name: "工具人配角"
    description: "配角仅为主角服务，无独立动机"
    severity: "medium"

# 4. 角色模型（可选）
character_models:
  protagonist:
    arcs: ["growth", "redemption"]
    forbidden_arcs: ["flat"]
  antagonist:
    arcs: ["fall"]
  supporting:
    arcs: ["growth", "flat", "fall"]
```

### 1.2 4 预置题材包

| ID | 名称 | 特色约束 |
|----|------|---------|
| `xuanhuan` | 玄幻 | 禁止现代词汇 + 战力体系约束 |
| `dushi` | 都市 | 禁止修真术语 + 现实社会逻辑约束 |
| `romance` | 言情 | 情感发展节拍约束 + 角色关系网络 |
| `scifi` | 科幻 | 科技设定自洽约束 + 硬科幻规范 |

### 1.3 用户故事

- 作为作者，我想要选择适合创作类型的题材包，以便 AI 自动遵守类型规则
- 作为题材创作者，我想要发布自定义题材包，以便分享给社区
- 作为审核者，我想要检查提交的题材包完整性

### 1.4 API

```
GET    /api/genre-packs                          — 列出所有题材包
GET    /api/genre-packs/{id}                     — 获取题材包详情
POST   /api/genre-packs                          — 创建自定义题材包
PUT    /api/genre-packs/{id}                     — 更新题材包
DELETE /api/genre-packs/{id}                     — 删除自定义题材包
POST   /api/genre-packs/{id}/validate            — 验证题材包完整性
POST   /api/genre-packs/{id}/submit              — 提交到市集（v2.0）
```

---

## 二、题材包 CRUD

### 2.1 实现

系统预置题材包存储在 `config/genre_packs/` YAML 文件：

```
config/genre_packs/
├── base/
│   ├── xuanhuan.yaml
│   ├── dushi.yaml
│   ├── romance.yaml
│   └── scifi.yaml
└── custom/
    └── (用户自建)
```

### 2.2 约束

- 预置题材包不可删除
- 用户可基于预置题材包创建副本修改
- 题材包 ID 全局唯一（校验重复）

### 验收标准

- [ ] 4 个预置题材包完整加载
- [ ] 自定义题材包 CRUD 正常
- [ ] 预置题材包不可删除
- [ ] ID 重复校验生效

---

## 三、市集工作流（v2.0 接口定义）

### 3.1 工作流（当前仅定义 API 接口）

```
创作者本地上传 ──→ 自动验证（完整性）──→ 提交审核
                                            │
                                            ▼
                                    人工审核（审核者）
                                       ├──→ 通过 → 上架
                                       └──→ 驳回 → 返回创作者（附原因）
```

### 3.2 API（v2.0 预留）

```
POST   /api/marketplace/submissions            — 创作者提交题材包
GET    /api/marketplace/submissions            — 审核者查看提交列表
PUT    /api/marketplace/submissions/{id}/approve — 审核通过
PUT    /api/marketplace/submissions/{id}/reject  — 审核驳回
GET    /api/marketplace/packs                  — 浏览市集题材包
POST   /api/marketplace/packs/{id}/download    — 下载题材包
```

### 3.3 验收标准（v2.0 时验证）

- [ ] 创作者可提交题材包到市集
- [ ] 审核者可查看/通过/驳回提交
- [ ] 用户可浏览和下载市集题材包

---

## 四、与上下文引擎的集成

### 4.1 T0 硬约束加载

小说创建时选择题材包 → novels.genre_pack_id 写入 → 上下文引擎 T0 层加载该题材的 taboos（参见 context-engine §二）。

### 验收标准

- [ ] 上下文引擎正确加载题材包 taboos 作为 T0 约束
- [ ] 切换小说时 T0 约束随题材包切换

---

## 五、影响范围

| 文件 | 变更 |
|------|------|
| `config/genre_packs/base/*.yaml` | 4 预置题材包配置 |
| `backend/interfaces/api/v1/genre_packs.py` | **新增** 题材包路由 |
| `backend/engine/services/genre_pack_service.py` | **新增** 题材包加载/验证 |
| `backend/engine/context/builder.py` | T0 层加载题材 taboos |
| `frontend/src/views/genre/GenrePackManager.vue` | **新增** 题材包管理视图 |

---

## 六、风险

| 风险 | 对策 |
|------|------|
| taboos 过于严格导致 AI 无法生成 | 作者可标记 exemptions 豁免特定 taboos |
| 题材包 YAML 格式复杂 | 提供 Web UI 表单编辑，非手写 YAML |
| 市集审核人力成本高 | 自动验证覆盖完整性检查 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：题材包系统独立 spec |
