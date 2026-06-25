# Spec: 提示词管理系统 (CPMS)

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.2.11
> 关联: outline-design §二 | chapter-writing §二 | review-system §一

---

## 目标

建立 80+ 个提示词节点的集中管理系统——覆盖 system/design/voice/prose/beat/review 六类，支持 `{var}` 变量插值、version 追踪、按类别查询和 CRUD。CPMS 是 AI 管线的提示词中枢，所有管线的 LLM 调用均从此取用提示词模板。

## 非目标

- 不做提示词的 A/B 测试/效果对比（v0.7）
- 不做提示词的社区共享（v0.7）
- 不做提示词的自动优化（v0.7）

---

## 一、提示词模型

### 1.1 节点分类

| 类别 | 数量 | 用途 | 可编辑性 |
|------|------|------|---------|
| system | 5 | 设定 AI 角色和行为边界 | 高级用户可编辑 |
| design | 15 | 总纲设计的创意引导 | 高级用户可编辑 |
| voice | 10 | 控制文风特征 | 可编辑 |
| prose | 8 | 正文生成的核心指令 | 可编辑 |
| beat | 12 | 节拍分配策略 | 高级用户可编辑 |
| review | 30+ | 审查维度和标准（每维 5+ 节点） | 高级用户可编辑 |

### 1.2 节点结构

```json
{
  "id": "prompt_design_core_idea",
  "category": "design",
  "name": "核心创意生成",
  "version": 1,
  "template": "你是一个{universe_style}世界观下的故事架构师。基于以下信息生成一句话核心创意：\n\n标题: {title}\n世界观摘要: {world_summary}\n题材禁忌: {taboos}\n\n输出:",
  "variables": ["universe_style", "title", "world_summary", "taboos"],
  "description": "总纲设计第 1 步：从标题展开一句话核心创意",
  "created_at": "2026-06-23T00:00:00Z",
  "updated_at": "2026-06-23T00:00:00Z"
}
```

### 1.3 变量插值

模板中使用 `{var_name}` 引用上下文变量，调用时动态替换。

**安全约束**:
- 变量值不可包含模板语法（防止二次插值）
- 未提供值的变量抛出错误，不使用默认值（防止静默错误）
- 变量值可包含 Markdown，不做转义

### 1.4 用户故事

- 作为高级作者，我想要自定义提示词模板，以便让 AI 输出更贴合创作风格
- 作为开发者，我想要提示词集中管理 + 版本追踪，以便审计提示词变更

### 1.5 API

```
GET    /api/cpms/prompts                          — 列出所有提示词
GET    /api/cpms/prompts?category=design          — 按类别过滤
GET    /api/cpms/prompts/{id}                     — 获取单个提示词
POST   /api/cpms/prompts                          — 创建自定义提示词
PUT    /api/cpms/prompts/{id}                     — 更新提示词（version 自动递增）
DELETE /api/cpms/prompts/{id}                     — 删除自定义提示词（系统预置不可删除）
POST   /api/cpms/render                           — 渲染提示词（变量插值）
GET    /api/cpms/prompts/{id}/history             — 获取版本历史
```

---

## 二、Version 追踪

### 2.1 版本规则

- 每次 PUT 更新自动递增 version
- 旧版本不删除，保留在 JSON history 字段
- 渲染时默认使用最新版本，但可指定 `?version=N`

### 2.2 验收标准

- [ ] PUT 更新后 version 自动递增
- [ ] GET /{id}/history 返回所有历史版本
- [ ] 渲染时可指定版本号

---

## 三、提示词存储

### 3.1 存储方式

系统预置提示词存储在 `backend/infrastructure/ai/cpms/` 目录下，按类别分文件（YAML 格式）：

```
cpms/
├── system.yaml      (5 节点)
├── design.yaml      (15 节点)
├── voice.yaml       (10 节点)
├── prose.yaml       (8 节点)
├── beat.yaml        (12 节点)
└── review.yaml      (30+ 节点)
```

用户自定义提示词存储在 SQLite `cpms_nodes` 表中。

### 3.2 加载优先级

1. 系统预置 YAML（不可删除）
2. 用户自定义（可覆盖同 id 的预置模板）

### 验收标准

- [ ] 系统预置提示词正确加载
- [ ] 按类别 API 过滤正确
- [ ] 自定义提示词优先级高于预置

---

## 四、影响范围

| 文件 | 变更 |
|------|------|
| `backend/infrastructure/ai/cpms/` | 80+ YAML 提示词文件 |
| `backend/interfaces/api/v1/cpms.py` | **新增** 提示词管理路由 |
| `backend/engine/context/builder.py` | 集成 cpms 渲染器 |
| `frontend/src/views/cpms/CpmsManager.vue` | **新增** 提示词管理视图 |

---

## 五、风险

| 风险 | 对策 |
|------|------|
| 用户修改提示词导致管线不稳定 | 版本追踪 + 系统预置不可删除 + 一键恢复默认 |
| 变量插值错误导致提示词语义破坏 | 渲染端点做变量完整性和格式校验 |
| 提示词模板泄露敏感信息 | 变量来源明确标注，禁止硬编码密钥 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：CPMS 独立 spec |
