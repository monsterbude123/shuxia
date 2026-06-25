<!-- 注意: 本文件的视觉令牌体系已在 04-ide-workbench-ai-transparency v0.2.1 中引用和扩展。功能描述以 04-ide-workbench-ai-transparency/spec.md 为准。 -->
# Spec — UI/UX 全量升级 (VS Code 风格) — 视觉基础层

> **版本**: 1.0.1
> **状态**: review
> **作者**: AI Spec-Writer
> **创建**: 2026-06-24
> **最后更新**: 2026-06-24
> **参考截图**: `frontend/debug/image-5.png`
> **关联 Spec**: [ide-workbench-ai-transparency](../04-ide-workbench-ai-transparency/spec.md) — 产品层 AI 透明化升级（本 Spec 为视觉基础层，新 Spec 为功能增强层，两者并行）

---

## 1. 背景与目标

### 1.1 背景

当前书侠（ShuXia）前端工作台已具备完整功能骨架，但视觉表现存在以下问题：

1. **信息层次扁平**：顶栏/侧边栏/主内容区缺乏明确的 Z-axis 层次感，用户难以快速定位焦点区域
2. **暗色模式质感不足**：暗色背景缺乏微妙的渐变和发光效果，整体"发灰"而非"深邃"
3. **交互反馈薄弱**：hover/active/focus 状态变化不明显，按钮和可点击区域缺少"可触感"
4. **设计令牌不统一**：部分组件硬编码颜色值，未完全使用 CSS 变量体系
5. **间距节奏混乱**：padding/margin 使用随意，缺乏 4px/8px 基准网格的约束
6. **工作台主页（WritingWorkspaceView）视觉陈旧**：卡片式布局过于模板化，缺乏 IDE 工作台的"专业感"

### 1.2 目标（可验证）

| # | 目标 | 验证方式 |
|---|------|---------|
| G-1 | 顶栏高度从 44px → 36px（VS Code 标准高度），信息密度提升 | 测量 `.workbench-header` height |
| G-2 | 侧边栏增加 activity bar（图标竖列 48px）+ 内容区（200px）双层结构 | DOM 结构出现 `.activity-bar` + `.sidebar-content` |
| G-3 | 暗色模式对比度达到 WCAG AA 标准（正文 ≥ 4.5:1） | Chrome DevTools 对比度检查 |
| G-4 | 所有交互元素 hover 时有 ≤ 150ms 的可见反馈（背景色/边框/阴影变化） | 录屏或 Lighthouse 性能面板 |
| G-5 | CSS 变量覆盖率 100%（组件内零硬编码颜色值） | Grep `#[0-9a-fA-F]{3,8}` 在 `.vue` 文件 `<style>` 中匹配数 = 0 |
| G-6 | 工作台主页从"卡片网格"重构为"IDE 欢迎页"风格（快捷入口 + 最近文件 + Agent 状态） | 视觉验收截图对比 |
| G-7 | 整体色彩饱和度提升 15%（accent 色更鲜明），暗色背景加入微妙径向渐变 | 设计令牌数值对比 |

### 1.3 非目标（Non-Goals）

- **不新增功能**：本次纯 UI/UX 升级，不改业务逻辑、不改 API、不改路由。**产品层新功能（多维文件树、AI 上下文面板、Skill 管理、管线可视化等）由 [ide-workbench-ai-transparency](../04-ide-workbench-ai-transparency/spec.md) Spec 负责。**
- **不做响应式适配**：项目定位桌面端（Tauri），不考虑移动端
- **不改亮色主题细节**：聚焦暗色模式（工作台主场景），亮色仅同步变量
- **不改 Icon 库**：继续使用 lucide-vue-next，不引入新图标库
- **不改 NaiveUI 版本**：不升级组件库版本

---

## 2. 范围定义

### 2.1 In Scope

#### A. 设计系统层 (`src/style.css`)
- [ ] 暗色主题色板重调（背景 3 层梯度细化、accent 饱和度 +15%）
- [ ] 新增 glow/shadow 设计令牌（`--shuxia-glow-sm/md/lg`）
- [ ] 字体层级规范化（heading/body/caption/mono 4 级 size/weight/line-height）
- [ ] 间距系统强化（4px base grid，space-2=8px 到 space-96=384px 完整序列）
- [ ] 动画曲线统一（ease-out 为主交互，cubic-bezier 为入场动画）
- [ ] 新增 VS Code 风格的 border/surface 变量组

#### B. 整体框架层
- [ ] **WorkbenchLayout.vue**: 重构为 VS Code 三栏布局（activity-bar 48px | sidebar 220px | content flex-1 | right-panel 0/360px）
- [ ] **TopBar.vue**: 压缩至 36px，移除品牌文字（仅保留 icon），面包屑简化，搜索框融入
- [ ] **SidebarTree.vue**: 增加 section header 分隔线、节点 hover 高亮行、active 节点左侧 accent 色条
- [ ] **BottomBar.vue**: 重构为 VS Code 风格状态栏（左中右三段、紧凑文字）
- [ ] **App.vue（非 Workbench 路由）**: 同步设计令牌更新

#### C. 主内容区
- [ ] **WritingWorkspaceView.vue**: 从卡片网格 → IDE欢迎页（左侧快捷命令列表 + 右侧最近活动 + 底部 Agent 状态条）
- [ ] **ChapterWrite.vue 编辑器区域**: 增加 gutter 行号区、当前行高亮、minimap 占位
- [ ] **ChatLog / Agent 对话区**: 消息气泡样式升级（用户消息右侧、AI 消息左侧、代码块独立样式）

#### D. 组件共享层
- [ ] **全局滚动条**: VS Code 细滚动条（width: 10px hover, 8px default, 圆角 thumb）
- [ ] **Tooltip / Popover**: 统一延迟 300ms、max-width 280px、z-index 层级规范
- [ ] **Button / 交互元素**: 统一 hover/active/focus-visible 状态样式
- [ ] **Tree 组件深度定制**: 连接线、缩进、展开箭头 VS Code 化
- [ ] **Breadcrumb**: 紧凑化，分隔符改为 `/`，字号 12px

### 2.2 Out of Scope

| 排除项 | 原因 |
|--------|------|
| 后端 API 改动 | 纯前端变更 |
| 新页面/新路由 | 不扩展功能范围 |
| Tauri 原生窗口装饰 | window frame 保持现有方案 |
| 国际化 i18n | 当前仅中文 |
| 无障碍 a11y 深度优化（超出 WCAG AA 基础） | 后续专项 |
| 性能优化（虚拟滚动/lazy component） | 后续专项 |
| 单元测试/E2E 测试新增 | 测试跟随实现阶段 |

---

## 3. 用户故事

### 3.1 角色：小说创作者（核心用户）

- **US-01** 作为创作者，我希望一打开工作台就能感受到"专业 IDE"的氛围，以便我进入专注创作的心流状态
- **US-02** 作为创作者，我希望侧边栏目录树有清晰的视觉分组和当前位置高亮，以便我在 20+ 章节中快速导航
- **US-03** 作为创作者，当我在暗色环境下长时间写作时，我希望界面有舒适的对比度和微妙的发光效果，以便减少眼睛疲劳
- **US-04** 作为创作者，我希望顶栏尽可能矮（≤36px），以便内容区获得最大可视面积
- **US-05** 作为创作者，当我鼠标悬停在任何可交互元素上时，我希望在 150ms 内看到明确反馈，以便确认"这里可以操作"

### 3.2 角色：开发者（维护者）

- **US-06** 作为开发者，我希望所有样式都通过 CSS 变量控制，以便后续换肤/主题切换时只需改一处
- **US-07** 作为开发者，我希望设计令牌命名有明确语义（如 `--shuxia-surface-raised` 而非 `--color-gray-200`），以便新人快速理解意图

---

## 4. 业务规则

| 编号 | 规则 | 优先级 | 来源 |
|------|------|--------|------|
| BR-001 | 工作台布局必须保持 4 区域：activity-bar(可选) \| sidebar \| content \| right-panel | P0 | 架构约束 |
| BR-002 | 暗色模式为工作台默认且唯一主题（非工作台路由保留双主题切换） | P0 | 产品决策 |
| BR-003 | 所有颜色值必须通过 CSS 变量引用，禁止在组件 `<style>` 中硬编码 hex/rgb | P0 | 设计系统约束 |
| BR-004 | 交互反馈动画时长 ≤ 150ms（hover/active），入场动画 ≤ 300ms | P1 | 性能体验 |
| BR-005 | 间距使用 4px 基数倍数（4/8/12/16/24/32/48/64） | P1 | 设计规范 |
| BR-006 | z-index 分层：content(0) ← sidebar(10) ← dropdown(100) ← modal(1000) ← toast(2000) | P1 | 层级管理 |
| BR-007 | 字体大小序列：11/12/13/14/16/20/24/32px（8 级） | P1 | 排版规范 |

---

## 5. 数据模型

本 Spec 为纯 UI/UX 升级，无新增数据模型。但需定义**设计令牌数据模型**：

### 5.1 Design Tokens（TypeScript 类型定义）

```typescript
// frontend/src/design/tokens.ts（新建）
interface ShuxiaDesignTokens {
  // ── 色彩 ──
  colors: {
    // 背景梯度（5 级，从底到顶）
    bg: {
      base: string       // 最底层 (#0B1120)
      surface: string    // 卡片/面板 (#151E2F)
      raised: string     // 悬浮层 (#1E293B)
      hover: string      // hover 态 (#243044)
      active: string     // 激活态 (#283549)
      code: string       // 代码/顶栏 (#0F172A)
    }
    // 文字梯度（4 级）
    text: {
      primary: string    // 主文字 (#E2E8F0)
      secondary: string  // 次要文字 (#94A3B8)
      muted: string      // 辅助文字 (#64748B)
      disabled: string   // 禁用态 (#475569)
    }
    // 强调色
    accent: {
      default: string    // 主强调 (#818CF8)
      hover: string      // hover (#A5B4FC)
      pressed: string    // 按下 (#6366F1)
      soft: string       // 柔背景 (rgba(129,140,248,0.12))
      border: string     // 边框 (rgba(129,140,248,0.25))
    }
    // 语义色
    semantic: {
      success: string; warning: string; error: string; info: string
    }
  }
  // ── 间距（4px base）──
  space: {
    '0': string; '1': string; '2': string; '3': string;
    '4': string; '5': string; '6': string; '8': string;
    '10': string; '12': string; '16': string; '20': string;
  }
  // ── 字体 ──
  font: {
    family: { sans: string; mono: string; heading: string }
    size: { xs: string; sm: string; base: string; md: string; lg: string; xl: string; '2xl': string; '3xl': string }
    weight: { normal: number; medium: number; semibold: number; bold: number }
  }
  // ── 圆角 ──
  radius: { none: string; sm: string; md: string; lg: string; xl: string; full: string }
  // ── 阴影 ──
  shadow: { xs: string; sm: string; md: string; lg: string; glow: string }
  // ── 动画 ──
  animation: {
    fast: string    // 150ms ease
    base: string    // 200ms cubic-bezier(0.4, 0, 0.2, 1)
    slow: string    // 300ms ease
  }
}
```

---

## 6. 关键界面规格

### 6.1 WorkbenchLayout（三栏布局）

```
┌────────────────────────────────────────────────────────────────┐
│ TopBar (h:36px, bg: --shuxia-bg-code)                          │
├────┬───────────────────────────────────────┬───────────────────┤
│ A  │  Sidebar (w:220px)                    │  Right Panel      │
│ c  │  ┌─────────────────────────────────┐  │  (w:0/360px)     │
│ t  │  │ SidebarTree                     │  │                   │
│ i  │  │  ├ P0·总纲                       │  │  <slot>          │
│ v  │  │  ├ P1·分卷  ★current            │  │                   │
│ b  │  │  │  ├ 第1卷                      │  │                   │
│ a  │  │  │  │  ├ 第1章 · 开篇             │  │                   │
│ r  │  │  │  │  └ 第2章 · 冲突             │  │                   │
│ (  │  │  ├ P0·角色                       │  │                   │
│ 4  │  │  ├ P1·伏笔                       │  │                   │
│ 8  │  │  ├ P2·章节                       │  │                   │
│ p  │  │  ├ P0·世界观                     │  │                   │
│ x  │  │  └ 动线                           │  │                   │
│ )  │  └─────────────────────────────────┘  │                   │
│    │                                       │                   │
├────┴───────────────────────────────────────┴───────────────────┤
│ BottomBar (h:28px, bg: --shuxia-bg-code)                        │
└────────────────────────────────────────────────────────────────┘
```

**Activity Bar**（可选增强，v1.1 考虑）：
- 宽度 48px，竖排图标（explorer / search / git / extensions）
- 图标尺寸 24px，选中态左侧 accent 色竖条
- Tooltip 左侧弹出

### 6.2 TopBar（36px 紧凑顶栏）

```
┌─────────────────────────────────────────────────────────────────┐
│ ⊞ 书侠  ▎ SOLO ▾(选择器)  ▎ 写作 / SOLO / 第1章 / 章节计划    │ 🔍  ⚡  ◐ │
└─────────────────────────────────────────────────────────────────┘
```

规格：
- 高度：`36px`（原 44px）
- 背景：`--shuxia-bg-code`（#0F172A）
- 品牌：仅 icon（18px）+ "书侠"文字（12px mono bold accent 色），点击返回首页
- 作品选择器：宽度 160px，compact 尺寸
- 面包屑：字号 12px，分隔符 `/`，当前项 accent 色
- 右侧按钮：quaternary 类型，icon-only（16px），快捷键提示 tooltip
- 底部边框：`1px solid var(--shuxia-border)`

### 6.3 SidebarTree（侧边栏目录树）

规格：
- Header 区：标题 + 折叠按钮 + 可选的操作图标
- 树节点：
  - 缩进：`20px/level`
  - 行高：`32px`
  - hover：`background: var(--shuxia-bg-hover)`
  - active/selected：左侧 `3px solid var(--shuxia-accent)` + `background: var(--shuxia-accent-soft)`
  - 展开/折叠箭头：8px 箭头图标，hover 旋转
  - 状态点：6px 圆形，pending/drafting/completed/reviewing 四色
- 分组标题：字号 11px uppercase，letter-spacing 0.08em，muted 色，padding 8px 16px 4px

### 6.4 WritingWorkspaceView（IDE 欢迎页）

**从**：3 列卡片网格（WritingWorkspaceView.vue 当前实现）
**到**：VS Code Welcome 页风格

```
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│   ⊞  书侠 ShuXia                                            │
│                                                              │
│   ┌─────────────────────┐  ┌─────────────────────────────┐  │
│   │ ⚡ 快速开始           │  │ 📝 最近编辑                  │  │
│   │                     │  │                             │  │
│   │ > 剧情设计           │  │ · 第3章 · 冲突爆发  2分钟前   │  │
│   │ > 分卷骨架           │  │ · 第2章 · 人物登场  1小时前    │  │
│   │ > 角色管理           │  │ · 设计总览         昨天        │  │
│   │ > 开始写作           │  │                             │  │
│   │ > 全局审计           │  │                             │  │
│   └─────────────────────┘  └─────────────────────────────┘  │
│                                                              │
│   ┌──────────────────────────────────────────────────────┐   │
│   │ 🤖  SOLO Agent  状态: 就绪  |  当前路线: 四层潜力追踪  │   │
│   └──────────────────────────────────────────────────────┘   │
│                                                              │
│   作品统计:  12 章  |  3.2万 字  |  8 已完成                 │
└──────────────────────────────────────────────────────────────┘
```

### 6.5 BottomBar（状态栏 28px）

```
┌─────────────────────────────────────────────────────────────────┐
│ ● main  │  空格: 2  │  UTF-8  │  LF  │  第3章.md  │  ═══●    │
└─────────────────────────────────────────────────────────────────┘
```

- 高度：`28px`（原 36px）
- 背景：`--shuxia-bg-code`（#0F172A）
- 三段布局：左（分支/状态）、中（光标位置/编码）、右（通知/LLM 状态）
- 字号：11px mono

---

## 7. 状态机

### 7.1 交互元素状态流转

以**可点击元素**（按钮/树节点/菜单项）为例：

| 当前状态 | 触发事件 | 目标状态 | 视觉变化 | 动画时长 |
|---------|---------|---------|---------|---------|
| default | mouse enter | hover | background → bg-hover; border → border-light (如有) | 150ms ease-out |
| hover | mouse leave | default | 还原 | 150ms ease-out |
| hover | mouse down | pressed | background → bg-active; scale(0.98) | 50ms ease |
| pressed | mouse up | hover/active | 取消 scale | 50ms ease |
| any | keyboard focus | focused | outline: 2px solid accent; offset: 2px | 0ms |
| focused | blur | prev | 移除 outline | 0ms |

### 7.2 侧边栏面板显隐

| 当前状态 | 触发事件 | 目标状态 | 条件 | 动画 |
|---------|---------|---------|------|------|
| visible | 点击折叠按钮 | hidden | width → 0 | 200ms ease |
| hidden | 点击 activity-icon | visible | width → 220px | 200ms ease |
| visible | 快捷键 Ctrl+B | toggled | - | 200ms ease |

### 7.3 右侧面板显隐

同上逻辑，宽度 0 ↔ 360px。

---

## 8. 边界情况

| 场景 | 处理方式 |
|------|---------|
| 侧边栏树节点超长标题 | ellipsis + tooltip 显示全名 |
| 侧边栏树节点数量 > 50 | 虚拟滚动（后续优化，v1 仅 overflow-y:auto） |
| 顶栏面包屑路径 > 3 级 | 保留最后 2 级 + `...` + 第 1 级 |
| 窗口宽度 < 900px | 侧边栏自动收起至 activity-bar（v1.1） |
| 右侧面板 + 侧边栏同时打开 | 内容区最小宽度保证 600px |
| 高 DPI 屏幕（2x/3x） | 边框 1px 可能显示异常 → 使用 `border-width: 1px` + `transform: translateZ(0)` |
| 系统处于 prefers-reduced-motion | 禁用所有 transition/animation（已有基础支持，需验证完整性） |
| 加载中状态（API 未返回） | skeleton 骨架屏或 spinner，不可白屏 |

---

## 9. 验收标准

### 9.1 功能验收

- [ ] **AC-F-01** WorkbenchLayout 渲染为四区域布局（topbar/sidebar/content/right-panel），各区域尺寸符合 §6.1 规格
- [ ] **AC-F-02** TopBar 高度 36px，包含品牌/选择器/面包屑/工具按钮，全部可交互
- [ ] **AC-F-03** SidebarTree 7 组节点正确渲染，selected 节点有左侧 accent 色条，hover 有背景变化
- [ ] **AC-F-04** BottomBar 高度 28px，显示状态信息
- [ ] **AC-F-05** WritingWorkspaceView 从卡片网格变为 IDE 欢迎页布局（快速开始 + 最近编辑 + Agent 状态）
- [ ] **AC-F-06** 暗色模式下所有页面可正常访问，无文字不可读情况
- [ ] **AC-F-07** 侧边栏折叠/展开动画流畅（200ms），无闪烁

### 9.2 设计令牌验收

- [ ] **AC-D-01** `style.css` 中暗色主题背景色至少 5 级梯度（base/surface/raised/hover/code）
- [ ] **AC-D-02** 新增 glow 令牌（`--shuxia-glow-sm/md/lg`），用于关键交互元素
- [ ] **AC-D-03** 字体大小严格使用 8 级序列值（11/12/13/14/16/20/24/32px）
- [ ] **AC-D-04** 间距全部为 4px 倍数
- [ ] **AC-D-05** 组件 `<style>` 中零硬编码颜色值（Grep `#[0-9a-fA-F]{3,8}` 匹配数为 0，排除注释）

### 9.3 交互验收

- [ ] **AC-I-01** 所有 button/tree-node 可点击元素的 hover 态变化 ≤ 150ms
- [ ] **AC-I-02** focus-visible 状态有清晰 outline（2px accent 色）
- [ ] **AC-I-03** 滚动条为 VS Code 风格（细圆角，hover 变宽）
- [ ] **AC-I-04** prefers-reduced-motion 开启时所有动画禁用

### 9.4 视觉验收（E2E 截图 + Vision Audit）

- [ ] **AC-V-01** 22 个路由 E2E 截图全部生成，与 baseline 对比无回归
- [ ] **AC-V-02** Vision Audit 通过率 ≥ 90%（允许 10% 容差用于主观判断差异）
- [ ] **AC-V-03** 工作台主页截图与 §6.4 线框图布局一致

### 9.5 非功能验收

- [ ] **AC-N-01** `npm run build` 通过，0 error
- [ ] **AC-N-02** `npx vue-tsc --noEmit` 0 error
- [ ] **AC-N-03** 现有 E2E smoke test 全部通过（不引入新失败）
- [ ] **AC-N-04** 无 console.warn/console.error（CSS 相关）

---

## 10. 技术约束

| 维度 | 约束 | 理由 |
|------|------|------|
| 框架 | Vue 3.4+ Composition API + NaiveUI 2.x | 项目锁定 |
| 语言 | TypeScript 5.x <script setup lang="ts"> | 项目锁定 |
| 构建 | Vite 5.x + vue-tsc | 项目锁定 |
| 浏览器 | Chrome 120+, Electron/Tauri WebView2 | 桌面端 |
| CSS 方案 | 原生 CSS Variables（不用 CSS-in-JS） | 与现有体系一致 |
| 动画 | CSS transition + @keyframes（不用 JS 动画库） | ponytail 原则 |
| 图标 | lucide-vue-next（不引入新库） | 减少依赖 |
| 测试 | Playwright E2E（视觉验收）+ Vitest（单元） | 已有基础设施 |

---

## 11. 文件影响清单

### 11.1 必须修改

| 文件 | 变更类型 | 说明 |
|------|---------|------|
| `src/style.css` | **重写** | 设计令牌全面升级（色板/间距/字体/阴影/动画） |
| `src/layouts/WorkbenchLayout.vue` | **重构** | 三栏布局结构调整 |
| `src/components/layout/TopBar.vue` | **重构** | 36px 紧凑顶栏 |
| `src/components/layout/SidebarTree.vue` | **增强** | 节点样式/交互升级 |
| `src/components/layout/BottomBar.vue` | **重构** | 28px 状态栏 |
| `src/views/writing/WritingWorkspaceView.vue` | **重写** | 卡片→IDE欢迎页 |
| `src/App.vue` | **同步** | 非工作台路由的设计令牌对齐 |

### 11.2 可能修改

| 文件 | 变更类型 | 说明 |
|------|---------|------|
| `src/design/layoutDensity.ts` | **调整** | NaiveUI density 覆盖值微调 |
| `src/components/shared/CommandPalette.vue` | **微调** | 样式对齐新设计系统 |
| `src/views/writing/*.vue`（子页面） | **微调** | 如有硬编码颜色值需替换为变量 |

### 11.3 新增文件

| 文件 | 说明 |
|------|------|
| `src/design/tokens.ts` | Design Tokens TypeScript 类型定义（供 IDE 提示用） |

---

## 12. 待确认问题（Open Questions）

| 编号 | 问题 | 状态 | 建议 |
|------|------|------|------|
| Q-001 | 是否需要 Activity Bar（48px 图标竖列）作为 v1 必须？还是延后到 v1.1？ | open | 建议 v1 先不加，保持 sidebar 直出；Activity Bar 是 nice-to-have |
| Q-002 | WritingWorkspaceView 的"最近编辑"列表是否接入真实数据（调 API）还是 mock？ | open | 建议 mock 先占位，真实数据后续接 |
| Q-003 | accent 色是否从当前的蓝紫(#818CF8)调整为偏靛蓝(#6366F1)更接近 VS Code？ | open | 建议保持 #818CF8 但提升饱和度 |

> **规则**：未关闭的 Open Question 不阻塞 approved，但阻塞 implemented。

---

## 13. 变更记录

| 日期 | 版本 | 变更 | 作者 |
|------|------|------|------|
| 2026-06-24 | 0.1.0 | 初始草稿，基于 image-5.png 截图分析 + VS Code 风格对标 | AI Spec-Writer |
| 2026-06-24 | 1.0.0 | 补充完整 13 章，进入 review | AI Spec-Writer |
| 2026-06-24 | 1.0.1 | 标注为"视觉基础层"，关联新 Spec `ide-workbench-ai-transparency`，明确分工 | AI Spec-Writer |
