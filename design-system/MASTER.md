# ShuXia 设计系统 · MASTER

> **版本**: 1.0.0
> **状态**: approved
> **创建**: 2026-06-23
> **最后更新**: 2026-06-23
> **适用范围**: 书侠 ShuXia 桌面应用全局 UI/UX 设计

---

## 1. 品牌标识（Brand）

| 属性 | 值 |
|------|-----|
| **产品名称** | 书侠 ShuXia |
| **定位** | 亚文化世界观管理 + AI 写作引擎 |
| **类型** | 桌面应用（Windows / macOS / Linux） |
| **用户画像** | 网文作者、世界观构建者、剧情策划 |
| **设计哲学** | AI 辅助但不替代作者决策；门禁不可跳过；离线优先，数据主权归作者 |

### 品牌语调
- **专业但不冰冷**：使用创作者能理解的语言，避免过度技术化
- **硬核但不傲慢**：承认复杂度，提供引导而非隐藏
- **中文优先**：所有面向用户的文案使用中文

### 品牌图标
- 使用 Lucide 图标集中的 `BookOpen` 作为品牌标识图标
- 版本标记使用等宽字体（Fira Code），格式 `v0.6.0`

---

## 2. 设计原则（Design Principles）

### P1 · 数据密度优先
写作 IDE 不是消费应用，屏幕空间是创作资源。在保持可读性的前提下，最大化信息展示密度。使用小字号密排（10–14px 主体），减少空白浪费。

### P2 · 深色沉浸
深色 OLED 背景减少长时间写作的眼部疲劳。所有界面强制深色模式，不提供主题切换。色彩对比度满足 WCAG AA（正文 ≥ 4.5:1）。

### P3 · 门禁可见
所有 AI 生成结果必须经过人工审阅门禁。门禁状态在界面上明确可见，不可隐藏、不可跳过、不可超时自动通过。

### P4 · 渐进披露
默认展示关键信息，详情按需展开。写作工作台四区域布局遵循"总览→细节"的认知流。避免信息过载。

### P5 · 键盘优先
核心操作必须支持键盘快捷键。命令面板（Ctrl+K）作为统一入口。所有可交互元素具备可见焦点环。

### P6 · 容错降级
网络断开、AI 服务不可用、数据异常时，界面优雅降级而非崩溃。提供清晰的状态说明和恢复路径。

---

## 3. 色彩系统（Colors）

### 3.1 色板

| 角色 | 色值 | 用途 |
|------|------|------|
| `--shuxia-bg-deep` | `#0B1120` | 全局背景 |
| `--shuxia-bg-base` | `#0B1120` | 内容区背景（别名） |
| `--shuxia-bg-surface` | `#1A2235` | 卡片/面板 |
| `--shuxia-bg-elevated` | `#232D42` | 悬浮层/弹出面板 |
| `--shuxia-bg-code` | `#0F1729` | 代码/编辑器背景 |
| `--shuxia-border` | `rgba(148,163,184,0.12)` | 分割线/边框 |
| `--shuxia-divider` | `rgba(148,163,184,0.08)` | 细分隔线 |
| `--shuxia-accent` | `#818CF8` | 主色（Indigo-400） |
| `--shuxia-accent-hover` | `#A5B4FC` | 主色悬停（Indigo-300） |
| `--shuxia-accent-soft` | `rgba(129,140,248,0.12)` | 主色弱背景 |
| `--shuxia-success` | `#10B981` | 成功/完成 |
| `--shuxia-warning` | `#F59E0B` | 警告/待确认 |
| `--shuxia-error` | `#EF4444` | 错误/断裂 |
| `--shuxia-info` | `#3B82F6` | 进行中/信息 |
| `--shuxia-text-primary` | `#E2E8F0` | 正文 |
| `--shuxia-text-secondary` | `#94A3B8` | 辅助文字 |
| `--shuxia-text-muted` | `#64748B` | 禁用/占位 |

### 3.2 使用规则

1. **背景层级**：`bg-deep` → `bg-surface` → `bg-elevated`，逐级抬升，不可跳级
2. **主色使用**：仅用于交互元素（按钮、链接、选中态），不用于大块背景
3. **状态色**：success/warning/error/info 仅用于状态指示，不用于装饰
4. **文字层级**：正文→辅助→禁用，颜色逐级减弱，不可颠倒
5. **高亮文字**：关键数据、数字、关键字可使用 `--shuxia-accent` 强调

### 3.3 对比度合规

| 组合 | 对比度 | WCAG |
|------|--------|------|
| `text-primary` on `bg-deep` | ~12.5:1 | AAA ✅ |
| `text-secondary` on `bg-deep` | ~6.5:1 | AA ✅ |
| `text-muted` on `bg-deep` | ~3.8:1 | — ⚠️（仅用于非关键信息） |
| `accent` on `bg-deep` | ~5.2:1 | AA ✅ |

---

## 4. 字体系统（Typography）

### 4.1 字体族

| 角色 | 字体 | 用途 |
|------|------|------|
| 等宽标题 | `"Fira Code", "Cascadia Code", monospace` | 标题、代码、品牌文字 |
| 正文 | `system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif` | 正文、UI 标签 |
| 编辑器 | `"Fira Code", "Cascadia Code", "JetBrains Mono", monospace` | Markdown 编辑区 |

### 4.2 字号阶梯

| 标签 | 字号 | 行高 | 用途 |
|------|------|------|------|
| `text-2xs` | 10px | 1.4 | 标签、角标、快捷键提示 |
| `text-xs` | 11px | 1.4 | 辅助信息、表格小字 |
| `text-sm` | 12px | 1.5 | UI 标签、侧边栏文字、菜单 |
| `text-base` | 13px | 1.5 | 正文默认、列表、卡片内容 |
| `text-md` | 14px | 1.5 | 卡片标题、次要标题 |
| `text-lg` | 16px | 1.5 | 面板标题、页面标题 |
| `text-xl` | 18px | 1.4 | 区域标题 |
| `text-2xl` | 20px | 1.3 | 页面大标题 |
| `text-3xl` | 24px | 1.3 | Hero 标题（首页） |

### 4.3 长文阅读

| 属性 | 值 |
|------|-----|
| 字号 | 14px（正文）/ 13px（密集视图） |
| 行高 | 1.7 |
| 字间距 | 0.02em（中文长文） |
| 最大宽度 | 720px（正文列） |
| 段落间距 | 1em |

### 4.4 CSS 变量

```css
--shuxia-font-mono: "Fira Code", "Cascadia Code", monospace;
--shuxia-font-body: system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
--shuxia-font-editor: "Fira Code", "Cascadia Code", "JetBrains Mono", monospace;
```

---

## 5. 间距系统（Spacing）

### 5.1 基础单位：4px

| Token | 值 | 用途 |
|-------|-----|------|
| `space-1` | 4px | 极小间距（icon-text） |
| `space-2` | 8px | 紧凑间距（标签组、内联元素） |
| `space-3` | 12px | 默认内边距（卡片内、表单组内） |
| `space-3.5` | 14px | 特殊间距（侧边栏 padding） |
| `space-4` | 16px | 标准间距（卡片间距、区域间距） |
| `space-5` | 20px | 加宽间距（面板间距） |
| `space-6` | 24px | 区域分隔 |
| `space-8` | 32px | 大区间距（页面区块） |
| `space-10` | 40px | Hero 区域间距 |

### 5.2 CSS 变量

```css
--shuxia-space-xs: 4px;
--shuxia-space-sm: 8px;
--shuxia-space-md: 12px;
--shuxia-space-lg: 16px;
--shuxia-space-xl: 20px;
--shuxia-space-2xl: 24px;
--shuxia-space-3xl: 32px;
--shuxia-space-4xl: 40px;
```

---

## 6. 圆角（Border Radius）

| Token | 值 | 用途 |
|-------|-----|------|
| `radius-sm` | 7px | 小型元素：按钮、标签、输入框 |
| `radius-md` | 9px | 标准组件：卡片、面板、菜单 |
| `radius-lg` | 12px | 大型容器：模态框、抽屉、图表容器 |

### CSS 变量

```css
--shuxia-radius-sm: 7px;
--shuxia-radius-md: 9px;
--shuxia-radius-lg: 12px;
```

---

## 7. 阴影与效果（Shadows & Effects）

### 7.1 阴影层级

| 层级 | 阴影 | 用途 |
|------|------|------|
| `shadow-card` | `0 2px 8px rgba(0,0,0,0.3)` | 卡片、面板抬高 |
| `shadow-dropdown` | `0 4px 16px rgba(0,0,0,0.4)` | 下拉菜单、弹出框 |
| `shadow-modal` | `0 8px 32px rgba(0,0,0,0.5)` | 对话框、模态框 |
| `shadow-overlay` | `0 16px 48px rgba(0,0,0,0.6)` | 命令面板、全局遮罩 |

### 7.2 发光效果（Minimal Glow）

仅用于关键状态强调，不可滥用：

```css
/* 文字发光 - 用于强调关键词 */
text-shadow: 0 0 10px rgba(129,140,248,0.5);

/* 元素发光 - 用于焦点/激活态 */
box-shadow: 0 0 0 2px rgba(129,140,248,0.3);
```

### 7.3 玻璃面板（Backdrop Blur）

```css
backdrop-filter: blur(12px);
background: rgba(26,34,53,0.85);
```

适用于：命令面板、右键菜单、悬浮工具栏。

### 7.4 过渡动画

| 类型 | 时长 | 缓动 | 用途 |
|------|------|------|------|
| 微交互 | 150ms | `ease` | hover、focus、toggle |
| 标准过渡 | 200ms | `ease-in-out` | 展开/折叠、面板切换 |
| 入场动画 | 300ms | `ease-out` | 模态框、抽屉、通知 |
| 打字动画 | — | 逐字 | SSE 流式正文 |

```css
--shuxia-transition-fast: 150ms ease;
--shuxia-transition-base: 200ms ease-in-out;
--shuxia-transition-slow: 300ms ease-out;
```

---

## 8. Z-Index 层级

| 层级 | z-index | 组件 |
|------|---------|------|
| 底层 | 0 | 页面内容 |
| 下拉层 | 10 | 下拉菜单、Select 弹出 |
| 对话框层 | 20 | 对话框（Dialog）、抽屉（Drawer） |
| 命令面板层 | 30 | 命令面板（Ctrl+K） |
| 通知层 | 50 | 通知提示（Toast/Notification） |
| 全局遮罩层 | 100 | Loading 全屏遮罩、全局遮罩 |

### 规则

1. 同一层级内使用文档流顺序，不手动设置 z-index
2. 跨层级组件必须声明 z-index
3. 禁止使用 `z-index: 9999` 等魔法数字
4. 嵌套弹窗时，子弹窗 z-index = 父弹窗 z-index + 1

---

## 9. 图标规范（Icons）

### 9.1 图标集

使用 **Lucide** 图标集（`lucide-vue-next`），禁止使用 emoji 作为功能图标。

### 9.2 尺寸

| 场景 | 尺寸 |
|------|------|
| 菜单图标 | 16px |
| 按钮图标 | 16px |
| 列表项图标 | 14px |
| 树节点图标 | 16px |
| 品牌图标 | 22px |
| 状态指示灯 | 6px–8px |

### 9.3 功能图标映射

| 功能 | Lucide 图标 |
|------|------------|
| 品牌 | `BookOpen` |
| 导入 | `Upload` |
| 设置 | `Settings` |
| 写作/编辑 | `Edit` / `PenLine` |
| 搜索 | `Search` |
| 命令面板 | `Zap` |
| 面包屑展开 | `ChevronDown` |
| 返回 | `ArrowLeft` |
| 刷新 | `RefreshCw` |
| 浅色/深色切换 | `Sun` / `Moon` |
| 管线 | `GitBranch` |
| 角色管理 | `Users` |
| 角色轨迹（动线）| `Route` |
| 伏笔追踪 | `Target` |
| 设计总览 | `Monitor` |
| 审计 | `ClipboardCheck` |
| 文件/文档 | `FileText` |
| 包 | `Package` |
| 章节 | `BookOpen` |
| 世界观 | `Globe` |
| 对话 | `MessageSquare` |
| 图表 | `BarChart3` |
| 关闭 | `X` |

---

## 10. 动效规范（Motion）

### 10.1 许可动画

| 动画 | 用途 | 限制 |
|------|------|------|
| 淡入/淡出 | 页面过渡、组件挂载/卸载 | 150ms |
| 滑入/滑出 | 侧边栏、面板展开/折叠 | 200ms |
| 缩放 | 对话框/命令面板入场 | 300ms ease-out |
| 逐字输出 | SSE 流式正文 | 不限时 |
| 脉冲发光 | 状态指示灯（运行中） | 仅状态指示 |
| 骨架屏 | 加载占位 | shimmer 效果 |

### 10.2 禁止动画

- ❌ 弹跳/弹簧效果
- ❌ 旋转加载（除必要 loading 指示器）
- ❌ 视差滚动
- ❌ 连续动画装饰（粒子、雪花等）
- ❌ 页面切换 3D 翻转

### 10.3 prefers-reduced-motion

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

- SSE 流式输出的打字动画在 `prefers-reduced-motion` 时直接全部展示
- 脉冲动画替换为静态颜色

---

## 11. 布局规范（Layout）

### 11.1 ADR-100 四区域写作工作台

```
┌──────────────────────────────────────────────────┐
│ TopBar (44px)                                     │
│ [品牌] NovelSwitcher | 面包屑 | [搜索] [命令面板K] │
├────────┬─────────────────────────────┬────────────┤
│Sidebar │      Main Content           │  Right     │
│220px   │      (flex:1)              │  Panel     │
│        │                             │  360px     │
│ 目录树  │                             │  可选      │
│        │                             │            │
│        │                             │            │
├────────┴─────────────────────────────┴────────────┤
│ BottomBar (36px)                                   │
│ LLMStatus | WordCount | Notification | SaveStatus  │
└──────────────────────────────────────────────────┘
```

**区域说明：**
- **TopBar**（44px）：品牌标识 + NovelSwitcher + 面包屑 + 全局搜索按钮 + 命令面板按钮 + 主题切换
- **Sidebar**（220px）：可折叠目录树，按 ADR-101 组织
- **Main Content**（flex:1）：核心工作区域，承载各功能视图
- **Right Panel**（360px，可选）：辅助信息面板（上下文查看器、审查面板、对话记录）
- **BottomBar**（36px）：状态信息栏，含 LLMStatus/WordCount/SaveStatus/Notification

### 11.2 非写作路由布局

```
┌────────┬───────────────────────────────────────┐
│Sidebar │      Main Content                     │
│220px   │      (flex:1)                        │
│        │                                       │
│ 品牌区  │                                       │
│ 统计区  │                                       │
│ 导航菜单 │                                       │
│ 底部    │                                       │
└────────┴───────────────────────────────────────┘
```

写作路由（`/writing/*`）进入时，使用四区域布局替换左侧全局导航。

---

## 12. 响应式断点

### 12.1 桌面优先

| 断点 | 最小宽度 | 布局策略 |
|------|---------|---------|
| 基准 | 1280px | 四区域完整展示 |
| 窄屏 | 1024px | 右侧面板默认折叠，侧边栏可折叠 |
| 最小 | 960px | 不支持（显示提示页） |

### 12.2 设计约束

- 移动端不在产品范围内（spec §1.3 Non-Goals）
- 不做响应式断点级联适配
- 仅保证 1280px+ 体验，1024px 降级可用

---

## 13. 预交付检查清单（Pre-Delivery Checklist）

在设计评审和实现完成前，逐项确认：

### 视觉一致性
- [ ] 只使用指定色板中的颜色，无自定义硬编码色值
- [ ] 所有功能图标来自 Lucide，无 emoji 图标
- [ ] 字体族正确：等宽用于代码/标题，系统字体用于正文
- [ ] 圆角统一使用 radius 变量

### 交互完整性
- [ ] 所有按钮有 hover/active/focus 三态
- [ ] 所有可交互元素有可见焦点环（`:focus-visible`）
- [ ] 所有加载态有骨架屏或内联指示器
- [ ] 所有空态有 `n-empty` 占位
- [ ] 所有错误态有内联提示或 toast 反馈

### 无障碍
- [ ] 正文对比度 ≥ 4.5:1（WCAG AA）
- [ ] 色彩不是唯一的信息传达方式（配合图标/文字）
- [ ] 支持 `prefers-reduced-motion` 关闭动画
- [ ] 键盘导航逻辑完整

### 性能
- [ ] 虚拟滚动用于列表 > 100 项
- [ ] 图表节点 > 200 时开启采样
- [ ] 路由懒加载已配置

---

## 14. 反模式清单（Anti-Patterns）

| # | 反模式 | 说明 | 正确做法 |
|---|--------|------|---------|
| AP-1 | 硬编码颜色 | `style="color:#fff"` | 使用 CSS 变量 |
| AP-2 | emoji 做功能图标 | `✎ 编辑` | 使用 Lucide `PenLine` |
| AP-3 | 魔法 z-index | `z-index: 9999` | 遵循 z-index 分层系统 |
| AP-4 | 重复图标 | 不同功能用同一图标 | 按图标映射表选择 |
| AP-5 | 导航嵌套 | 两层侧边栏同时可见 | 写作路由隐藏全局导航 |
| AP-6 | 缺少加载态 | 接口请求期间界面无反馈 | 骨架屏或 spin |
| AP-7 | 缺少空态 | 无数据时显示空白区域 | `n-empty` 占位 + 引导语 |
| AP-8 | 缺少错误态 | 接口失败无反馈 | toast + 内联错误提示 |
| AP-9 | 过高密度 | 字号 < 10px | 最小 10px |
| AP-10 | 主题切换按钮 | 提供浅色模式 | 强制深色模式，移除主题切换 |
| AP-11 | 路由参数不一致 | 不同视图从不同来源获取 novelId | 统一从 route params 获取 |
| AP-12 | 忽略 reduced-motion | 动画无媒体查询保护 | `@media (prefers-reduced-motion)` |

---

## 15. 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-23 | 1.0.0 | 初始创建设计系统，覆盖 14 个章节 |
