# Checklist: LLM 提供商管理

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## DOC SYNC GATE

- [ ] `docs/modules/engine.md` 已更新 LLM Provider 内容
- [ ] `docs/ARCHITECTURE.md` 已反映 llm provider 模块

## 实现检查

### Provider 管理
- [ ] 4 个 Provider 可配置（OpenAI/Anthropic/Gemini/Ark）
- [ ] Mock Provider 可用
- [ ] Provider CRUD 全流程

### 热切换
- [ ] 路由配置变更即时生效
- [ ] 未指定阶段的阶段回退到 default
- [ ] 主 Provider 失败后自动降级到 fallback

### Mock 降级
- [ ] 测试环境自动使用 Mock
- [ ] Mock 流式输出正常
- [ ] Mock → 真实 Provider 切换无缝

### API Key 安全
- [ ] API Key 日志脱敏正确
- [ ] GET 端点不返回完整 API Key

### 连接状态
- [ ] 启动时自动健康检查
- [ ] 状态在前端 BottomBar 实时显示
- [ ] 用户可手动触发重检

### 前端
- [ ] LLMConfig 配置界面可用
- [ ] Provider 状态在前端可见

## 测试门禁

- [ ] `uv run pytest tests/test_llm_provider.py` 通过
- [ ] 覆盖率 > 80%

## 审查门禁

- [ ] TDD 🔴RED 确认已输出
- [ ] TDD 🟢GREEN 确认已输出
- [ ] API Key 安全审计通过

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
