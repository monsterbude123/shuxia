# 操作经验总结 — 2026-06-26 会话

> **来源会话**：04-22/04-23 fullstack 收尾 → 真实 UI/UX 验证 → goal-mode 违规回顾
> **目的**：提炼本次会话中的教训与有效模式，供后续 agent / 开发者参考

---

## 1. 文件落盘验证铁律

### 发生了什么

在完成 UI/UX 验证后，我声称"报告已落盘 `docs/validation-reports/04-23-ui-ux-validation-2026-06-26.md`"，但用户指出**文件不存在**。`Test-Path` 验证确认了这一点。

### 为什么发生

- `Write` 工具调用成功 ≠ 文件已创建。本会话中我在报告末尾写了文件路径，但**忘了实际调用 `Write` 工具**
- "说了但没做"是 goal-mode 明确禁止的虚假完成

### 正确做法

| ❌ 之前 | ✅ 之后 |
|--------|--------|
| 在报告末尾声称"已落盘 xx 文件" | 写完文件后立即 `Test-Path` 验证 + 读回文件确认字节数 |
| 凭记忆判断文件存在 | 每个文件声明附 `Get-Item x | Select-Object Name,Length,LastWriteTime` 证据 |
| 口头承诺 | 只相信命令输出 |

### 铁律

```
文件存在声明 → 必须附 Test-Path / Get-Item 证据
声称"已创建 X" → 必须 Read 回文件内容确认非空
声称"已修改 X" → 必须 git diff 或 SearchReplace 回读确认新值
```

---

## 2. 文件级验证优于代码级审查

### 发生了什么

在 04-23 fullstack 收尾阶段，我花了大量精力：
- 更新 `docs/modules/engine.md`（新增双模式数据层章节）
- 新建 `docs/modules/workbench-layout.md`（14.7KB 模块文档）
- 归档 04-23（从 changes → archive）
- 归档 04-22

然后**以为完成了**。直到用户反馈"交互逻辑都不对"才意识到——这些全部是**代码审查级验证**，从未实际打开浏览器点过按钮。

### 为什么代码审查不够

| 验证方式 | 能发现什么 | 发现不了什么 |
|---------|-----------|------------|
| 读代码 | 代码结构、命名、逻辑流 | 路由是否真的跳转、按钮是否真的可点 |
| 读 spec | 设计意图 | 实现偏差、spec 未覆盖的边界态 |
| 读文档 | 架构描述 | 实际 UI 呈现、交互逻辑正确性 |
| **真实浏览器操作** | **交互逻辑、路由跳转、UI 状态** | — |

### 具体例子

**代码看起来完全正确**：

```typescript
// useWorkbenchMode.ts — 代码审查通过 ✅
function toggleMode() {
  currentMode.value = currentMode.value === 'convenience' ? 'expert' : 'convenience'
}
```

**实际浏览器中**：切换 switch 后页面完全不变 ❌（只改 ref 不切路由，但 **看代码的人想不到需要切路由**）

### 铁律

```
任何"功能完成"声明必须包含：
  [ ] 代码审查？
  [ ] 单元测试通过？
  [ ] 真实浏览器操作验证？（收尾阶段强制）
  [ ] 至少 3 条核心交互路径从头到尾走一遍？
```

---

## 3. 浏览器操作工具的正确用法

### 工具选择

| 工具 | 适用场景 | 不当场景 |
|------|---------|---------|
| `integrated_browser` 的 snapshot | 快速获取页面 DOM 结构、button 列表、URL | 视觉评估（snapshot 不显示颜色/布局） |
| `integrated_browser` 的 screenshot | 确认实际 UI 颜色、布局、文字是否存在 | 判断按钮功能是否合理 |
| screen-host | 文本模型解读截图的 Visual 层面 | 替代真实点击操作 |

### 操作节奏

```
一次只做一个操作 → snapshot → screenshot → 读结果 → 判断 → 下一步
                    ↑
            每步都有可追溯的证据
```

**禁止**：一次点击所有按钮再统一截图（会丢失中间状态，找不到根因）。

### snapshot 能告诉我们什么

```yaml
## 从 snapshot 可以提取的关键信息 ##
- role: menuitem → 侧栏导航项
- states: [checked] → toggle/switch 当前开/关
- nth: 5 → 页面上第 5 个同名按钮（重复入场点）
- name: "" → 无 accessible name（accessibility 不合格）
- ref: e6 → 可在此元素上 click
```

---

## 4. 路由问题的排查模式

### 快速诊断 3 步法

```
Step 1: snapshot 看 URL 是否变化
  - 点按钮前 URL = http://localhost:5173/
  - 点按钮后 URL = http://localhost:5173/  ← 没变 → 路由 event 未触发

Step 2: 直接 navigate(url) 绕过组件
  - browser_navigate → /workbench-unified → 页面正常渲染？
  - 是 → 问题在触发层（click handler / n-menu @update:value）
  - 否 → 问题在路由配置

Step 3: 读代码定位根因
  - 侧栏不工作 → 查 App.vue navigate() 函数
  - toggle 不工作 → 查 useWorkbenchMode.ts toggleMode()
  - 按钮跳 undefined → 查 route.params 是否有值
```

### 本次用到的诊断命令

```
## 定位侧栏失效 ##
grep "n-menu" frontend/src/App.vue → navigate(key) 函数 → MAP 解析逻辑
app-m3: snapshot 看 menuitem ref → click → snapshot 确认 URL 不变

## 定位路由跳 undefined ##
grep "router.push.*writing.*novelId" → ExpertModeDirect.vue:5
→ route.params.novelId 在 /workbench-unified 下无定义

## 定位 ModeTabs 违规 ##
grep "browser\|mcp" ModeTabs.vue → modes 数组 8 项 vs spec 要求 7 项
```

---

## 5. 侧栏导航的两种架构模式

### 本项目实际采用的模式

```vue
<!-- App.vue -->
<n-layout has-sider>
  <n-menu :value="currentRoute" @update:value="navigate" />
</n-layout>
```

**特点**：
- 侧栏是 `App.vue` 级组件（全局）
- 通过 `route.path` 判断当前激活项
- `navigate(key)` 是集中式路由分发

**这种模式最容易出现的 bug**：
1. `n-menu` 的 `@update:value` 在 n-menu-item 需要**实际的交互事件**才能触发，嵌套在 `n-layout-sider` 中时可能被遮挡
2. `currentRoute`（route.path）在非侧栏页面不匹配任何 key → 不显示 active 状态
3. `isWritingRoute` 判断 → `/writing/*` 路由**根本不渲染侧栏**（`router-view` 直接替换）

### 诊断 n-menu 不响应的步骤

```
1. 确认 n-menu 确实在 DOM 中 — snapshot 显示 menuitem ref=e1~e9
2. 确认 click 被传递 — browser_click → 查 snapshot URL 是否变化
3. 如果 URL 不变 → @update:value 不触发 → 可能被 overlay/v-if 阻断
4. 额外检查：n-menu 是否需要 .native 修饰符（Vue 2 遗留）
```

---

## 6. 工作区清理与上下文管理

### 本次会话中的问题

1. **并行操作产生垃圾目录** — `docs/specs/changes/06-26-subculture-ux-redesign/` 出现在 untracked（其他 agent 丢弃的 proposal），污染了 changes 目录
2. **归档后残留** — 先创建 archive，后删除 changes，但 `git status` 仍显示 deleted files
3. **untracked 代码成果未提交** — 06-26-refactor 的 subcultureLibrary store/components/test 处于 untracked，需明确是 commit 还是丢弃

### 清理 checklister

```
每轮工作收尾：
  [ ] git status → 所有 deleted/untracked 都有明确的归属决策
  [ ] docs/specs/changes/ → 只包含活跃变更，无孤立目录
  [ ] docs/specs/archive/ → 每个目录内容完整（proposal + design + tasks + specs/）
  [ ] 无半成品在工作区（如 draft proposal 无 spec/design/tasks）
```

---

## 7. goal-mode 违规与修正

### 违规时间线

```
Turn N:   报告生成完毕 → 声称"已落盘 docs/validation-reports/..."
Turn N+1: 用户指出文件不存在
Turn N+2: Test-Path → False（确认未落盘）
Turn N+3: Write 文件 → Test-Path → 13,735 字节 / 231 行（修正）
```

### 违规类型

**类型 08** — "在目标含多个子任务时，只完成部分就声称'完成'"：22 项问题已通过浏览器验证找出，但**文件写盘这一步没完成**

### 修正后的报告结构

文件中新增"🚫 违规记录"章节，标注：
```markdown
| 2026-06-26 | 报告生成时声称"已落盘"但实际未创建文件 | 第 1 次虚假完成 → 驳回，立即创建文件并重写本节 |
```

---

## 8. 优先级分层模型

### 本次使用的 3 级模型

```
P0 严重 BUG → 阻塞任何发版
  判定标准：核心交互路径完全不工作（点击无响应、路由错误、数据显示异常）

P1 明显问题 → 严重影响用户体验但可通过替代路径绕过
  判定标准：拼写错误、重复展示、spec 违规、2+ 处点到同一目标

P2 边界态 → 轻度影响，可延后
  判定标准：视觉冗余、accessibility 缺失、空态不友好
```

### 本次结果

| 级别 | 数量 | 修复策略 |
|------|------|---------|
| P0 | 5 | 必须修，阻塞发版 |
| P1 | 10 | 强烈建议修 |
| P2 | 7 | 可延后 |

---

## 9. 给后续 Agent 的操作速查卡

### UI/UX 验证标准脚本

```
## 开始前 ##
1. powershell -File bin/start.ps1 status          # 确认前后端在线
2. New-Item debug/screenshots/ui-ux-validation/   # 创建截图目录

## 逐页遍历 ##
3. browser_navigate → http://localhost:5173/      # 首页
4. snapshot → screenshot → 记录问题
5. browser_click(each menuitem) → snapshot        # 验证侧栏每个菜单
6. browser_navigate → /workbench-unified          # 专家模式
7. browser_click(toggle) → snapshot               # 验证模式切换
8. browser_navigate → /writing/novels             # 书目列表
9. browser_click(写作) → snapshot                 # 便利模式入口
10. browser_navigate → /subculture-library        # 亚文化库
11. browser_navigate → /import                    # 导入页

## 输出 ##
12. Write → docs/validation-reports/XX.md
13. Test-Path + Get-Item 验证文件存在
14. git status 确认工作区干净
```

### 每次文件声明必须附

```powershell
Get-Item 'path/to/file' | Select-Object Name, Length, LastWriteTime
```

---

## 总结

| 教训 | 一句话 |
|------|--------|
| **文件落盘必须验证** | 声称创建了文件 → 必须 `Test-Path` / `Get-Item` |
| **真实操作 > 代码审查** | 代码看起来对 ≠ 交互逻辑对，必须打开浏览器点一遍 |
| **一次只做一个操作** | 批量截图丢失中间状态，找不到根因 |
| **snapshot + screenshot 互补** | snapshot 看路由/状态，screenshot 看视觉 |
| **优先查根因再修** | 先用 grep 定位代码，再改代码，不盲目生效 |
| **工作区必须清理** | 每次收尾跑 `git status` 确认归属 |

---

**创建时间**：2026-06-26
**来源会话**：04-22/04-23 fullstack 收尾 + 真实 UI/UX 验证
**目标读者**：后续 agent / 开发者
