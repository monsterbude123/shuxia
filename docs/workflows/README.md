# 创作工作流 · Overview

> **来源**: `docs/refs/skill-novel-engine/` — 所有工作流文档从引擎参考实现提取并工程化集成。
> **版本**: v0.1.0 | **状态**: active

---

## 螺旋门禁模型 (P0-P4)

```
P0 沙盒定义 → P1 骨架搭建 → P2 剧情编织 → P3 细节降噪 → P4 全局润色
```

每个阶段有独立门禁标准，三级制：**PASS (>=85) / CONDITIONAL (60-84) / FAIL (<60)**。

阶段门禁不通过则不能进入下一阶段。

---

## 工作流文档索引

| 阶段 | 文件 | 主导 Agent | 门禁关键指标 |
|------|------|-----------|-------------|
| P0 | [P0_沙盒定义.md](P0_沙盒定义.md) | World Architect | 宪法可检测性 PASS |
| P1 | [P1_骨架搭建.md](P1_骨架搭建.md) | Plot Orchestrator | 角色弧完整 + 涟漪无 BLOCKER |
| P2 | [P2_剧情编织.md](P2_剧情编织.md) | Plot Orchestrator | 赢面公式 PASS + 伏笔覆盖度 >=70% |
| P3 | [P3_细节降噪.md](P3_细节降噪.md) | Scene Composer | 六维总分 >=70 + 主题一致性 >=80 |
| P4 | [P4_全局润色.md](P4_全局润色.md) | Consistency Auditor | 伏笔回收率 >=90% + 涟漪终审 |

### 辅助工作流

| 文件 | 用途 | 触发条件 |
|------|------|---------|
| [W_ONBOARD_新会话接入.md](W_ONBOARD_新会话接入.md) | AI 会话初始化和上下文恢复 | 新 AI 会话接入项目 |

---

## 门禁三级制

详见 `docs/refs/skill-novel-engine/references/gate_protocol.md`。

```
PASS (>=85): 自由进入下一阶段
CONDITIONAL (60-84): 可继续但带标注，下次门禁复查
FAIL (<60): 必须修复，涟漪回溯找根源后重新门禁
```

---

## 六大设计原则

1. **艺术种子保护** — 引擎保护用户灵感的原始光泽
2. **宪法即类型系统** — 公理违规 = 编译错误
3. **涟漪优先于修复** — 改设定前先算影响面
4. **门禁不可跳过** — 跳过 = 技术债务
5. **引擎建议，作者决策** — AI 提供候选，用户定夺
6. **链式思维强制** — 每阶段开始前确认当前阶段 + 加载对应文档

---

## 相关参考文档

| 文档 | 路径 |
|------|------|
| 引擎入口 | `docs/refs/skill-novel-engine/SKILL.md` |
| 门禁协议 | `docs/refs/skill-novel-engine/references/gate_protocol.md` |
| 六维评估 | `docs/refs/skill-novel-engine/references/six_dim_evaluation.md` |
| 涟漪引擎 | `docs/refs/skill-novel-engine/references/ripple_engine.md` |
| 枚举引擎 | `docs/refs/skill-novel-engine/references/enumeration_engine.md` |
| 项目架构 | `docs/architecture.md` |
| 写作引擎模块 | `docs/modules/engine.md` |
