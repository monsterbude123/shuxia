# Tasks: LLM 提供商管理

> 版本: v0.1 | 日期: 2026-06-23 | 来源: spec.md v0.1

---

## 任务分解

### 阶段一：抽象层 + Mock

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| L1.1 | 🔴RED 测试: BaseProvider 接口 + Mock 实现 | 2h | 🔴 | chat_completion + stream + health |
| L1.2 | 🔴RED 测试: ProviderFactory 路由 | 2h | 🔴 | 按阶段路由 + 降级 |
| L1.3 | 🟢GREEN 实现: BaseProvider + MockProvider | 2h | 🟢 | 抽象基类 + Mock 流式 |
| L1.4 | 🟢GREEN 实现: ProviderFactory | 2h | 🟢 | config 驱动 + 热切换 |

### 阶段二：4 Provider 实现

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| L2.1 | 🔴RED 测试: OpenAI Provider (mock API) | 2h | 🔴 | chat + stream + health |
| L2.2 | 🟢GREEN 实现: OpenAI + Anthropic + Gemini + Ark | 4h | 🟢 | 继承 BaseProvider |
| L2.3 | 🟢GREEN 实现: 连接状态检测 | 2h | 🟢 | 启动检测 + 定时 + 手动 |

### 阶段三：路由 + 前端

| ID | 任务 | 粒度 | TDD | 要点 |
|----|------|------|-----|------|
| L3.1 | 🟢GREEN 实现: LLM Provider 管理路由 | 2h | 🟢 | CRUD + status + test |
| L3.2 | 🟢GREEN 实现: LLMConfig 前端配置界面 | 3h | 🟢 | Provider 表格 + 路由配置 |
| L3.3 | 🟢GREEN 实现: API Key 脱敏逻辑 | 1h | 🟢 | 日志 + API 返回脱敏 |

---

## 依赖顺序

```
L1.1 → L1.2 → L1.3 → L1.4
                      ↓
                L2.1 → L2.2 → L2.3
                                ↓
                          L3.1 → L3.2 → L3.3
```

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建 |
