# Spec: LLM 提供商管理

> 版本: v0.1 | 日期: 2026-06-23 | 状态: 待实现
> 父需求: [specs/shu-xia/prd.md](../../../specs/shu-xia/prd.md) §3.2.10
> 关联: chapter-writing §五 修正策略 | cpms

---

## 目标

提供统一的 LLM 多 Provider 抽象层——通过 ProviderFactory 支持 OpenAI/Anthropic/Gemini/Ark 四家提供商，统一的 BaseProvider 接口，支持热切换、Mock 降级、API Key 配置管理和连接状态检测。所有管线的 LLM 调用均通过此层，避免直接依赖具体 SDK。

## 非目标

- 不做 Provider 级别的负载均衡/并发控制（v0.7）
- 不做 token 消耗统计和计费（v0.7）
- 不做自定义 Provider 插件机制（v0.7）

---

## 一、Provider 架构

### 1.1 抽象层

```
         ┌─────────────────────┐
         │   llm_client.py     │  ← 统一入口
         │   (对上层透明)        │
         └────────┬────────────┘
                  │
         ┌────────▼────────────┐
         │  ProviderFactory    │  ← 路由
         └────────┬────────────┘
                  │
    ┌─────────────┼─────────────┬─────────────┐
    ▼             ▼             ▼             ▼
OpenAIProvider AnthropicProvider GeminiProvider ArkProvider
```

### 1.2 BaseProvider 接口

```python
class BaseProvider(ABC):
    """所有 Provider 的统一接口。"""

    @abstractmethod
    async def chat_completion(
        self, messages: list[dict], **kwargs
    ) -> ChatResponse: ...

    @abstractmethod
    async def chat_completion_stream(
        self, messages: list[dict], **kwargs
    ) -> AsyncIterator[StreamChunk]: ...

    @abstractmethod
    async def health_check(self) -> bool: ...

    @property
    @abstractmethod
    def provider_name(self) -> str: ...
```

### 1.3 用户故事

- 作为作者，我想要使用多个 AI 提供商并按阶段路由，以便选择最合适的 AI 服务
- 作为测试者，我想要在没有 AI 密钥时使用 Mock 降级，以便验证管线流程
- 作为作者，我想要知道 AI 服务是否可用，以便提前处理连接问题

### 1.4 API

```
GET    /api/llm/providers                     — 列出所有配置的 Provider
POST   /api/llm/providers                     — 添加 Provider 配置
PUT    /api/llm/providers/{id}               — 更新 Provider 配置
DELETE /api/llm/providers/{id}               — 删除 Provider
GET    /api/llm/providers/{id}/status        — 健康检查
PUT    /api/llm/routing                       — 更新路由配置
GET    /api/llm/routing                       — 获取路由配置
POST   /api/llm/providers/{id}/test          — 测试连接
```

---

## 二、多 Provider 热切换

### 2.1 路由配置

```json
{
  "default": "provider_openai_001",
  "stages": {
    "outline_design": "provider_openai_001",
    "chapter_writing": "provider_anthropic_001",
    "review": "provider_gemini_001",
    "foreshadow_plan": "provider_ark_001"
  },
  "fallback": "provider_mock_001",
  "retry": {"max_retries": 3, "backoff_ms": 1000}
}
```

### 2.2 热切换逻辑

1. 用户在前端/API 修改路由配置
2. ProviderFactory 即时重载配置（无需重启服务）
3. 下次 LLM 调用自动使用新配置

### 验收标准

- [ ] 路由配置变更即时生效
- [ ] 未指定阶段的阶段回退到 default
- [ ] 主 Provider 失败后自动降级到 fallback

---

## 三、Mock 降级

### 3.1 降级策略

| 条件 | 降级目标 | 说明 |
|------|---------|------|
| 所有 Provider 不可用 | MockProvider | 返回预定义模拟响应 |
| 测试环境 (`SHUXIA_ENV=test`) | MockProvider | 默认使用 Mock |
| 用户手动切换 | 指定 Provider | 前端切换按钮 |

### 3.2 MockProvider 行为

- `chat_completion`: 返回 `{"content": "[Mock] 章节正文...", "usage": {"total_tokens": 100}}`
- `chat_completion_stream`: 逐 token 流式输出预定义 mock 文本
- `health_check`: 总是返回 true
- 响应延迟可配置（默认 100ms，模拟网络延迟）

### 验收标准

- [ ] 测试环境自动使用 Mock
- [ ] Mock 流式输出正常
- [ ] Mock → 真实 Provider 切换无缝

---

## 四、API Key 配置管理

### 4.1 安全策略

| 约束 | 说明 |
|------|------|
| 本地存储 | API Key 仅存储在本地 SQLite，不上传 |
| 日志脱敏 | API Key 不在日志中记录（仅显示前 4 位 + `****`） |
| API 返回脱敏 | GET providers 返回 `api_key: "sk-********"` |
| 传输加密 | 前端→后端本地 HTTP，不经过公网 |

### 验收标准

- [ ] API Key 日志脱敏正确
- [ ] GET 端点不返回完整 API Key

---

## 五、连接状态检测

### 5.1 检测策略

- 启动时自动检测所有 Provider 健康状态
- 运行中每 5 分钟定时检测
- 用户可手动触发检测
- 状态变更推送到前端（WebSocket 或 SSE）

### 5.2 状态标记

| 状态 | 图标 | 说明 |
|------|------|------|
| `online` | 🟢 | 连接正常 |
| `degraded` | 🟡 | 响应延迟高（>5s） |
| `offline` | 🔴 | 无法连接 |
| `unknown` | ⬜ | 未检测 |

### 验收标准

- [ ] 启动时自动健康检查
- [ ] 状态在前端 BottomBar 实时显示
- [ ] 用户可手动触发重检

---

## 六、影响范围

| 文件 | 变更 |
|------|------|
| `backend/infrastructure/ai/llm_client.py` | 集成 ProviderFactory |
| `backend/infrastructure/ai/providers/base.py` | BaseProvider 抽象 |
| `backend/infrastructure/ai/providers/openai_provider.py` | OpenAI 实现 |
| `backend/infrastructure/ai/providers/anthropic_provider.py` | Anthropic 实现 |
| `backend/infrastructure/ai/providers/gemini_provider.py` | Gemini 实现 |
| `backend/infrastructure/ai/providers/ark_provider.py` | Ark 实现 |
| `backend/infrastructure/ai/providers/mock_provider.py` | Mock 实现 |
| `backend/interfaces/api/v1/llm.py` | **新增** Provider 管理路由 |
| `frontend/src/views/settings/LLMConfig.vue` | **新增** Provider 配置界面 |

---

## 七、风险

| 风险 | 对策 |
|------|------|
| Provider SDK 版本不兼容更新 | 锁定主要版本 + CI 集成测试 |
| API Key 泄露 | 日志脱敏 + API 脱敏 + 本地存储 |
| Provider 间行为差异大 | BaseProvider 统一接口 + Provider 级测试覆盖 |

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | v0.1 | 初始创建：LLM Provider 管理独立 spec |
