# Tasks: 五维验证算法可测试化

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1
> 状态: 部分实现 → 重构中

---

## 任务分解

### 阶段一：纯函数模块抽取

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| V1.1 | 🔴RED scoring 纯函数测试 | `tests/test_scoring.py` | 🔴 | 100 条标注数据集 |
| V1.2 | 🟢GREEN scoring.py 评分模块 | `backend/subculture/services/scoring.py` | 🟢 | 五维评分逻辑拆为纯函数 |
| V1.3 | 🔴RED term_scanner 独立测试 | `tests/test_term_scanner.py` | 🔴 | 9 组红线全部覆盖 |
| V1.4 | 🟢GREEN term_scanner.py 术语扫描模块 | `backend/subculture/services/term_scanner.py` | 🟢 | 从 validation_service 拆出 |
| V1.5 | 🔴RED ref_parser 独立测试 | `tests/test_ref_parser.py` | 🔴 | 引用解析 + 断裂检测 |
| V1.6 | 🟢GREEN ref_parser.py 引用解析模块 | `backend/subculture/services/ref_parser.py` | 🟢 | 从 graph_service 拆出 |

### 阶段二：组合重构

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| V2.1 | 🟢GREEN validation_service 改为组合 | `backend/subculture/services/validation_service.py` | 🟢 | 组合 scoring + term_scanner + ref_parser |
| V2.2 | 🟢GREEN graph_service 加循环/自引用检测 | `backend/subculture/services/graph_service.py` | 🟢 | DFS + visited set |

### 阶段三：回归测试补齐

| ID | 任务 | 文件 | TDD | 要点 |
|----|------|------|-----|------|
| V3.1 | 🟢GREEN 补齐测试覆盖率至 ≥98% | `tests/test_services.py` | 🟢 | 补充边界/异常用例 |
| V3.2 | 🟢GREEN 五维评分可解释性输出 | `backend/subculture/services/scoring.py` | 🟢 | 返回评分明细而非单分数 |
| V3.3 | 🟢GREEN 验证结果可回归对比 | `tests/test_services.py` | 🟢 | 固定输入 → 固定输出 snapshot 测试 |

---

## 依赖顺序

```
V1.1 → V1.2,  V1.3 → V1.4,  V1.5 → V1.6  (三个并行)
                    ↓
              V2.1 → V2.2
                    ↓
              V3.1 → V3.2 → V3.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：从 spec.md 提取任务 |
