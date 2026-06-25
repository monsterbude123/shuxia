# Tasks: 术语红线扫描准确率与误报治理

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1
> 状态: 部分实现 → 优化中

---

## 任务分解

### 阶段一：模块拆分与白名单

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| R1.1 | 🔴RED term_scanner 独立模块测试 | `tests/test_term_scanner.py` | 🔴 | 100 条人工标注测试集 |
| R1.2 | 🟢GREEN 从 validation_service 拆出 term_scanner | `backend/subculture/services/term_scanner.py` | 🟢 | 独立模块 + 清晰接口 |
| R1.3 | 🔴RED 引号内跳过测试 | `tests/test_term_scanner.py` | 🔴 | `"..."` `「...」` `'...'` 内不检 |
| R1.4 | 🟢GREEN 引号内跳过实现 | `backend/subculture/services/term_scanner.py` | 🟢 | 正则匹配 + 跳过逻辑 |
| R1.5 | 🔴RED 代码块内跳过测试 | `tests/test_term_scanner.py` | 🔴 | ``` + 4空格 + 行内` |

### 阶段二：降低误报

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| R2.1 | 🟢GREEN 代码块内跳过实现 | `backend/subculture/services/term_scanner.py` | 🟢 | 代码块边界检测 |
| R2.2 | 🟢GREEN "系统"→ 排除正常技术词 | `backend/subculture/services/term_scanner.py` | 🟢 | 白名单: "操作系统"/"文件系统"/"生态系统" |
| R2.3 | 🟢GREEN 白名单机制 (skf.yaml) | `backend/subculture/services/term_scanner.py` | 🟢 | whitelist_terms 配置化 |

### 阶段三：提高召回率

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| R3.1 | 🔴RED 变体匹配测试 | `tests/test_term_scanner.py` | 🔴 | "杀毒软件们"/"杀毒软件的"/"杀毒软件了" |
| R3.2 | 🟢GREEN 变体匹配实现 | `backend/subculture/services/term_scanner.py` | 🟢 | 后缀"们"/"的"/"了"变体 |
| R3.3 | 🟢GREEN 上下文提取 (前后30字) | `backend/subculture/services/term_scanner.py` | 🟢 | 命中位置上下文 |
| R3.4 | 🔴RED 准确率达标验证 | `tests/test_term_scanner.py` | 🔴 | 召回率 ≥95%, 误报率 ≤5% |

### 阶段四：前端

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| R4.1 | 🟢GREEN 前端展示上下文 + 跳转 | `frontend/src/components/package/TermRedlinePanel.vue` | 🟢 | 违规项点击跳转文档编辑 |

---

## 依赖顺序

```
R1.1 → R1.2 → R1.3 → R1.4 → R1.5
                              ↓
              R2.1 → R2.2 → R2.3
                              ↓
              R3.1 → R3.2 → R3.3 → R3.4
                                    ↓
                              R4.1
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 spec.md 提取任务 |
