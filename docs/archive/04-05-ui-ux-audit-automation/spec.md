# Spec — UI/UX 全量验收自动化

> **版本**: 1.0.0
> **状态**: approved
> **创建**: 2026-06-23
> **验收日期**: 2026-06-23
> **范围**: `frontend/e2e/` 与 `frontend/scripts/`
> **关联**: [audit-report.md v1.1.0](../design-system/audit-report.md)

---

## 1. 背景与动机

昨天提交的初始版本（`e2e/visual-audit.spec.ts`）仅覆盖 6 个页面、只做截图、缺交互验证，且与现有 `smoke.spec.ts` 风格不一致。本 spec 输出一套完整的、覆盖 22 个路由、可重复执行、可对比的 UI/UX 验收方案。

**触发问题：**

- `visual-audit.spec.ts` 现有 PAGES 数组只列 6 个，与 router 实际 22 个路由不匹配
- 缺按钮可点性、状态变化、设计令牌核对
- 无结构化报告（仅 PNG 散落 `debug/screenshots/`）
- 无 baseline diff，不能在 PR 中暴露回归

## 2. 目标 (Objective)

建立一个"一行命令、可重复、可对比"的 UI/UX 验收流水线，输出**结构化报告**（HTML/JSON/Markdown），覆盖全部路由、全部交互按钮、设计令牌核对。

## 3. 非目标 (Out of Scope)

- 单元测试 / 组件测试（Vitest 等另立项）
- 性能 / Lighthouse（另立项）
- 真实后端数据依赖的端到端业务流程（如创建 Novel 真实落库）
- Tauri 桌面端特定测试
- 移动端适配（AGENTS.md 已声明不做）

## 4. 范围清单

### 4.1 路由清单（22 条，来自 `router/index.ts`）

```
# 全局页
/                                  → HomeView
/import                            → ImportView
/settings                          → SettingsView
/world-builder                     → WorldBuilderView

# 包管理
/packages/:id                      → PackageDetailView
/packages/:id/docs/:docId          → DocViewerView
/packages/:id/graph                → GraphView
/writing/packages                  → PackageStructure

# 写作工作台
/writing/novels                    → NovelManage
/writing/:novelId                  → WritingWorkspaceView
/writing/:novelId/volume/:n        → VolumeDesignView
/writing/:novelId/volume/:n/cast   → CastAssignView
/writing/:novelId/trails           → CharacterTrailView
/writing/:novelId/chapter/:n/plan  → ChapterPlanView
/writing/:novelId/cast             → CastView
/writing/:novelId/foreshadows      → ForeshadowView
/writing/design/:novelId           → PlotDesign
/writing/chapter/:novelId          → ChapterWrite
/writing/:novelId/overview         → DesignOverview
/writing/:novelId/chapter/:n       → ChapterRead
/writing/pipeline                  → PipelineStatus
/writing/:novelId/audit            → GlobalAuditView
```

### 4.2 按钮清单（动态生成）

通过 `e2e/utils/manifest-builder.mjs` 静态扫描 `src/**/*.vue` 中的 `<n-button>` / `<button>` / `<a>` 元素，提取 `text` / `data-testid` / `route` / `click handler`，生成 `e2e/fixtures/manifest.json`。

每条按钮记录结构：

```ts
interface ButtonEntry {
  file: string           // 源文件相对路径
  selector: string       // 生成的稳定选择器
  label: string          // 按钮文本（取自 slot）
  route?: string         // 跳转目标（router-link / @click router.push）
  preconditions?: string[]  // 渲染前置（need novelId、need chapterNum）
}
```

### 4.3 设计令牌清单（来自 `style.css` CSS 变量）

| Token | 用途 | 核对方式 |
|-------|------|---------|
| `--shuxia-accent` | 品牌强调色 | TopBar brand 文字、关键按钮 |
| `--shuxia-bg-base` / `--shuxia-bg-elevated` / `--shuxia-bg-code` | 背景色阶 | `body` / `topbar` / `bottombar` |
| `--shuxia-text-primary` / `--shuxia-text-secondary` / `--shuxia-text-muted` | 文字色阶 | 标题 / 正文 / 注释 |
| `--shuxia-font-mono` | 等宽字体 | TopBar brand、统计数字、code 块 |
| `--shuxia-radius-md` | 卡片圆角 | cards |
| `--shuxia-space-lg` | 大间距 | 容器 padding |

## 5. 验收标准 (Acceptance)

### 5.1 Page-Load 套件

- **AC-PL-1** 22 条路由全部生成 `test('route-NN <name> 加载成功')` 用例
- **AC-PL-2** 每个用例：访问路由 → 等待 `networkidle` → 200ms 内出现 `body` → 通过
- **AC-PL-3** 截图：`debug/screenshots/<route>.png`（1440x900 viewport）
- **AC-PL-4** 需要 novelId 的路由：用 fixture（`e2e/fixtures/novel-fixture.ts`）注入固定 ID

### 5.2 Interactions 套件

- **AC-INT-1** 静态扫描 `manifest.json`，对每条有 `route` 的按钮生成"点击 → 路径变化"用例
- **AC-INT-2** 无 route 的按钮：点击后不抛错，且 DOM 仍可交互（断言"页面没坏"）
- **AC-INT-3** 主操作按钮（"开始新作"/"新建小说"/"保存"）必须可点
- **AC-INT-4** 折叠 / 切换 / Tab 类按钮：click 后断言 class / v-model 反映的可见状态

### 5.3 Design Tokens 套件

- **AC-DT-1** `body` 实际 `background-color` 与 `var(--shuxia-bg-base)` 计算值一致
- **AC-DT-2** `body` 实际 `color` 与 `var(--shuxia-text-primary)` 计算值一致
- **AC-DT-3** TopBar 品牌文字的 `font-family` 包含 `--shuxia-font-mono` 计算值
- **AC-DT-4** 任意 `<n-card>` 实际 `border-radius` 与 `--shuxia-radius-md` 一致

### 5.4 报告门控 (Quality Gate)

- **AC-RP-1** 输出 `debug/reports/report.html`（含截图缩略图 + 通过/失败）
- **AC-RP-2** 输出 `debug/reports/report.json`（机器可读，供 CI 消费）
- **AC-RP-3** 输出 `debug/reports/report.md`（人读，PR 描述可直接粘贴）
- **AC-RP-4** 任意 suite 失败率 > 5% → 退出码 1
- **AC-RP-5** 截图缺失 / 0 字节 → 标记为失败

## 6. 接口契约

### 6.1 命令

```bash
# 1. 生成 manifest（首次或代码变更后）
node e2e/utils/manifest-builder.mjs

# 2. 跑全套
npm run test:e2e

# 3. 仅跑某个 phase
npm run test:e2e -- --grep "@phase-1"
npm run test:e2e -- --grep "@phase-2"
npm run test:e2e -- --grep "@phase-3"
```

### 6.2 manifest schema (v1)

```ts
interface Manifest {
  generatedAt: string
  routes: Array<{
    path: string
    view: string
    needsAuth: boolean
    preconditions: string[]  // e.g. ["novelId", "chapterNum"]
  }>
  buttons: ButtonEntry[]
  tokens: {
    accent: string
    bgBase: string
    textPrimary: string
    fontMono: string
  }
}
```

## 7. 错误处理

- 后端 8765 不可用：所有依赖 API 的路由 fail 视为网络问题，单独标记为 `infrastructure-error`（不影响 UI 套件门禁）
- 截图失败：单条记录失败，整体继续
- manifest 扫描错误：脚本退出码非 0，整体中止

## 8. 度量与监控

- 套件总耗时 ≤ 5 分钟（headless, 22 路由 + ~30 按钮）
- 截图目录 ≤ 50 MB（PNG 压缩 + 限制尺寸）
- 报告文件 ≤ 2 MB

## 9. 关联文件

- 现有：[`e2e/smoke.spec.ts`](../../e2e/smoke.spec.ts) - 保留
- 现有：[`e2e/visual-audit.spec.ts`](../../e2e/visual-audit.spec.ts) - **将由 phase-1 替换**
- 配置：[`playwright.config.ts`](../../playwright.config.ts) - **需扩展（多 reporter + 截图路径）**
- 脚本：[`package.json`](../../package.json) - **需新增 `test:e2e` 脚本**

## 10. Vision Audit（Phase 4+）

通过本地 Qwen3-VL 模型分析 E2E 截图，自动检测 UI/UX 异常（布局偏移、样式错误、空白占位）。

**前置条件**：
1.  已部署 Qwen3-VL-8B-Instruct
2. `frontend/.env.vision` 已配置（复制自 `.env.vision.example`）
3. E2E 截图已生成

**命令**：
```bash
npm run test:e2e:vision        # 仅 Vision 审计
npm run test:e2e:vision-full   # 全套：E2E + 报告 + Vision 审计
```

**Skill**: `.trae/skills/vision-audit/SKILL.md`

## 11. 风险与回退

- **风险 R1**：22 路由全部真实访问可能因后端 / API 状态不稳定导致波动 → 通过 `infrastructure-error` 隔离
- **风险 R2**：静态扫描 Vue SFC 误报按钮 → 仅纳入含 `text` slot 或 `aria-label` 的按钮，无标签条目仅日志记录
- **回退**：phase-1 失败时，可只跑 page-load 子集
