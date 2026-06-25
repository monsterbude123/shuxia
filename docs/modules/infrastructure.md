# 模块: 基础设施 (infrastructure)

> 域: infrastructure | DDD 层: 基础设施层
> 关联: `docs/architecture.md` §4 | `docs/modules/subculture.md` | `docs/modules/engine.md`

---

## 职责

为亚文化管理和写作引擎两大核心域提供底层支撑：AI 服务接入、提示词中央管理、数据持久化、语义嵌入和文件系统操作。

## 子模块

| 子模块 | 路径 | 状态 |
|--------|------|------|
| LLM Client | `infrastructure/ai/llm_client.py` | ✅ |
| CPMS 提示词管理 | `infrastructure/ai/cpms/manager.py` | ✅ |
| Provider 抽象基类 | `infrastructure/ai/providers/base.py` | ✅ |
| OpenAI Provider | `infrastructure/ai/providers/openai_provider.py` | ✅ |
| Provider 工厂 | `infrastructure/ai/providers/provider_factory.py` | ✅ |
| Subculture SQL Schema | `infrastructure/persistence/schema/subculture.sql` | ✅ |
| Writing SQL Schema | `infrastructure/persistence/schema/writing.sql` | ✅ |

## 数据表

| 表 | DDL | 状态 |
|----|-----|------|
| packages | `infrastructure/persistence/schema/subculture.sql` | ✅ |
| documents | 同上 | ✅ |
| categories | 同上 | ✅ |
| query_chains | 同上 | ✅ |
| validations | 同上 | ✅ |
| dimensions | 同上 | ⚠️ v0.6 |
| settings | 同上 | ✅ |
| novels | `infrastructure/persistence/schema/writing.sql` | ✅ |
| chapters | 同上 | ✅ |
| beat_sheets | 同上 | ✅ |
| storylines | 同上 | ✅ |
| foreshadows | 同上 | ✅ |
| bibles | 同上 | ✅ |
| prompt_nodes | 同上 | ✅ |
| llm_configs | 同上 | ✅ |
| novel_snapshots | 同上 | ✅ |
| outlines | 同上 | ⚠️ v0.6 |
| volume_skeletons | 同上 | ⚠️ v0.6 |
| chapter_cast | 同上 | ⚠️ v0.6 |
| character_arcs | 同上 | ⚠️ v0.6 |
| character_trails | 同上 | ⚠️ v0.6 |
| chat_logs | 同上 | ⚠️ v0.6 |
| agents | 同上 | ✅ v0.4 |
| skills | 同上 | ✅ v0.4 |
| rules | 同上 | ✅ v0.4 |
| agent_skills | 同上 | ✅ v0.4 |
| agent_rules | 同上 | ✅ v0.4 |
| agent_tools | 同上 | ✅ v0.4 |
| task_templates | 同上 | ✅ v0.4 |
| task_history | 同上 | ✅ v0.4 |

## AI 服务接入架构

```
用户配置 ──→ LLM Client (llm_client.py)
                │
                ▼
         Provider Factory (provider_factory.py)
           ├── OpenAI Provider → gpt-4o, gpt-5.2
           ├── Anthropic Provider → claude-sonnet-4
           ├── Google Gemini Provider → gemini-2.5-flash
           ├── Ark Provider → deepseek-v3
           └── Mock 降级 (测试环境)
                │
                ▼
         CPMS 提示词管理 (manager.py)
           6 类别 × 80+ 节点
           {var} 变量插值 + version 追踪
```

## CPMS 提示词类别

| 类别 | 节点数 | 用途 |
|------|--------|------|
| system | 5 | 系统级约束（宪法公约/文风公约） |
| design | 15 | 剧情设计（大纲/故事线/伏笔/角色关系） |
| voice | 10 | 文风适配（多题材 × N 风格） |
| prose | 8 | 正文生成（场景/对话/描写） |
| beat | 12 | 节拍规划（节拍类型 × 叙事策略） |
| review | 30+ | 审查（宪法/术语/角色/剧情/文风/结构） |

## LLM Provider 支持矩阵

| Provider | 模型示例 | 状态 |
|----------|---------|------|
| OpenAI | gpt-4o, gpt-5.2 | ✅ |
| Anthropic | claude-sonnet-4-20250514 | ✅ |
| Google Gemini | gemini-2.5-flash | ✅ |
| Ark (火山引擎) | deepseek-v3 | ✅ |
| Mock | 模拟响应（测试用） | ✅ |

---

## 关联

- 被 `subculture` 域调用：导入时向量化文档（embedding_service → ChromaDB）
- 被 `engine` 域调用：LLM 写作生成 + CPMS 提示词 + State 持久化
- 被 `interfaces` 层路由间接使用（通过核心域中转）
- 不调用任何上层模块（DDD 铁律：基础设施层不依赖上层）

---

## 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-25 | v0.7 | 04-22 工作台整合：新增 agents/skills/rules/agent_skills/agent_rules/task_templates/task_history 数据表 |
| 2026-06-23 | v0.6 | 初始创建：从 SDD 缺口扫描补全基础设施层模块文档 |
