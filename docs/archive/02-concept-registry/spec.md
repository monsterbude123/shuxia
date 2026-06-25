# Spec: 概念注册表与术语红线系统

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 来源: 万古余烬 `S10_概念注册表.yaml` + skill-novel-engine §7 协议式扩展架构
> 关联: PRD §3.3 术语红线扫描 | skill-novel-engine check.py 三层数据源

---

## 目标

建立亚文化包的机器可读概念注册表（YAML），为所有引擎工具提供权威词典。每个概念有唯一 canonical 定义、废弃别名映射、血缘追踪、关联图谱。check.py 通过注册表实现"类型系统"级别的术语违规检测。

## 非目标

- 不自动生成概念定义（v0.6 人工维护，v0.7+ 可 AI 辅助建议）
- 不做概念间关系的自动推理推导（v0.7+）
- 不做跨亚文化包的概念共享（每个包独立注册表）

---

## 一、概念注册表数据模型

### 1.1 YAML Schema

```yaml
# S10_概念注册表.yaml — 机器可读权威词典
concepts:
  {概念名}:
    provenance: author_seed | worldbuilding | constitutional | experimental_{id}
    category: character | worldbuilding | principle | technique | equipment | plot_item
    canonical: "{一句话规范定义}"
    defined_in: {定义来源文档相对路径}
    keywords: [检索关键词列表]
    deprecated_aliases: [废弃别名列表]
    related: [关联概念列表]
```

### 1.2 字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| `provenance` | ✅ | 概念来源：`author_seed`(作者种子)/`worldbuilding`(世界观推导)/`constitutional`(宪法公理)/`experimental_{id}`(实验编号) |
| `category` | ✅ | 分类：character/worldbuilding/principle/technique/equipment/plot_item |
| `canonical` | ✅ | 一条句子内的规范定义，不可有歧义 |
| `defined_in` | ✅ | 定义来源文档的相对路径 |
| `keywords` | ✅ | 用于模糊搜索的别名列表 |
| `deprecated_aliases` | ⚪ | 被术语红线系统检测的废弃词列表 |
| `related` | ⚪ | 关联概念，用于涟漪传播的依赖图 |

### 1.3 血缘追踪

通过 `provenance` 字段支持：
- `author_seed` → 作者原始灵感，受艺术种子保护原则约束，不可被 AI 修改
- `worldbuilding` → 世界观推导，可被修订但需记录推导链
- `constitutional` → 宪法公理，修改需启动修宪流程
- `experimental_{id}` → 实验编号，可追溯创意吸收历史（如实验2512）

---

## 二、术语红线检测

### 2.1 check.py 三层数据源

```
check.py 扫描项目文件
  │
  ├─ ① S10_概念注册表.yaml  →  词典(废弃别名映射 + 违规分类)
  │    每个概念的 deprecated_aliases 列表
  │
  ├─ ② skf.yaml              →  项目配置(content_root + exclude)
  │    排除不需要扫描的目录
  │
  └─ ③ AGENTS.md §术语红线    →  补充规则(纯文本解析)
      全局术语约定，如"禁止使用现代科技词汇"
```

### 2.2 违规分拣规则

| # | 分拣规则 | 优先级 | 示例 |
|----|---------|--------|------|
| R1 | 标点引号豁免：`"..."` `「...」` `'...'` 内不检 | 最高 | `"杀毒软件"` = 豁免 |
| R2 | 代码块豁免：` ``` ` 和行内代码 `` ` `` 内不检 | 最高 | `` `SOP` `` = 豁免 |
| R3 | 废弃别名匹配 = 违规 | 中 | `调取监控` → 命中严峰.deprecated_aliases |
| R4 | 正则模式匹配（未注册别名） | 最低 | `算法[判定|判断|标记]` → 命中 |

### 2.3 白名单机制

通过 `skf.yaml` 配置：

```yaml
# skf.yaml
content_root: "创作正文"
exclude:
  - "归档/"
  - "*.db"
  - "*.py"
whitelist_terms:
  - "算法工程师"     # 陆之一的凡人身份标签
  - "数据库系统"     # 绝灵之地技术语境
```

---

## 三、概念间依赖图

### 3.1 通过 `related` 字段构建

```
林岳 ──related──→ 严峰 ──related──→ 万象宗
  │                  │
  ├──→ 清洗司        ├──→ 巡道司
  ├──→ 凝丹境        └──→ 罗盘
  └──→ 天地夺灵大阵

概念注册表 → related 字段 → 涟漪传播引擎的依赖图节点
```

### 3.2 涟漪传播依赖

当修改某个概念的 `canonical` 字段时：
1. 遍历 `related` → 找到受影响概念
2. 递归查询 → 构建影响树
3. 按四层架构分层 → L0(宪法)→L1(协议)→L2(表示)→L3(会话)
4. 输出受影响实体清单 + 严重度

---

## 四、API 端点

```
GET  /api/packages/{pkg_id}/concepts            — 列出所有注册概念
GET  /api/packages/{pkg_id}/concepts/{name}     — 获取单个概念
PUT  /api/packages/{pkg_id}/concepts/{name}     — 更新概念
POST /api/packages/{pkg_id}/concepts             — 创建新概念
DELETE /api/packages/{pkg_id}/concepts/{name}    — 删除概念
POST /api/packages/{pkg_id}/concepts/validate    — 校验概念一致性
```

### 校验端点响应

```json
{
  "orphan_concepts": ["概念X引用'概念Y'但Y未注册"],
  "duplicate_canonicals": ["概念A和概念B的canonical定义重复度>90%"],
  "broken_refs": ["概念Z的defined_in指向不存在的文件"],
  "alias_conflicts": ["概念M的keyword与概念N的canonical冲突"]
}
```

---

## 五、前端

### 5.1 概念注册表面板

- **ConceptRegistryPanel** 组件：可搜索表格
  - 列：名称 / 分类 / provenance / canonical(截断) / deprecated_aliases数 / related数
  - 行点击展开详细卡片
- 创建/编辑对话框：
  - 表单字段与 YAML Schema 一一对应
  - deprecated_aliases 为标签输入（回车添加）
  - related 为搜索选择器（搜索已有概念）

### 5.2 术语红线面板

- **TermRedlinePanel** 组件：
  - 触发扫描按钮 → 调用 check.py 后端封装
  - 结果展示：违规总数 / 按概念分组 / 命中上下文（前后30字高亮）
  - 点击违规项 → 跳转到对应文档编辑

### 验收标准

- [ ] 概念注册表 YAML 可导入/导出/编辑
- [ ] 术语红线扫描通过 check.py 三层数据源
- [ ] 废弃别名匹配 100% 准确（无假阳性/假阴性）
- [ ] 标点引号豁免规则正确
- [ ] 概念校验端点返回 orphan/duplicate/broken_ref/alias_conflict
- [ ] 涟漪传播依赖图可从概念 related 字段自动构建

---

## 六、影响范围

| 文件 | 变更 |
|------|------|
| `backend/subculture/routers/concepts.py` | **新增** 概念 CRUD + 校验路由 |
| `backend/subculture/services/concept_registry.py` | **新增** 概念注册表服务 |
| `backend/subculture/services/term_redline.py` | 重构为三层数据源架构 |
| `frontend/src/components/package/ConceptRegistryPanel.vue` | **新增** |
| `frontend/src/components/package/TermRedlinePanel.vue` | **新增** |
| `docs/specs/term-redline-accuracy.md` | 更新为三层数据源版本 |

---

## 七、变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从万古余烬 S10 概念注册表 + skill-novel-engine §7 提取 |
