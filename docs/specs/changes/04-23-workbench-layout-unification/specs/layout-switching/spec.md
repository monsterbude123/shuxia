# Spec — 模式切换机制

> **关联 Proposal**: [../../proposal.md](../../proposal.md)
> **创建**: 2026-06-25
> **编号体系**: L0-L4，续自 04-22（L4:200+），本 capability 起始 L4-207

---

## ADDED Requirements

### [L4-207] Requirement: 工作台支持便利/专家双模式切换

便利模式面向轻量写作场景（编辑器 + AgentChat），专家模式面向深度写作工程场景（7 ModeTab + TaskPanel + ContextInspector + 文件树）。两种模式共享底层 store，切换时状态自然保持。

#### Scenario: 首次加载无偏好默认便利模式

- **WHEN** 用户首次访问工作台（任意路由进入），且 localStorage 中不存在键 `shuxia-workbench-mode`
- **THEN** 系统 SHALL 默认渲染便利模式（`/writing/novels` 页面）
- **AND** 页面 SHALL 包含编辑器、AgentChat、伏笔警告底栏

#### Scenario: 初始化时读取 localStorage 中的模式偏好

- **WHEN** 工作台加载时
- **THEN** 系统 SHALL 从 localStorage 键 `shuxia-workbench-mode` 读取用户偏好
- **AND** 若值为 `"convenience"`，SHALL 渲染便利模式（`/writing/novels` 页面）
- **AND** 若值为 `"expert"`，SHALL 渲染专家模式（`/workbench-unified` 页面）
- **AND** 若值无效（非 `"convenience"` 也非 `"expert"`），SHALL 回退默认便利模式

#### Scenario: Switch 控件可见且显示当前模式

- **WHEN** 工作台渲染完成（便利模式或专家模式）
- **THEN** SHALL 在 StatusBar 或 TopBar 区域显示模式切换 Switch 控件（toggle 开关）
- **AND** Switch 控件 SHALL 明确展示当前模式：便利 / 专家
- **AND** Switch 控件 SHALL 在便利模式时开关处于"左"侧，专家模式时处于"右"侧（或同等视觉区分）

#### Scenario: 切换模式实时生效

- **WHEN** 用户拨动 Switch 控件从便利模式切换到专家模式
- **THEN** 系统 SHALL 立即切换渲染为 `/workbench-unified` 页面（WorkbenchLayoutUnified.vue）
- **AND** 页面 SHALL 包含 7 个 ModeTab、TaskPanel、ContextInspector、文件树
- **AND** 切换过程 SHALL 不丢失 novelId（两种模式共享同一路由 `/writing/:novelId`）

#### Scenario: 切换模式后 localStorage 持久化

- **WHEN** 用户拨动 Switch 控件切换模式
- **THEN** 系统 SHALL 立即写入 `localStorage.setItem("shuxia-workbench-mode", value)`（`"convenience"` 或 `"expert"`）
- **AND** 下次页面加载时 SHALL 使用该持久化值渲染对应模式

#### Scenario: 两种模式均能正确接收路由参数

- **WHEN** 工作台以 `/writing/:novelId` 路由加载
- **THEN** 不论当前处于便利模式还是专家模式，均 SHALL 正确接收 `novelId` 参数
- **AND** novelId SHALL 正确传递到 taskPanelStore、tabStore、editorStore 等共享 store
- **AND** 在便利模式与专家模式之间切换时，novelId SHALL 保持不变

---

## 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| 便利/专家模式频繁切换导致组件重复挂载 | LOW | 切换模式本质是路由切换（`/writing/novels` ↔ `/workbench-unified`），Vue Router 缓存策略 + 共享 store 保证状态不丢失 |
| localStorage 写入频繁导致卡顿 | LOW | 模式切换是低频操作，仅在用户主动拨动 Switch 时写入 |
| 专家模式功能复杂度对轻量用户造成困惑 | MEDIUM | 默认便利模式，仅高级用户主动解锁专家模式；提供 tooltip 说明两种模式适用场景 |
