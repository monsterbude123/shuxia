# 模块: 模型配置 (model-config)

> 域: model-config | 层级: 前后端协同
> 创建: 2026-06-26 | 版本: v0.1
> 关联: [docs/modules/workbench-layout.md](./workbench-layout.md) | Spec L4-265

---

## 职责

提供模型配置的前端 UI（ModelSettings.vue）和后端 API（settings.py models 端点），支持 5 个预定义模型的 API Key 配置、连接测试和默认模型切换。

---

## 5 个预定义模型

| id | name | provider | base_url |
|----|------|----------|----------|
| `gpt-4o` | GPT-4o | openai | `https://api.openai.com/v1` |
| `claude-3.5-sonnet` | Claude 3.5 Sonnet | anthropic | `https://api.anthropic.com` |
| `deepseek-chat` | DeepSeek Chat | deepseek | `https://api.deepseek.com` |
| `qwen-max` | Qwen Max | alibaba | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| `gemini-2.0-flash` | Gemini 2.0 Flash | google | `https://generativelanguage.googleapis.com/v1beta` |

---

## API Key 流程

```
用户输入 API Key
  │
  ├─ 1. 在 ModelSettings.vue 对应模型卡片中填入 API Key
  │     - 输入框 type="password" 掩码显示
  │
  ├─ 2. 点击"测试连接"按钮
  │     - 前端调用 POST /api/settings/models/test
  │     - 后端真实调用一次对应 provider API（max_tokens=5，探测用）
  │     - 超时 15s
  │     - 成功 → 绿色 "✓ 连接成功"
  │     - 失败 → 红色 "✗ 连接失败: {错误信息}"
  │
  ├─ 3. 点击"设为默认"
  │     - 前端调用 PUT /api/settings/models/{id} (is_default=true)
  │     - 该模型卡片高亮（蓝色边框 + "默认" 徽章）
  │     - 其他模型卡片取消高亮
  │
  └─ 4. 保存所有配置后 useModelRouter.availableModels 自动刷新
```

---

## 降级策略

- 无 API Key 配置 → 使用系统默认模型（`useModelRouter` 兜底）
- `GET /api/settings/models` 失败 → 前端使用硬编码默认模型列表
- `POST /api/settings/models/test` 失败 → 显示错误信息，不影响已保存配置
- 模型 Key 存储：DB `settings` 表，key 格式 `model.api_key.{model_id}`，值明文存储（生产环境需 HTTPS 保护传输）

---

## API 端点

### `GET /api/settings/models`

返回全部 5 个模型及其配置状态。

**响应**：
```json
{
  "models": [
    {
      "id": "gpt-4o",
      "name": "GPT-4o",
      "provider": "openai",
      "has_api_key": true,
      "base_url": "",
      "is_default": true
    }
  ]
}
```

### `POST /api/settings/models/test`

测试指定模型的 API Key 有效性。

**请求**：
```json
{ "model_id": "gpt-4o", "api_key": "sk-...", "base_url": "" }
```

**响应**：
```json
{ "success": true, "message": "连接成功" }
```

### `PUT /api/settings/models/{model_id}`

更新模型配置。

**请求**：
```json
{ "api_key": "sk-...", "base_url": "https://...", "is_default": true }
```

**响应**：
```json
{ "success": true, "message": "更新成功" }
```

---

## 前端组件

| 组件 | 路径 | 路由 |
|------|------|------|
| `ModelSettings.vue` | `frontend/src/views/settings/ModelSettings.vue` | `/settings/models` |

### 组件结构

```
ModelSettings.vue
  ├─ 页面标题："模型配置"
  ├─ 5 个模型卡片（v-for 遍历）
  │   ├─ 模型名称 + provider 徽章
  │   ├─ API Key 输入框（type="password"）
  │   ├─ "测试连接" 按钮 + 状态反馈
  │   └─ "设为默认" 按钮
  └─ 底部 "保存" 全局按钮（批量 PUT）
```

---

## 关联

- 路由表：[docs/modules/workbench-layout.md §路由表](./workbench-layout.md#路由表v07-当前状态)
- 数据层：`useModelRouter.ts` composable 消费此 API
- 后端实现：`backend/interfaces/api/v1/settings.py`（L304-460）
- Spec：L4-265 模型配置页完整场景

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-26 | v0.1 | Round 2 W05：新建模块文档（5 模型、API Key 流程、降级策略、3 个 API 端点） |
