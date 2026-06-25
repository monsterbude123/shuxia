# 书侠 ShuXia v0.4 全流程贯通实施计划

> 基于 skill-novel-engine v2.0 螺旋门禁模型 · 严格按总纲→分卷→分章逐步编排
> 版本: 0.4 | 日期: 2026-06-23 | 状态: 计划

---

## 一 · 当前阻塞修复（优先级最高）

> 必须先修复才能正常加载页面。

### 1.1 CastView.vue — v-else-if 链断裂

**问题**: 模板中 `v-else-if="viewMode === 'arc'"` 未与前置 `v-if` 形成连续兄弟链。
**原因**: cards 视图模板片段落在 `v-if`/`v-else-if` 兄弟链外部。
**修复**: 将弧光视图和卡片视图统一纳入同一个 `v-if` 条件链。
**影响文件**: `frontend/src/views/writing/CastView.vue` 第 68-100 行区域。

### 1.2 全模块按钮响应排查

每个模块逐一检查：按钮点击是否有对应的 handler、API 调用是否 200、表单提交是否落库。
**涉及视图**: 15 个 writing/ 视图 + 亚文化管理视图。

---

## 二 · 总体架构 — skill-novel-engine 螺旋门禁模型落地

> 以下所有阶段严格遵循 skill-novel-engine/SKILL.md §2 核心工作流。

```
┌─────────────────────────────────────────────────────────────────┐
│  P0 沙盒定义 ← 亚文化包导入(种子) + 小说创建表单                  │
│  产出: 宪法公理 + 物理常量 + 势力版图 + 角色种子                   │
│  门禁: 宪法可检测性审查 PASS · 主导: World Architect              │
├─────────────────────────────────────────────────────────────────┤
│  P1 骨架搭建                                                      │
│  产出: 全卷骨架 + 角色弧 + 冲突网络 + 伏笔种子                     │
│  门禁: 角色弧完整性 + 涟漪传播零 BLOCKER · 主导: Plot Orchestrator │
├─────────────────────────────────────────────────────────────────┤
│  P2 剧情编织                                                      │
│  产出: 章级规划 + 场景分镜 + 可能性枚举                            │
│  门禁: 赢面公式 PASS + 伏笔覆盖度 ≥70%                             │
├─────────────────────────────────────────────────────────────────┤
│  P3 细节降噪                                                      │
│  产出: 场景正文 + 对话 + 描写 · 主导: Scene Composer              │
│  门禁: 六维评估总分 ≥70 + 主题一致性 ≥80                           │
├─────────────────────────────────────────────────────────────────┤
│  P4 全局润色                                                      │
│  产出: 节奏热力图 + 伏笔回收报告 · 主导: Consistency Auditor       │
│  门禁: 伏笔回收率 ≥90% + 无未解决涟漪                               │
└─────────────────────────────────────────────────────────────────┘
```

---

## 三 · P0 沙盒定义 — 亚文化维度 + 小说种子

### 3.1 亚文化维度 CRUD

| API 端点 | 方法 | 说明 |
|----------|------|------|
| `/api/packages/{id}/dimensions` | GET | 列出该包所有维度 |
| `/api/packages/{id}/dimensions` | POST | 创建新维度 `{key, label, description, category}` |
| `/api/packages/{id}/dimensions/{dim_key}` | PUT | 更新维度(label/description 可变, key 不可变) |
| `/api/packages/{id}/dimensions/{dim_key}` | DELETE | 删除维度(级联清理关联数据) |

### 3.2 维度映射表（亚文化→小说）

小说创建时，亚文化包自带数据自动映射：

| 维度 Key | 映射目标 | 来源 |
|----------|---------|------|
| `constitution` | 宪法公理 (taboos) | 亚文化包 `constitution/` 文档 |
| `physics` | 物理常量 | 亚文化包 `physics/` 文档 |
| `faction` | 势力版图 | 亚文化包 `faction/` 文档 |
| `geography` | 地理设定 | 亚文化包 `geography/` 文档 |
| `culture` | 故事底色/文化规则 | 亚文化包 `culture/` 文档 |
| `items` | 道具装备 | 亚文化包 `technique/items/` |
| `rules` | 规则体系 | 亚文化包 `meta/rules/` |
| `characters` | 角色种子池 | 亚文化包 `character/` 文档 |
| `storyline` | 剧情种子 | 亚文化包 `plot/` 文档 |
| `backstory` | 背景故事底色 | 亚文化包 `history/` 文档 |

### 3.3 小说创建 → 上下文注入

```
用户操作流程:
  1. 填写小说标题/类型/简介
  2. 选择亚文化包 → 实时展开映射预览
  3. 确认创建 → 后端 SubcultureWorldImporter 执行:
     a. 角色种子 → novel.characters (状态: seed)
     b. 剧情种子 → novel.plot_seeds (状态: seed)
     c. 文化规则 → novel.world_settings (按维度分组)
     d. 宪法公理 → novel.constitution (不可变)
     e. 地理/道具等 → novel.world_settings 对应字段
  4. 返回 novel_id → 进入 P1 总纲设计
```

### 3.4 门禁自检 (P0 完成前)

- [ ] 每条公理的 forbids 可检测（能用 grep/正则匹配）？
- [ ] 角色种子都有 allowed_methods 和 forbidden_methods？
- [ ] 物理常量量化（数字+单位）？
- [ ] 超自然力量来源→转换→衰退完整闭环？
- [ ] 所有亚文化包种子被保留？

---

## 四 · P1 骨架搭建 — 总纲 → 分卷 → 角色散布

> 主导: Plot Orchestrator · 门禁: Consistency Auditor
> 严格按 skill-novel-engine/workflows/P1_骨架搭建.md 五步执行

### 4.1 Step 1: 总纲设计（全卷结构定义）

```
用户操作入口: /writing/{novelId}/design → PlotDesign 视图

每卷定义:
  卷号 | 主题(一句话) | 主角所处阶段 | 预估章数 | 开篇钩子 | 结尾钩子

卷的主题演进模板:
  卷一: 建立世界 + 建立局限 → "主角知道了什么"
  卷二: 深化冲突 + 第一次重大失败 → "世界的残酷"
  卷三: 转折 + 力量重组 → "代价"
  卷四: 全面对抗 + 逼近真相 → "真相的重量"
  卷五: 终局 + 文明选择 → "一切的意义"

AI 生成后用户可:
  - 增删卷
  - 调整各卷章数
  - 编辑主题/钩子描述
  - 确认后锁定总纲 → 触发分卷骨架生成
```

**后端 API**:

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/writing/{novelId}/outline` | GET | 获取已确认的总纲 |
| `/api/writing/{novelId}/outline/generate` | POST | AI 生成总纲 (SSE 流式) |
| `/api/writing/{novelId}/outline` | PUT | 保存/更新总纲 |

### 4.2 Step 2: 分卷骨架生成

```
用户操作入口: /writing/{novelId}/volume/{volNum} → VolumeDesignView

每卷骨架结构:
  {
    volume: 1,
    theme: "凡人世界的裂痕",
    chapters: [
      {
        chapter_number: 1,
        title: "世界的不协调感",
        summary: "陆之一在工厂区发现灵子流异常...",
        key_event: "首次感知灵子",
        foreshadows_planted: ["fs-1"],
        foreshadows_reaped: [],
        characters_appearing: ["陆之一", "陈砚秋"],
        word_count_estimate: 4000
      },
      ...
    ],
    arc_milestones: [
      { character: "陆之一", from: "无知", to: "警觉", trigger_event: "灵子异常发现" }
    ]
  }
```

**后端 API**:

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/writing/{novelId}/volume/{volNum}/skeleton` | GET | 获取分卷骨架 |
| `/api/writing/{novelId}/volume/{volNum}/skeleton/generate` | POST | AI 生成分卷骨架 |
| `/api/writing/{novelId}/volume/{volNum}/skeleton` | PUT | 保存分卷骨架编辑 |

### 4.3 Step 3: 分卷角色散布（角色列表）

```
触发: 分卷骨架确认后

操作:
  1. 从亚文化角色种子池 + 已有角色库中筛选本卷出场角色
  2. 为每个角色确定本卷状态：
     - character_name: 角色名
     - entry_chapter: 出场章号
     - exit_chapter: 离场章号 (可为 null)
     - volume_role: 本卷定位 (主角/配角/背景/路过)
     - volume_goal: 本卷目标
     - relationships_activated: 本卷激活的关系线
  3. 构建分卷角色关系子图
```

**后端 API**:

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/writing/{novelId}/volume/{volNum}/cast` | GET | 获取分卷角色列表 |
| `/api/writing/{novelId}/volume/{volNum}/cast-assign` | POST | AI 散布角色 + 用户手动增删 |

### 4.4 Step 4: 角色弧光细化（按卷）

```
弧光结构 (skill-novel-engine/P1_骨架搭建.md Step 2):
  起点状态 ──[触发事件]──→ 中间状态 ──[触发事件]──→ 终点状态

弧光完整性检查:
  - 每次状态转变的 amp(Δ) ≤ 1 级（禁止跳级）
  - 每次转变有明确的触发事件
  - 主角的能力增长曲线不能跳跃

弧光类型:
  - positive: 正向成长弧
  - negative: 堕落/黑化弧
  - flat: 坚守弧
  - tragic: 悲剧弧
```

**前端**: CastView `viewMode === 'arc'` Tab — 需补全:
- 弧光与骨架章节事件的联动
- 弧光状态跳级检测告警
- 弧光可视化（起点→事件→终点 时间线）

### 4.5 Step 5: 伏笔播种

```
目标: 20-40 伏笔, 按类型分配:
  人物型: ~30%
  事件型: ~30%
  世界观型: ~25%
  情感型: ~15%

每卷伏笔密度:
  卷一: 40%   卷二: 20%   卷三: 20%   卷四: 15%   卷五: 5%

双表格式:
  已埋未收: | ID | 名称(≤12字) | 埋设章 | 计划回收章 | 类型 | 涉及人物 | 备注 |
  已回收:   | ID | 名称 | 埋设章 | 回收章 | 类型 | 涉及人物 | 回收方式 |
```

**后端 API**:

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/writing/{novelId}/foreshadows` | GET | 列出所有伏笔 |
| `/api/writing/{novelId}/foreshadows` | POST | 创建伏笔 |
| `/api/writing/{novelId}/foreshadows/{fsId}` | PUT | 更新伏笔状态 |
| `/api/writing/{novelId}/foreshadows/generate` | POST | AI 生成分卷伏笔 |

---

## 五 · P2 剧情编织 — 分章细化

> 主导: Plot Orchestrator · 工具: enumerate.py, ripple.py

### 5.1 章节 8 维模板（逐章细化）

```
每章 8 维 (skill-novel-engine/workflows/P2_剧情编织.md Step 1):

1. 定位: 阶段 + 叙事功能 + 情绪基调 + 字数预估
2. 时空: 时间 + 场景清单 + 地图参考
3. 人物: 出场角色 | 当前状态 | 本章作用 | 情绪/态度
4. 世界观依赖:
   4.1 前置依赖
   4.2 涉及规则
   4.3 新揭示设定
5. 剧情:
   5.1 核心事件
   5.2 主线推进
   5.3 伏笔操作 (埋设/推进/回收)
   5.4 信息差 (主角 vs 敌人 vs 读者)
6. 场景: 关键场景分镜描述
7. 衔接: 前章结尾情绪 → 本章结尾情绪 | 待解决问题
8. 科技树节点: 本章贡献/使用的科技树节点
```

**前端**: ChapterPlanView — 左侧章节列表 + 右侧 8 维表单编辑器

**后端 API**:

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/writing/{novelId}/volume/{volNum}/chapter/{chNum}/plan` | GET | 获取章规划 |
| `/api/writing/{novelId}/volume/{volNum}/chapter/{chNum}/plan` | PUT | 保存章规划 |
| `/api/writing/{novelId}/chapter-plans/generate` | POST | AI 批量生成章规划 |

### 5.2 赢面验证（关键冲突章）

```
识别"关键冲突章":
  主角与反派的直接/间接对抗
  主角的生死/自由/核心目标受到威胁
  主角的重大选择(影响后续 ≥10 章)

赢面 = (认知差 × 信息差 × 敌人傲慢 × 系统脆弱性) / 敌人直接力量优势
  PASS: > 0.5
  BORDERLINE: 0.1-0.5
  FAIL: < 0.1 → 回溯修正
```

### 5.3 伏笔覆盖检查

```
逐章检查:
□ 本章有伏笔操作？(埋设/推进/回收)
□ 伏笔覆盖度: ≥70% 的章节有伏笔活动
□ "到期"伏笔是否已回收？
```

---

## 六 · 角色动线 — 角色×地图×章节三维联动

### 6.1 动线数据结构

```
每卷、每角色一条动线记录:
{
  "novel_id": "xxx",
  "volume": 1,
  "character_name": "陆之一",
  "trail": [
    { "chapter": 1, "location": "工厂区·B3管道层", "action": "发现灵子流异常",
      "entry_time": "恒元1742年3月15日·辰时", "exit_time": "..." },
    { "chapter": 2, "location": "万象宗外院·藏书阁", "action": "查阅灵子资料",
      "entry_time": "...", "exit_time": "..." },
    ...
  ]
}
```

### 6.2 动线可视化

**前端**: CharacterTrailView — 三层视图：
- **地图层**: 角色在地理地图上的动线路径（连线+标注）
- **时间线层**: 角色在各章之间的移动序列（纵向时间轴）
- **交汇层**: 多个角色在同一时间/地点的交汇点高亮

### 6.3 动线 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/writing/{novelId}/trails` | GET | 列出所有动线 |
| `/api/writing/{novelId}/trails/{characterName}` | GET | 单角色动线 |
| `/api/writing/{novelId}/trails/generate` | POST | AI 基于骨架+角色自动生成动线 |
| `/api/writing/{novelId}/trails/{characterName}` | PUT | 手动编辑动线 |

---

## 七 · P3/P4 — 章节写作 + 全局润色

### 7.1 写作上下文注入

ChapterWrite 启动时，AI 上下文自动注入：
- 当前章的 8 维规划
- 本章出场角色的弧光状态
- 本章伏笔操作清单
- 角色当前地图位置

### 7.2 门禁对接

- 六维评估 (style/logic/character/physics/foreshadow/terminology) → P3 门禁
- 伏笔回收率 ≥90% → P4 门禁

---

## 八 · 实施 Phase

### Phase 0 — 阻塞修复（0.5 天）

```
□ 0.1 修复 CastView.vue v-else-if 链断裂
□ 0.2 全模块按钮响应排查 (15 个视图逐一验证)
□ 0.3 Playwright 安装 → 浏览器端真实验证
```

### Phase 1 — 亚文化维度 + 小说创建映射（1 天）

```
□ 1.1 维度 CRUD API (dimensions.py router)
□ 1.2 维度 CRUD 前端 (PackageDetailView Tab)
□ 1.3 小说创建映射预览 (NovelManage 创建弹窗)
□ 1.4 SubcultureWorldImporter 维度化增强
```

### Phase 2 — P1 骨架搭建（2 天）

```
□ 2.1 总纲设计 API (outline CRUD + AI generate SSE)
□ 2.2 PlotDesign 视图重构（分步迭代替代一键生成）
□ 2.3 分卷骨架 API (volume skeleton CRUD + generate)
□ 2.4 VolumeDesignView（分卷骨架编辑器）
□ 2.5 分卷角色散布 API + CastAssignView
□ 2.6 角色弧光完整性检查（跳级检测告警）
□ 2.7 伏笔播种 API (foreshadow CRUD + generate)
□ 2.8 ForeshadowView 重构（布设/推进/回收状态机）
```

### Phase 3 — P2 剧情编织 + 动线（1.5 天）

```
□ 3.1 章节 8 维规划 API (chapter plan CRUD + generate)
□ 3.2 ChapterPlanView（8 维表单编辑器）
□ 3.3 赢面验证 API (关键冲突章评分)
□ 3.4 伏笔覆盖度统计 API
□ 3.5 动线 CRUD API (trails)
□ 3.6 CharacterTrailView（动线可视化三视图）
```

### Phase 4 — P3/P4 对接 + 收尾（1 天）

```
□ 4.1 ChapterWrite 上下文注入增强
□ 4.2 六维评估可视化面板
□ 4.3 伏笔回收率仪表盘
□ 4.4 全局搜索 + 命令面板
□ 4.5 旧 UI 清理
□ 4.6 后端测试 + 前端冒烟
```

---

## 九 · 门禁检查清单（全流程完成标准）

### P0 门禁
- [ ] 亚文化维度可增删改查
- [ ] 创建小说时亚文化映射预览可展开
- [ ] 角色种子正确解析到角色池
- [ ] 剧情种子正确解析
- [ ] 文化规则按维度正确分组

### P1 门禁
- [ ] 总纲可 AI 生成 + 手动编辑 + 持久化
- [ ] 分卷骨架可逐卷生成 + 章节增删调序
- [ ] 分卷角色列表与骨架章节对应
- [ ] 角色弧光有起点/终点/触发事件，无跳级
- [ ] 伏笔双表格式可操作，每卷密度合理
- [ ] 涟漪传播零 BLOCKER

### P2 门禁
- [ ] 每章有完整 8 维规划
- [ ] 关键冲突章赢面验证 PASS
- [ ] 伏笔覆盖度 ≥70% 的章有伏笔活动

### P3/P4 门禁
- [ ] 六维评估总分 ≥70
- [ ] 主题一致性 ≥80
- [ ] 伏笔回收率 ≥90%
- [ ] 无未解决涟漪

### 全局
- [ ] 每个模块每个按钮正常响应
- [ ] 全流程可操作
- [ ] ChatLog 持久化 + 可回看
- [ ] `npm run typecheck` 通过

---

## 十 · 风险与约束

1. **DOC FIRST** — 功能变更前先更新此文档
2. **改动要小** — 每个 Phase 的子任务聚焦单一文件/API
3. **不做直接数据库操作** — 所有数据变更通过 API → Service → DB
4. **验证门禁** — 每个 Phase 完成后跑 pytest + 浏览器冒烟
5. **维度 key 不可变** — 创建后只可改 label
6. **不胡编路径** — 所有路径以实际文件系统为准
7. **先停锁文件进程** — Docker/WSL 进程在操作变更前停止
8. **严格按 skill-novel-engine 指导** — 螺旋门禁不可跳过，弧光不可跳级，伏笔不可遗漏

---

> **参考文档**:
> - `skill-novel-engine/SKILL.md` §2 核心工作流
> - `skill-novel-engine/workflows/P0_沙盒定义.md`
> - `skill-novel-engine/workflows/P1_骨架搭建.md`
> - `skill-novel-engine/workflows/P2_剧情编织.md`
> - `skill-novel-engine/agents/plot_orchestrator.md`
> - `shuxia/docs/plan-fullstack-workflow-merged.md` (前序计划)