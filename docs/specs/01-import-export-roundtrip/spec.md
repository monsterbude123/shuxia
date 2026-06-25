---
AIGC: {"Label":"1","ContentProducer":"001191110108MA01KP2T5U00000","ProduceID":"30866f539dc5d176058ecefd83af086c","ReservedCode1":"","ContentPropagator":"001191110108MA01KP2T5U00000","PropagateID":"30866f539dc5d176058ecefd83af086c","ReservedCode2":""}
---

# Spec: 导入导出往返一致性与安全加固

**版本**：v0.1
**状态**：部分实现
**痛点优先级**：P0

---

## 目标

任何 PlotPilot 兼容 ZIP 导入→导出→再导入，元数据与文档内容完全一致。同时加固 ZIP 解压安全。

## 非目标

- 不支持非 PlotPilot 格式
- 不做导入撤销（0.3.0）
- 不做增量导入

## 当前完成情况

**已落地：**
- ZIP 导入基础流程：`subculture/services/import_service.py` 中 `safe_extract()`
- 安全加固：ZIP > 100MB 拒绝、解压炸弹防护、路径穿越防护、文件数 > 5000 拒绝
- 导出：`subculture/services/export_service.py`，PlotPilot 兼容 ZIP 结构
- 架构文档：`docs/architecture.md §5.4`

**待补：**
- [ ] 往返一致性测试（`test_roundtrip.py`）
- [ ] `import_time` 字段在导出时正确排除
- [ ] ZIP 内文件顺序稳定（按字母序）
- [ ] 软链接/硬链接跳过并记录 warning
- [ ] 加密 ZIP 拒绝
- [ ] 嵌套 ZIP 拒绝
- [ ] 导入中断时清理半成品目录

## 后续计划

1. 新建 `tests/test_roundtrip.py`
2. 导出时排除内部字段（`import_time`、`storage_path`）
3. 补齐软链接/加密/嵌套 ZIP 的处理
4. 前端导入错误展示 `details` 字段

## 影响范围

- `subculture/services/import_service.py`
- `subculture/services/export_service.py`
- `subculture/routers/import_export.py`

---
*AI生成*
