# Plan — UI/UX 全量验收自动化

> **版本**: 1.0.0
> **状态**: approved
> **创建**: 2026-06-23
> **依据**: [spec.md](./spec.md)

---

## 0. 文档影响清单 (Doc Impact List)

| 文件 | 类型 | 影响 | 操作 |
|------|------|------|------|
| `frontend/package.json` | P0 配置 | 缺 `test:e2e` 脚本 | 新增 |
| `frontend/playwright.config.ts` | P0 配置 | 需支持多 reporter + 截图路径 | 扩展 |
| `frontend/e2e/visual-audit.spec.ts` | P1 测试 | 由 phase-1 替换 | 改写 |
| `frontend/AGENTS.MD` | P1 规范 | 测试章节需引用新命令 | 增量更新 |
| `frontend/design-system/audit-report.md` | P2 文档 | AUDIT-011 新增 "UI 验收自动化" 治理项 | 增量更新 |
| `docs/architecture.md` | P2 架构 | 无（QA 流程不入架构文档） | 跳过 |

---

## 1. Phase 划分

```
Phase 1: page-load 基础套件 (覆盖 22 路由 + 截图)
   ↓
Phase 2: interactions 套件 (manifest 驱动 + 按钮可点性)
   ↓
Phase 3: design tokens 套件 (颜色/字体/间距)
   ↓
Phase 4: 报告生成器 (HTML/JSON/MD)
   ↓
Phase 5: 验证 + 文档同步
```

每 phase 必须满足 Definition of Done 才进下一 phase。

---

## 2. Phase 1 — Page-Load 基础套件

### 2.1 目标
22 路由全量截图 + 加载验证，替换昨天的 6 页初始版。

### 2.2 TDD
- 🔴 RED：先写 `e2e/pages/all-routes.spec.ts` 跑全部 22 路由，预期失败（因 fixture 未注入）
- 🟢 GREEN：补 `e2e/fixtures/novel-fixture.ts` + `chapter-fixture.ts` 注入 ID，使 22 用例通过
- ♻️ REFACTOR：统一 `gotoAndCapture` helper

### 2.3 任务 (2-5min 粒度)
- [ ] T1.1 编写 `e2e/utils/manifest-builder.mjs` 静态扫描 router + views，输出 `fixtures/manifest.json`
- [ ] T1.2 编写 `e2e/fixtures/novel-fixture.ts` 提供固定 novelId / chapterNum（mock 后端）
- [ ] T1.3 编写 `e2e/utils/goto.ts` 提供 `gotoAndCapture(page, route, fileName)` helper
- [ ] T1.4 编写 `e2e/pages/all-routes.spec.ts` 对 22 路由生成"加载 + 截图"用例
- [ ] T1.5 跑全套，确认 22/22 通过

---

## 3. Phase 2 — Interactions 套件

### 3.1 目标
每个有 route 的按钮：点击 → 验证路径变化；无 route 的按钮：点击后不抛错。

### 3.2 TDD
- 🔴 RED：写 `e2e/pages/interactions.spec.ts`，先预期 manifest 生成的按钮列表存在
- 🟢 GREEN：实现 manifest 消费代码
- ♻️ REFACTOR：抽出 `clickAndExpectRoute` / `clickAndExpectNoCrash` helpers

### 3.3 任务
- [ ] T2.1 写 `e2e/utils/button-inventory.mjs` 从 manifest.json 加载按钮列表
- [ ] T2.2 写 `e2e/pages/interactions.spec.ts`，对每个按钮生成用例
- [ ] T2.3 跑全套，确认 30+ 用例 100% 通过

---

## 4. Phase 3 — Design Tokens 套件

### 4.1 目标
在 `/` (Home) 和 `/writing/novels` 两个有代表性的页面上，对 4 个核心令牌做"实际计算值 vs CSS 变量值"对比。

### 4.2 TDD
- 🔴 RED：写 `e2e/pages/design-tokens.spec.ts`，先断言 `--shuxia-bg-base` 在 body 上生效
- 🟢 GREEN：实现 computed style 读取与对比
- ♻️ REFACTOR：抽 `getComputedToken(page, selector, prop, varName)` helper

### 4.3 任务
- [ ] T3.1 写 `e2e/utils/token-resolver.ts` 提供 `getComputedToken()` 函数
- [ ] T3.2 写 `e2e/pages/design-tokens.spec.ts` 覆盖 AC-DT-1~4
- [ ] T3.3 跑全套

---

## 5. Phase 4 — 报告生成器

### 5.1 目标
将 Playwright 原生 JSON 报告转换为人类可读的 HTML/JSON/MD 三种格式。

### 5.2 TDD
- 🔴 RED：写 `e2e/utils/report-generator.mjs` 转换样例 → 期望产出 `report.html`
- 🟢 GREEN：实现 HTML 模板 + 截图嵌入
- ♻️ REFACTOR：抽出 `summary` 计算函数

### 5.3 任务
- [ ] T4.1 写 `e2e/utils/report-generator.mjs` 输入 `test-results/*.json` 输出三件套报告
- [ ] T4.2 扩展 `playwright.config.ts` 启用 `html` + `json` reporter
- [ ] T4.3 在 `package.json` 添加 `test:e2e:report` 脚本调用 generator
- [ ] T4.4 跑全套，确认报告生成成功

---

## 6. Phase 5 — 验证 + 文档同步

### 6.1 验证
- [ ] `npm run typecheck` 退出码 0
- [ ] `npm run lint` 退出码 0
- [ ] `npm run test:e2e` 退出码 0
- [ ] 手动抽样 5 个用例，确认报告 HTML 截图可读

### 6.2 文档同步
- [ ] `frontend/AGENTS.MD` 测试章节补充 `npm run test:e2e` 命令
- [ ] `frontend/design-system/audit-report.md` 新增 AUDIT-011 治理项并标记 Resolved

---

## 7. 风险与回退

| 风险 | 回退方案 |
|------|---------|
| 后端 8765 不可达 → 大面积失败 | 标记 `infrastructure-error` 隔离 |
| Manifest 扫描误报按钮 | 仅纳入含 `text` slot 或 `aria-label` |
| 报告生成慢 | 先 markdown，HTML 后续增强 |
| 截图体积大 | viewport 固定 1440x900，PNG 压缩 + 删除 fullPage |

---

## 8. Definition of Done

1. 22 路由全部跑通（page-load）
2. 至少 30 个按钮用例跑通（interactions）
3. 4 个设计令牌核对通过
4. 三件套报告生成成功
5. `npm run test:e2e` 单命令复现
6. 文档同步完成
