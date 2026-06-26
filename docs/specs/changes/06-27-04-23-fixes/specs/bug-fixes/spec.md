# Spec — 工作台 Bug 修复 Round 2 (W01-W11)

> **关联 Plan**: [workbench-round2-plan.md](./workbench-round2-plan.md)
> **创建**: 2026-06-26
> **编号体系**: L4:250+，续自 04-23 round1（L4:200-249），本 round 起始 L4-251

---

## ADDED Requirements

### [L4-251] Requirement: 删除无效的 "代码" tab (W01)

工作台 ModeTabs 移除无效的 "代码" tab，将 modes 从 7 项精简为 6 项。

#### Scenario: 工作台加载时不显示代码 tab

- **WHEN** 用户打开工作台 `/workbench-unified`
- **THEN** ModeTabs SHALL 只显示 follow / agent / editor / doc / settings / terminal 共 6 个 tab
- **AND** SHALL NOT 包含 "代码" tab
- **AND** 已废弃的 `ModeTabs.vue` 独立组件文件 SHALL 被删除（功能已内联到 `WorkbenchLayoutUnified.vue` 的 modes 数组）

#### Scenario: 路由守卫不响应代码 tab

- **WHEN** 用户手动输入 URL 路径 `/workbench-unified?mode=code`
- **THEN** 系统 SHALL 回退到默认 mode（follow），不崩溃、不白屏

---

### [L4-262] Requirement: 智能体布局修复 (W02)

agent mode 下左栏渲染 AgentChat（100% 宽度），右栏使用 AgentInspector 组件替代空面板。

#### Scenario: agent mode 下正确渲染 AgentChat + AgentInspector

- **WHEN** 用户切换到 agent mode（ModeTabs 点击 "智能体" 或路由 `mode=agent`）
- **THEN** 左栏 SHALL 渲染 AgentChat 组件，占满左栏 100% 宽度
- **AND** 右栏 SHALL 渲染 AgentInspector 组件（包装 `<ContextInspector :read-only="true" />`）
- **AND** SHALL NOT 显示空的占位面板或空白区域

#### Scenario: AgentInspector 只读模式

- **WHEN** AgentInspector 组件渲染
- **THEN** 其内部 ContextInspector SHALL 处于只读模式（`readOnly=true`）
- **AND** 用户 SHALL 可查看上下文信息但不可编辑

---

### [L4-263] Requirement: 文档 tab 内容 (W03)

doc mode 渲染 DocBrowserView 组件，提供三栏文档浏览布局。

#### Scenario: doc mode 下渲染 DocBrowserView

- **WHEN** 用户切换到 doc mode（ModeTabs 点击 "文档" 或路由 `mode=doc`）
- **THEN** 主内容区 SHALL 渲染 DocBrowserView 组件
- **AND** SHALL NOT 渲染空白占位或错误内容

#### Scenario: DocBrowserView 三栏布局

- **WHEN** DocBrowserView 组件渲染完成
- **THEN** 左侧栏 SHALL 显示章节树（包名 → 卷 → 章节层级）
- **AND** 中间栏 SHALL 显示文档预览（只读 Markdown 渲染）
- **AND** 右侧栏 SHALL 显示文档元数据（如创建时间、作者、标签等）

#### Scenario: 章节树数据加载失败

- **WHEN** DocBrowserView 加载章节树数据时后端返回错误
- **THEN** 左侧栏 SHALL 显示错误提示信息（如 "加载文档结构失败"）
- **AND** 中间预览区 SHALL 保持空状态，不崩溃

---

### [L4-264] Requirement: 终端 WebSocket 连接 (W04)

终端 mode 通过 WebSocket 连接后端 `/api/v1/terminal/ws`，支持实时的 shell 命令收发，并在连接失败时降级到本地命令模式。

#### Scenario: 打开终端 mode 时建立 WebSocket 连接

- **WHEN** 用户切换到 terminal mode（ModeTabs 点击 "终端" 或路由 `mode=terminal`）
- **THEN** 前端 SHALL 创建 WebSocket 实例，连接 `ws://localhost:8000/api/v1/terminal/ws`
- **AND** 连接成功后 SHALL 在终端面板显示连接成功状态

#### Scenario: 终端命令收发

- **WHEN** WebSocket 连接已建立，用户在终端输入命令（如 `ls`）
- **THEN** 命令 SHALL 通过 WebSocket 发送到后端
- **AND** 后端通过 pty/winpty 执行命令，将输出通过 WebSocket 返回前端
- **AND** 前端 SHALL 在 xterm 终端中实时渲染输出

#### Scenario: 3 秒内未建立连接则降级

- **WHEN** 终端 mode 激活后 WebSocket 连接在 3 秒内未建立（onopen 未触发）
- **THEN** 系统 SHALL 自动降级到本地命令模式
- **AND** 终端顶部 SHALL 显示黄色提示条："终端离线，仅本地命令"
- **AND** 用户的命令 SHALL 通过浏览器本地能力执行（fallback 模式）

#### Scenario: WebSocket 连接断开后自动降级

- **WHEN** 已建立的 WebSocket 连接意外断开（onclose / onerror 触发）
- **THEN** 系统 SHALL 自动降级到本地命令模式
- **AND** 终端顶部 SHALL 显示黄色提示条："终端离线，仅本地命令"
- **AND** 系统 SHALL 尝试每 5 秒重连一次，最多重连 3 次

#### Scenario: 后端 WS 端点带 token 鉴权

- **WHEN** 前端发起 WebSocket 连接请求
- **THEN** 连接请求 SHALL 携带有效的认证 token（作为 query param 或 header）
- **AND** 后端 `/api/v1/terminal/ws` SHALL 校验 token 有效性
- **AND** 无效 token 时 SHALL 拒绝连接（返回 403 / 关闭 WS 握手）

---

### [L4-265] Requirement: 模型配置页 (W05)

新增 `/settings/models` 路由和 ModelSettings 页面，支持 5 个模型的 API Key 配置、连接测试和默认模型设置。

#### Scenario: 导航到模型配置页

- **WHEN** 用户导航到 `/settings/models`
- **THEN** 页面 SHALL 渲染 ModelSettings 组件
- **AND** 页面标题 SHALL 为 "模型配置"

#### Scenario: 显示 5 个模型卡片

- **WHEN** ModelSettings 页面加载完成
- **THEN** SHALL 显示 5 个模型卡片，每卡包含：模型名称、provider 标识
- **AND** 每卡 SHALL 包含 API Key 输入框（`type="password"` 掩码显示）
- **AND** 每卡 SHALL 包含 "测试连接" 按钮
- **AND** 每卡 SHALL 包含 "设为默认" 按钮

#### Scenario: 测试模型连接

- **WHEN** 用户在某个模型卡片中填入 API Key 并点击 "测试连接"
- **THEN** 前端 SHALL 调用 `POST /api/v1/settings/models/test` 发送 API Key
- **AND** 后端 SHALL 验证 API Key 有效性（尝试一次真实 API 调用）
- **AND** 成功时 SHALL 显示绿色 "✓ 连接成功" 提示
- **AND** 失败时 SHALL 显示红色 "✗ 连接失败: {错误信息}" 提示

#### Scenario: 设为默认模型

- **WHEN** 用户点击某模型卡片的 "设为默认" 按钮
- **THEN** 前端 SHALL 调用 `PUT /api/v1/settings/models/{id}` 更新默认状态
- **AND** 该模型卡片 SHALL 高亮显示（如边框变蓝、加 "默认" 徽章）
- **AND** 其他模型卡片 SHALL 取消高亮

#### Scenario: 保存所有模型配置

- **WHEN** 用户修改多个模型的 API Key 后点击底部 "保存" 按钮
- **THEN** 前端 SHALL 批量调用 `PUT /api/v1/settings/models/{id}` 更新
- **AND** 保存成功后 SHALL 显示 "配置已保存" 提示
- **AND** `useModelRouter` composable SHALL 更新 `availableModels` 列表

#### Scenario: API 加载失败

- **WHEN** `GET /api/v1/settings/models` 返回错误
- **THEN** 页面 SHALL 显示错误提示 "加载模型配置失败"
- **AND** SHALL 提供 "重试" 按钮

---

### [L4-266] Requirement: 窗口按钮图标及无障碍 (W06)

工作台窗口控制区的最小化/最大化/关闭按钮使用 lucide 图标并添加 aria-label。

#### Scenario: 窗口控制按钮使用 lucide 图标

- **WHEN** 用户查看工作台窗口控制区（titlebar 右侧）
- **THEN** 最小化按钮 SHALL 使用 lucide `Minus` 图标
- **AND** 最大化按钮 SHALL 使用 lucide `Square` 图标
- **AND** 关闭按钮 SHALL 使用 lucide `X` 图标
- **AND** SHALL NOT 使用文本字符或空元素作为按钮内容

#### Scenario: 窗口按钮有无障碍标签

- **WHEN** 屏幕阅读器解析窗口控制区
- **THEN** 最小化按钮 SHALL 包含 `aria-label="最小化"`
- **AND** 最大化按钮 SHALL 包含 `aria-label="最大化"`
- **AND** 关闭按钮 SHALL 包含 `aria-label="关闭"`

---

### [L4-267] Requirement: 便利/专家模式切换 (W07)

WorkbenchModeSwitch 控件接入 useWorkbenchMode composable，切换时同步更新 mode 状态、路由和 modes 数组。

#### Scenario: 便利模式下 ModeTabs 隐藏高级 tab

- **WHEN** 工作台处于便利模式（`useWorkbenchMode.mode === 'convenience'`）
- **THEN** ModeTabs SHALL 仅显示 follow / editor / doc / settings 共 4 个 tab
- **AND** SHALL NOT 显示 agent / terminal tab

#### Scenario: 专家模式下 ModeTabs 显示全部 tab

- **WHEN** 工作台处于专家模式（`useWorkbenchMode.mode === 'expert'`）
- **THEN** ModeTabs SHALL 显示 follow / agent / editor / doc / settings / terminal 共 6 个 tab

#### Scenario: 模式切换同步路由

- **WHEN** 用户点击 WorkbenchModeSwitch 从便利切换到专家
- **THEN** `useWorkbenchMode.mode` SHALL 更新为 `"expert"`
- **AND** router SHALL 通过 `router.push` 同步更新路由（如从 `/writing/:novelId` 到 `/workbench-unified`）
- **AND** modes 数组 SHALL 根据新模式动态显示/隐藏 tab 项

#### Scenario: 模式切换持久化

- **WHEN** 用户切换模式后
- **THEN** 新模式值 SHALL 写入 `localStorage.setItem("shuxia-workbench-mode", value)`
- **AND** 下次页面加载时 SHALL 读取该值恢复对应模式

---

### [L4-268] Requirement: 面板折叠 (W08)

所有面板（Left / Agent / Editor / Right / Bottom）支持通过 PanelHeaderCollapse 组件折叠，折叠状态使用 v-show 隐藏（不卸载组件），并持久化到 localStorage。

#### Scenario: 点击面板折叠按钮隐藏内容

- **WHEN** 用户点击任意面板头部的折叠按钮（PanelHeaderCollapse 组件）
- **THEN** 该面板内容区 SHALL 使用 `v-show="!collapsed"` 隐藏
- **AND** 面板内容组件 SHALL NOT 被卸载（状态保留）
- **AND** 折叠按钮图标 SHALL 变为展开方向（如从 `ChevronUp` 变为 `ChevronDown`）

#### Scenario: 再次点击展开面板

- **WHEN** 面板处于折叠状态，用户再次点击折叠按钮
- **THEN** 该面板内容区 SHALL 使用 `v-show` 重新显示
- **AND** 之前的状态（如滚动位置、选中项）SHALL 保持不变

#### Scenario: 折叠状态持久化到 localStorage

- **WHEN** 用户折叠或展开任意面板
- **THEN** 面板折叠状态 SHALL 写入 `localStorage`（如 key `shuxia-panel-visibility`）
- **AND** 下次页面加载时 SHALL 从 localStorage 恢复各面板的折叠状态

#### Scenario: PanelHeaderCollapse 组件可复用

- **WHEN** PanelHeaderCollapse 被挂载到不同面板
- **THEN** 其 props `collapsed` / `side` / `title` SHALL 正确控制显示
- **AND** emit `toggle` 事件 SHALL 触发父组件更新对应面板的 collapsed 状态

---

### [L4-269] Requirement: 终端管线统一 (W09)

WorkbenchBottomPanel 的 pipeline tab 统一使用 PipelineView 组件，替换旧的 PipelinePanel。

#### Scenario: 底栏 pipeline tab 渲染 PipelineView

- **WHEN** 用户在 WorkbenchBottomPanel 中切换 activeTab 为 `"pipeline"`
- **THEN** 底栏内容区 SHALL 渲染 `views/PipelineView.vue` 组件
- **AND** SHALL NOT 渲染旧的 `PipelinePanel.vue` 组件

#### Scenario: PipelineView 功能完整

- **WHEN** PipelineView 渲染完成
- **THEN** SHALL 显示写作管线步骤（如构思 → 大纲 → 初稿 → 修改 → 定稿）
- **AND** 各步骤状态 SHALL 从 taskPanelStore 获取
- **AND** 用户 SHALL 可点击步骤查看详情

---

### [L4-270] Requirement: 编辑器布局修复 (W10)

editor mode 下 rightPanel 仅显示 inspector tab，关闭 files tab。

#### Scenario: editor mode 下 rightPanel 仅显示 inspector

- **WHEN** 用户切换到 editor mode（ModeTabs 点击 "编辑器" 或路由 `mode=editor`）
- **THEN** 右侧面板 SHALL 仅显示 inspector tab
- **AND** SHALL NOT 显示 files tab（文件树 tab 被隐藏）
- **AND** rightPanel 的 tab 切换器 SHALL 不渲染 files tab 选项

#### Scenario: editor mode 下 editor 区域占满可用空间

- **WHEN** editor mode 下 rightPanel 隐藏了 files tab
- **THEN** 编辑器区域（Monaco Editor）SHALL 自动扩展填充释放的宽度
- **AND** 布局 SHALL 不出现空白间隙

---

### [L4-271] Requirement: Skill CRUD 入口 (W11)

WorkbenchRightPanel 的 skills tab 底部提供 "管理全部 Skills →" 跳转按钮，引导用户到 `/settings/skills` 进行完整 CRUD 操作。

#### Scenario: skills tab 底部显示管理入口

- **WHEN** 用户在 WorkbenchRightPanel 中切换 activeTab 为 `"skills"`
- **THEN** skills 内容区底部 SHALL 显示 "管理全部 Skills →" 按钮
- **AND** 按钮 SHALL 包含右箭头图标

#### Scenario: 点击管理按钮跳转到 Skills 管理页

- **WHEN** 用户点击 "管理全部 Skills →" 按钮
- **THEN** 系统 SHALL 通过 `$router.push('/settings/skills')` 跳转
- **AND** `/settings/skills` 路由 SHALL 渲染 SkillManager 组件
- **AND** SkillManager 组件 SHALL 提供完整的 Skill CRUD 功能（创建 / 查看 / 编辑 / 删除）

#### Scenario: SkillManager 页面可用

- **WHEN** 用户到达 `/settings/skills` 页面
- **THEN** 页面 SHALL 显示已有 Skills 列表
- **AND** 包含 "新建 Skill" 按钮
- **AND** 每个 Skill 项支持编辑和删除操作

---

## 风险

| 风险 | 等级 | 缓解 |
|------|------|------|
| switchMode 矩阵改动影响已有 tab 行为 | MEDIUM | 实施前 gitnexus_impact `WorkbenchLayoutUnified.vue` switchMode，列出所有调用方 |
| 后端 WS 端点开发延迟阻塞 W04 | LOW | 后端 WS 可作为独立 commit 先行合并，前端等待 |
| 面板折叠 v-show 未正确保留组件状态导致滚动/焦点丢失 | LOW | 折叠单元测试验证状态保留；严格用 v-show 不用 v-if |
| DocBrowserView 三栏数据加载并发导致性能问题 | LOW | 三栏数据各自独立加载，失败不影响其他栏 |
| 模型 API Key 明文传输风险 | MEDIUM | 前端 `type="password"` 掩码 + 后端 token 鉴权 + HTTPS（生产环境） |
| 便利/专家模式切换时 localStorage 写入与路由切换竞态 | LOW | useWorkbenchMode 内部用 nextTick 保证顺序 |
| WorkbenchModeSwitch 与 useWorkbenchMode 状态不同步 | LOW | 组件 v-model 绑定 composable 的 mode ref，单向数据流 |
