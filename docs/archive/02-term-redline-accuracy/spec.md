---
AIGC: {"Label":"1","ContentProducer":"001191110108MA01KP2T5U00000","ProduceID":"be328714687ace36fcfbd699ad6e7262","ReservedCode1":"","ContentPropagator":"001191110108MA01KP2T5U00000","PropagateID":"be328714687ace36fcfbd699ad6e7262","ReservedCode2":""}
---

# Spec: 术语红线扫描准确率与误报治理

**版本**：v0.1
**状态**：部分实现
**痛点优先级**：P1

---

## 目标

9 组术语红线扫描达到生产可用准确率：召回率 ≥ 95%，误报率 ≤ 5%。

## 非目标

- 不引入 NLP/LLM 做语义判断（保持规则扫描）
- 不做自动修复（只提示）
- 不做用户自定义红线

## 当前完成情况

**已落地：**
- 9 组红线常量在 `subculture/services/validation_service.py` 的 `TERM_REDLINES`
- 精确匹配扫描，每命中扣分
- 替换建议在常量中定义
- 架构文档：`docs/architecture.md §6.2`

**已知问题：**
- "系统"命中"操作系统"、"文件系统"等正常技术词（误报）
- 引号内示例词（如"杀毒软件"）被误判
- 部分规则只做精确匹配，变体漏报（如"杀毒软件们"）
- 无白名单机制（引号/代码块内应跳过）

**待补：**
- [ ] 引号内跳过（`"..."` / `「...」` / `'...'`）
- [ ] 代码块内跳过（`` ``` `` / 4 空格缩进 / 行内 `` ` ``）
- [ ] 变体匹配（后缀"们"/"的"/"了"）
- [ ] 上下文提取（命中位置前后 30 字）
- [ ] 100 条人工标注测试集
- [ ] 前端展示上下文和跳转
- [ ] 独立 `term_scanner.py` 模块

## 后续计划

1. 从 `validation_service.py` 拆出 `term_scanner.py`
2. 实现白名单机制（引号/代码块）
3. 实现变体匹配
4. 构建测试集并达标

## 影响范围

- `subculture/services/validation_service.py`
- `tests/test_services.py`

---
*AI生成*
