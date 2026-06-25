# Spec — 数据层统一

> **关联 Proposal**: [../../proposal.md](../../proposal.md)
> **创建**: 2026-06-25
> **编号体系**: L0-L4，续自 04-22（L2:100+, L3:150+），本 capability 起始 L2-103

---

## ADDED Requirements

### [L2-105] Requirement: 便利模式接入统一 store

#### Scenario: 便利模式的编辑器内容从 tabStore + API 加载，不硬编码

- **WHEN** 用户在便利模式（`/writing/novels`）中打开编辑器
- **THEN** 编辑器内容 SHALL 通过 `tabStore` + 后端 API 加载
- **AND** SHALL NOT 使用硬编码的编辑器初始内容

#### Scenario: 便利模式的 AgentChat 消息从真实 Chat API 获取

- **WHEN** 用户在便利模式下查看 Agent 对话消息
- **THEN** AgentChat 消息 SHALL 通过 `taskPanelStore` 关联的真实 Chat API 响应渲染
- **AND** SHALL NOT 使用硬编码的 mock 消息数组

#### Scenario: 便利模式的伏笔警告从真实 API 获取

- **WHEN** 用户在便利模式下查看伏笔警告
- **THEN** 伏笔警告 SHALL 从后端 `/api/foreshadowing/{novel_id}/warnings` 端点获取
- **AND** SHALL NOT 使用硬编码的 mock 警告数据

#### Scenario: 便利模式接入 taskPanelStore

- **WHEN** 便利模式渲染 TaskPanel
- **THEN** TaskPanel SHALL 从 `taskPanelStore.tasks` 获取任务列表
- **AND** 任务创建/删除 SHALL 通过 `taskPanelStore` 的 action 完成

#### Scenario: 便利模式接入 tabStore

- **WHEN** 便利模式渲染编辑器 Tab 或视图切换
- **THEN** Tab SHALL 从 `tabStore.tabs` 获取
- **AND** 活跃 Tab SHALL 从 `tabStore.activeTab` 获取

#### Scenario: 便利模式接入 useModelRouter

- **WHEN** 用户在便利模式中切换 AI 模型
- **THEN** SHALL 通过 `useModelRouter()` composable 管理
- **AND** 模型选择 SHALL 在便利/专家模式切换后保持

---

### [L3-151] Requirement: 便利模式和专家模式共享同一套后端 API

#### Scenario: 两种模式中的 LLM 调用走同一 endpoint

- **WHEN** 用户在便利模式或专家模式中触发 AI 写作或 Agent 任务
- **THEN** 后端 SHALL 通过同一 `POST /api/writing/{novel_id}/execute` 端点处理
- **AND** SHALL 通过同一 `POST /api/writing/{novel_id}/inline-edit` 端点处理内联编辑

#### Scenario: 两种模式中的建议加载走同一接口

- **WHEN** 用户在便利模式或专家模式中查看 AI 建议
- **THEN** SHALL 通过同一 `getSuggestions(novelId)` 函数获取
- **AND** 建议条渲染 SHALL 一致

#### Scenario: 两种模式中的模型选择共享 useModelRouter

- **WHEN** 用户在便利模式或专家模式中切换 AI 模型
- **THEN** SHALL 通过同一 `useModelRouter()` composable 管理
- **AND** 模型选择 SHALL 在模式切换后保持

---

## 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| 便利模式页面可能存在硬编码数据残留 | MEDIUM | grep 扫描 `/writing/novels` 路由下所有 mock/mock/hardcoded 常量，逐一定位替换 |
| taskPanelStore 的 Chat 消息流是否兼容便利模式 UI | LOW | 便利模式与专家模式共用同一 Chat API，仅 UI 布局不同 |
