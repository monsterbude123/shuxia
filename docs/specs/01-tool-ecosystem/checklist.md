# Checklist: 引擎工具生态系统

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新工具板块内容
- [ ] `docs/ARCHITECTURE.md` 已反映 tools 路由
- [ ] 新模块文档已创建（ToolRunner / ToolPanel）

## 实现检查

### 统一 API
- [ ] 7 个工具均可通过统一 API `/api/tools/{name}/run` 调用
- [ ] 每种工具有正确的结果可视化
- [ ] 超时保护：所有工具 60s 超时返回
- [ ] 错误类型分拣：INVALID_INPUT / TIMEOUT / SCRIPT_ERROR / NOT_FOUND
- [ ] 工具注册表可扩展（新增工具不加 API 端点）

### 各工具输出验证
- [ ] check: 评分圆环 + 问题分类柱状图 + 问题列表
- [ ] ripple: 受影响实体树图（四层分组）+ 严重度着色
- [ ] enumerate: 5 个候选卡片（排序 + 评分雷达图）
- [ ] evaluate: 六维雷达图 + 改进清单
- [ ] combat_narrative: 四维条 + 建议列表
- [ ] drama_narrative: 温度计 + 组件条 + 建议列表
- [ ] theme_check: 信号密度折线图 + 偏离标注

## 依赖检查

- [ ] 所有脚本路径正确（skill-novel-engine/scripts/）
- [ ] sys.path 自动发现项目环境
- [ ] 脚本通过 subprocess 调用可正常工作

## 测试门禁

- [ ] `uv run pytest tests/test_tools.py` 通过
- [ ] 每个工具超时场景测试
- [ ] 无效输入返回正确错误类型

## 审查门禁

- [ ] 无 shell 注入风险（subprocess 参数校验）
- [ ] 脚本路径遍历防护
- [ ] 前端工具面板 loading/error/empty 三态完善

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
