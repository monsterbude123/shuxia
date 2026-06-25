# Spec: 引擎工具生态系统

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 设计规范
> 来源: skill-novel-engine §5 引擎工具调用速查 + 万古余烬工具目录
> 关联: PRD §3.9 全局审计面板 | writing-pipeline.md §五 门禁检查

---

## 目标

将 7 个独立引擎脚本（check / ripple / enumerate / evaluate / combat_narrative / drama_narrative / theme_check）整合为统一的产品功能——引擎工具面板。每个工具通过 FastAPI 封装为端点，前端提供统一的触发、进度、结果展示。

## 非目标

- 不将脚本重写为 Rust（保持 Python，走 sidecar 进程调用）
- 不做工具的实时流式输出（v0.6 只做请求-响应，v0.7 可追加 SSE 进度）
- 不做工具间编排（各工具独立调用，用户决定顺序）

---

## 一、工具清单

| # | 工具 | 触发条件 | 输入 | 输出 |
|---|------|---------|------|------|
| 1 | **一致性扫描** | 章节写完 / 修改设定后 | 项目路径 + 模式(score/full) | 0-100 分 + 分类问题清单 |
| 2 | **涟漪传播** | 修改任何设定前 | 变更描述(实体:字段:旧→新) | 按严重度分级的受影响实体列表 |
| 3 | **可能性枚举** | 章节结尾不知道下章怎么写 | 章号 / 场景描述 | 5 个排序候选 + 评分明细 |
| 4 | **六维评估** | 章节正文写出初稿 | 章号 + 类型(combat/drama/mixed) | 总分 + 6 维明细 + 改进清单 |
| 5 | **武戏评分** | 写了武戏场景 | 章号 | 四维分 + 改进建议 |
| 6 | **文戏温度** | 写了文戏场景 | 章号 | 温度分 + 组件明细 |
| 7 | **主题一致性** | 完成多章后全局审视 | 项目路径 / 章号范围 | 信号密度 + 偏离报告 |

---

## 二、统一 API 设计

### 2.1 端点

```
POST /api/tools/{tool_name}/run
```

请求体（统一格式）：
```json
{
  "project_path": "/path/to/project",
  "params": {
    "chapter": 42,
    "type": "combat",
    "change": "灵压衰退周期:数值:73->60",
    "mode": "score",
    "count": 5
  }
}
```

响应（统一格式）：
```json
{
  "tool": "enumerate",
  "status": "success",
  "duration_ms": 2340,
  "output": { /* 工具特定输出 */ }
}
```

### 2.2 错误处理

```json
{
  "tool": "ripple",
  "status": "error",
  "error_type": "INVALID_INPUT",
  "message": "变更描述格式错误，期望'实体:字段:旧值->新值'",
  "duration_ms": 15
}
```

### 2.3 工具注册表

```python
TOOL_REGISTRY = {
    "check": {
        "script": "check.py",
        "params": ["mode"],   # score | full
        "timeout_s": 60,
    },
    "ripple": {
        "script": "ripple.py",
        "params": ["change"],  # "实体:字段:旧->新"
        "timeout_s": 30,
    },
    "enumerate": {
        "script": "enumerate.py",
        "params": ["chapter", "count"],
        "timeout_s": 45,
    },
    "evaluate": {
        "script": "evaluate.py",
        "params": ["chapter", "type"],
        "timeout_s": 60,
    },
    "combat_narrative": {
        "script": "combat_narrative.py",
        "params": ["chapter"],
        "timeout_s": 30,
    },
    "drama_narrative": {
        "script": "drama_narrative.py",
        "params": ["chapter"],
        "timeout_s": 30,
    },
    "theme_check": {
        "script": "theme_check.py",
        "params": ["chapter"],
        "timeout_s": 45,
    },
}
```

---

## 三、各工具输出格式

### 3.1 check.py — 一致性扫描

```json
{
  "score": 92,
  "issues": [
    {"severity": "minor", "file": "ch42.md", "line": 15, "term": "算法判断", "replacement": "执事判断", "concept": "清洗司"},
    {"severity": "warning", "file": "ch42.md", "line": 88, "rule": "灵压超出位置允许范围", "expected": "0.3-0.5息", "actual": "1.2息"}
  ],
  "categories": {
    "term_violations": 2,
    "concept_consistency": 1,
    "foreshadow_integrity": 0,
    "world_rule_violations": 1
  }
}
```

### 3.2 ripple.py — 涟漪传播

```json
{
  "change": "灵压衰退周期:数值:73天->60天",
  "affected": [
    {"entity": "底层设计.md §2.3", "layer": "L0", "severity": "BLOCKER", "reason": "五境界修为损耗表需重新计算"},
    {"entity": "戰鬥_突破量化.md §4", "layer": "L1", "severity": "CRITICAL", "reason": "战斗公式的时间因子需同步"},
    {"entity": "卷一·阶段四 ch91-138", "layer": "L3", "severity": "HIGH", "reason": "9个章节的灵压描叙需重新校验"},
    {"entity": "伏笔追踪.md F13", "layer": "L3", "severity": "HIGH", "reason": "失踪案关联的时间窗口需重算"}
  ],
  "summary": {
    "blocker": 1, "critical": 1, "high": 2, "medium": 3, "low": 5,
    "total_files": 12,
    "auto_fixable": 3
  }
}
```

### 3.3 enumerate.py — 可能性枚举

```json
{
  "chapter": 42,
  "current_state": "陆之一刚完成石眼v1.0，老猫已确认灰色渠道稳定，林岳尚未介入",
  "candidates": [
    {"rank": 1, "desc": "扩大石眼监控覆盖到清洗司办公区", "scores": {"physics": 0.95, "character": 0.90, "narrative": 0.85}, "risk": "林岳可能发现监控节点", "total": 0.90},
    {"rank": 2, "desc": "通过老猫采购第三批灵玉基板，扩大产能", "scores": {"physics": 0.90, "character": 0.88, "narrative": 0.82}, "risk": "大额采购引起万象宗注意", "total": 0.87},
    {"rank": 3, "desc": "让苏晚晴分析新陶片样本，寻找灵纹蚀刻灵感", "scores": {"physics": 0.80, "character": 0.92, "narrative": 0.80}, "risk": "苏晚晴卷入更深", "total": 0.84},
    {"rank": 4, "desc": "暂缓扩张，优先优化石眼数据处理算法", "scores": {"physics": 0.85, "character": 0.95, "narrative": 0.70}, "risk": "进度慢，灵压持续下降", "total": 0.83},
    {"rank": 5, "desc": "尝试联系陈砚秋获取更多古籍资料", "scores": {"physics": 0.70, "character": 0.90, "narrative": 0.85}, "risk": "陈老健康已开始恶化", "total": 0.82}
  ]
}
```

### 3.4 evaluate.py — 六维评估

```json
{
  "chapter": 42,
  "type": "mixed",
  "total_score": 78,
  "dimensions": {
    "World": {"score": 85, "sub_factors": {"灵压一致性": 0.90, "L场物理自洽": 0.85, "科技树依赖": 0.82, "地理距离": 0.88, "量化精确度": 0.80}},
    "Plot": {"score": 72, "issues": ["冲突强度不足", "节奏前慢后快"]},
    "Character": {"score": 80, "issues": ["林岳出场过少"]},
    "Society": {"score": 75, "issues": ["灰色渠道的脆弱性未体现"]},
    "Theme": {"score": 82, "issues": []},
    "Aesthetic": {"score": 68, "issues": ["技术描写过多，情感温度不足"]}
  },
  "improvement_items": [
    {"dimension": "Aesthetic", "suggestion": "在石眼技术部署中加入更多陆之一的身体感受——盯屏幕太久眼睛干涩"},
    {"dimension": "Plot", "suggestion": "在第43章开篇加入林岳的一小段POV作为外部威胁锚点"}
  ]
}
```

### 3.5 combat_narrative.py — 武戏评分

```json
{
  "chapter": 168,
  "total_score": 85,
  "dimensions": {
    "力量差": 88,   // 战力对比的可信度
    "代价感": 90,   // 战斗的物理和情感代价
    "节奏": 75,     // 战斗段的张弛
    "环境利用": 82   // 战场环境的参与度
  },
  "suggestions": [
    "第3段描述中灵压嗅探器读数跳变没有前因，加入'管道振动导致传感器接触不良'",
    "建议在第5段后插入一页较长的潜蛟计算过程，制造慢节奏→建立下一波加速的基础"
  ]
}
```

### 3.6 drama_narrative.py — 文戏温度

```json
{
  "chapter": 51,
  "temperature": 72,
  "components": {
    "情感递进": 78,
    "对话张力": 65,
    "氛围渲染": 80,
    "信息揭示节奏": 70
  },
  "suggestions": [
    "陆之一收到'灵力阻抑综合征'诊断——建议在这个时刻停顿，加入一段极简的物理描述（诊室空调噪音、纸张质感），放大'无法修炼'的生理确认感",
    "对话段'请活下来'之前，建议加入1-2个字的沉默间隔"
  ]
}
```

### 3.7 theme_check.py — 主题一致性

```json
{
  "chapter_range": "1-90",
  "theme_signals": {
    "坚持凡人理性的尊严": {"density": 0.42, "trend": "stable"},
    "灵气衰退下的文明反思": {"density": 0.35, "trend": "rising"},
    "AI与人类的共生": {"density": 0.28, "trend": "rising"}
  },
  "deviations": [
    {"chapter": 67, "signal": "坚持凡人理性的尊严", "issue": "信号密度骤降(0.42→0.12)", "reason": "全章纯技术描写，缺少价值立场锚点"}
  ]
}
```

---

## 四、前端

### 4.1 工具面板布局

- **ToolPanel** 组件：全局审计面板的"工具"Tab
  - 左侧工具列表（7 个工具图标 + 名称 + 上次运行时间）
  - 右侧工具操作区（参数输入 + 运行按钮 + 结果展示）
  - 进度条（运行中）

### 4.2 结果展示

- 通用结果区：`status`（成功/失败/超时）+ 耗时
- 工具特定展示：
  - `check` → 评分圆环 + 问题分类柱状图 + 问题列表
  - `ripple` → 受影响实体树图（四层分组）+ 严重度着色
  - `enumerate` → 5 个候选卡片（排序 + 评分雷达图）
  - `evaluate` → 六维雷达图 + 改进清单
  - `combat_narrative` → 四维条 + 建议列表
  - `drama_narrative` → 温度计 + 组件条 + 建议列表
  - `theme_check` → 信号密度折线图 + 偏离标注

### 验收标准

- [ ] 7 个工具均可通过统一 API `/api/tools/{name}/run` 调用
- [ ] 每种工具有正确的结果可视化
- [ ] 超时保护：所有工具 60s 超时返回
- [ ] 错误类型分拣：INVALID_INPUT / TIMEOUT / SCRIPT_ERROR / NOT_FOUND
- [ ] 工具注册表可扩展（新增工具不加 API 端点）

---

## 五、依赖

```
引擎工具 → backend/subculture/services/ + 脚本调用
脚本调用 → subprocess 调用 scripts/*.py
脚本数据 → S10_概念注册表.yaml + skf.yaml + 项目文件系统
```

### 脚本路径约定

```
项目根目录/skill-novel-engine/scripts/
  ├── check.py
  ├── ripple.py
  ├── enumerate.py
  ├── evaluate.py
  ├── combat_narrative.py
  ├── drama_narrative.py
  └── theme_check.py
```

脚本通过 `sys.path` 自动发现项目环境。

---

## 六、影响范围

| 文件 | 变更 |
|------|------|
| `backend/interfaces/api/v1/tools.py` | **新增** 统一工具路由 |
| `backend/infrastructure/tools/runner.py` | **新增** 子进程工具调用器 |
| `backend/infrastructure/tools/registry.py` | **新增** 工具注册表 |
| `frontend/src/components/tools/ToolPanel.vue` | **新增** 工具面板 |
| `frontend/src/components/tools/CheckResult.vue` | **新增** 一致性扫描结果 |
| `frontend/src/components/tools/RippleResult.vue` | **新增** 涟漪传播结果 |
| `frontend/src/components/tools/EnumerateResult.vue` | **新增** 可能性枚举结果 |
| `frontend/src/components/tools/EvaluateResult.vue` | **新增** 六维评估结果 |
| `frontend/src/views/writing/GlobalAuditView.vue` | 增加"工具"Tab |

---

## 七、变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 skill-novel-engine §5 + 万古余烬工具目录提取 |
