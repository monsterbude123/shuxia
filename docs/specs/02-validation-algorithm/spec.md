---
AIGC: {"Label":"1","ContentProducer":"001191110108MA01KP2T5U00000","ProduceID":"c9a3dc258e64a5171e464d0adc0e6fee","ReservedCode1":"","ContentPropagator":"001191110108MA01KP2T5U00000","PropagateID":"c9a3dc258e64a5171e464d0adc0e6fee","ReservedCode2":""}
---

# Spec: 五维验证算法可测试化

**版本**：v0.1
**状态**：部分实现
**痛点优先级**：P0

---

## 目标

让 `subculture/services/validation_service.py` 的五维评分 + 术语扫描 + 断裂引用检测做到可测试、可解释、可回归。

## 非目标

- 不重写评分算法（除非测试发现 bug）
- 不引入新评分维度
- 不做 AI 辅助评分

## 当前完成情况

**已落地：**
- 五维评分核心逻辑（core_rules/geography/society/culture/daily_life）在 `subculture/services/validation_service.py`
- 9 组术语红线常量 `TERM_REDLINES`，含废弃词→替换词映射
- 断裂引用检测基础逻辑在 `subculture/services/graph_service.py`
- 基础测试：`tests/test_services.py` 含验证相关用例
- 架构文档：`docs/architecture.md §6.1-§6.3`

**待补：**
- 评分逻辑未拆分为纯函数模块（当前与 DB/文件 I/O 耦合）
- 术语扫描无独立 `term_scanner.py` 模块
- 引用图解析无独立 `ref_parser.py` 模块
- 缺少循环引用/自引用检测
- 缺少 100 条标注测试数据集

## 后续计划

1. 将评分逻辑抽成 `scoring.py` 纯函数模块
2. 将术语扫描抽成 `term_scanner.py` 独立模块
3. 将引用解析抽成 `ref_parser.py` 独立模块
4. `validation_service.py` 改为组合上述三模块
5. 补回剩余测试用例至覆盖率 ≥ 98%

## 影响范围

- `subculture/services/validation_service.py`
- `subculture/services/graph_service.py`
- `tests/test_services.py`

---
*AI生成*
