# Spec — 便利模式

> **关联 Proposal**: [../../proposal.md](../../proposal.md)
> **创建**: 2026-06-25
> **编号体系**: L0-L4，续自 route-refactoring（L4-214），本 capability 起始 L4-215

---

## ADDED Requirements

### [L4-215] Requirement: 预置提示词模板

#### Scenario: Chat 面板展开时显示常用操作卡片

- **WHEN** 用户在便利模式（`/writing/novels`）下 Chat 面板处于展开状态
- **THEN** Chat 面板顶部 SHALL 显示 3-5 个常用操作卡片/按钮
- **AND** 卡片内容 SHALL 包含至少以下操作："继续写下一段"、"检查伏笔"、"润色文笔"、"扩写场景"、"生成对话"

#### Scenario: 点击模板卡片自动填入提示词

- **WHEN** 用户点击任一模板卡片（如"继续写下一段"）
- **THEN** 对应提示词 SHALL 自动填入 Chat 输入框
- **AND** 填入后输入框 SHALL 处于可编辑状态（用户可修改后再发送）
- **AND** 发送按钮 SHALL 从 disabled 变为 enabled

#### Scenario: 模板列表可通过配置管理

- **WHEN** 需要新增或修改提示词模板
- **THEN** 模板列表 SHALL 通过 JSON 配置文件或前端常量定义管理
- **AND** SHALL NOT 依赖后端 API 获取模板数据
- **AND** 模板定义 SHALL 包含 `label`（展示文字）和 `prompt`（填入内容）两个字段

#### Scenario: 模板卡片不影响 Chat 原有功能

- **WHEN** 模板卡片显示在 Chat 面板中
- **THEN** 用户 SHALL 仍可手动输入任意提示词（不点击任何模板）
- **AND** `@agent` 和 `/skill` 引导文案 SHALL 仍可见
- **AND** 模板卡片 SHALL NOT 遮挡或替换原有输入框区域

---

### [L4-216] Requirement: 一键操作按钮

#### Scenario: 编辑器选中内容后"AI 编辑"按钮可用

- **WHEN** 用户在编辑器中选择了一段文本内容
- **THEN** 工具栏中的"AI 编辑"按钮 SHALL 从 disabled 变为 enabled

#### Scenario: "AI 编辑"按钮点击弹出快捷菜单

- **WHEN** 用户点击工具栏中已 enabled 的"AI 编辑"按钮
- **THEN** SHALL 弹出快捷菜单，包含以下选项：润色、扩写、缩写、改风格
- **AND** 菜单 SHALL 在"AI 编辑"按钮附近显示（dropdown 或 popover）

#### Scenario: 快捷菜单选项触发对应 AI 操作

- **WHEN** 用户在快捷菜单中点击某一选项（如"润色"）
- **THEN** 系统 SHALL 将选中的文本内容和对应操作指令传递给 Agent 处理
- **AND** 操作结果 SHALL 以可接受/拒绝的 Diff 形式呈现在编辑器中

#### Scenario: 未选中内容时"AI 编辑"按钮保持 disabled

- **WHEN** 编辑器中无选中内容
- **THEN** "AI 编辑"按钮 SHALL 保持 disabled 状态
- **AND** 点击 SHALL NOT 触发任何动作

#### Scenario: 编辑器无焦点时点击外部不触发菜单关闭异常

- **WHEN** 快捷菜单已打开
- **THEN** 点击菜单外部区域（不含按钮自身）SHALL 关闭菜单
- **AND** 点击按钮自身 SHALL toggle 菜单开关

---

### [L4-217] Requirement: 便利模式底栏

#### Scenario: 底栏保持写作辅助信息

- **WHEN** 便利模式渲染完成
- **THEN** 底栏 SHALL 包含字数统计显示
- **AND** SHALL 包含伏笔警告信息（如"⚠ 伏笔#7已10章未回收"）
- **AND** SHALL 包含重复词警告信息（如"⚠ '冷笑'×87"）
- **AND** SHALL 包含保存状态通知（如"已保存"）

#### Scenario: 底栏不出现专家模式控件

- **WHEN** 便利模式底栏渲染
- **THEN** 底栏 SHALL NOT 包含 DAG Builder（管线编排控件）
- **AND** SHALL NOT 包含专家模式的 ModeTab 切换控件
- **AND** SHALL NOT 包含管线面板、终端面板等复杂面板的入口

#### Scenario: 底栏信息随写作状态实时更新

- **WHEN** 用户在编辑器中修改文本内容（增加或删除文字）
- **THEN** 底栏字数统计 SHALL 实时更新
- **AND** 自动保存后保存通知 SHALL 更新为"已保存"

---

### [L4-218] Requirement: 模式切换控件位置

#### Scenario: 便利模式下 Switch 控件在 TopBar 右侧可见

- **WHEN** 用户在便利模式（`/writing/novels`）下
- **THEN** 模式切换 Switch 控件 SHALL 在 TopBar 右侧区域可见
- **AND** 当前模式标签 SHALL 显示为"便利模式"

#### Scenario: 专家模式下 Switch 控件位置一致

- **WHEN** 用户在专家模式（`/workbench-unified`）下
- **THEN** 模式切换 Switch 控件 SHALL 在 TopBar 右侧或底栏区域可见
- **AND** 当前模式标签 SHALL 显示为"专家模式"
- **AND** Switch 控件在两模式间的位置 SHALL 保持用户可预期（不在两模式间跳动到截然不同的位置）

#### Scenario: Switch 切换后模式标签即时更新

- **WHEN** 用户操作 Switch 从"便利模式"切换到"专家模式"
- **THEN** 模式标签 SHALL 即时更新为"专家模式"
- **AND** 用户再次切回时 SHALL 即时更新为"便利模式"

#### Scenario: Switch 偏好持久化

- **WHEN** 用户切换模式
- **THEN** 系统 SHALL 将当前模式写入 `localStorage.setItem("shuxia-workbench-mode", value)`
- **AND** value 为 `"convenience"` 或 `"expert"`
- **AND** 下次加载时 SHALL 读取该值决定初始模式

---

## 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| 预置模板更新需改前端代码或配置文件 | LOW | 模板定义集中在单一 JSON/常量文件中，修改即生效，免后端部署 |
| "AI 编辑"快捷菜单与现有编辑器工具栏按钮冲突 | LOW | 使用独立的 dropdown 组件，不修改现有按钮绑定 |
| Switch 控件在便利/专家两模式间位置不一致造成用户困惑 | LOW | 统一放在 TopBar 右侧，两模式位置一致 |
