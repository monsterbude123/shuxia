# 书侠 ShuXia — Codex 项目指令

> 本文件是 Codex CLI 在书侠项目内的最高优先级指令。所有子目录的 AGENTS.md 继承本文件，冲突时子目录优先。

---

## 项目身份

- **名称**：书侠 ShuXia
- **版本**：0.5.0
- **类型**：Tauri 桌面应用（Vue3 前端 + Python FastAPI sidecar 后端 + SQLite + ChromaDB）
- **定位**：亚文化世界构建包管理 + AI 写作引擎，PlotPilot 兼容
- **架构文档**：`docs/architecture.md`（任何设计变更必须先读它）

---

## 会话启动协议 — 规则文件强制加载

> **每次会话开始时，Codex MUST 读取 `.trae/rules/` 目录下的全部规则文件。**

| 文件 | 内容 | 优先级 |
|------|------|--------|
| `项目核心.md` | 引擎驱动、Skills 管理、可视化要求 | P0 |
| `项目规则.md` | 11 条补充禁止行为 + GitNexus 编码流程嵌入 + 不造轮子决策树 | P0 |
| `agent协调协议.md` | 主上下文只协调不执行，通过 Task 委派子代理 | P0 |
| `UI验证铁律.md` | 大脑-眼球流水线：截一帧看一帧，禁止批量操作 | P0 |
| `开发运维.md` | 运维禁 `2>&1`、SDD+DOC SYNC+VERIFY 三件套 | P1 |
| `测试避坑.md` | Mock/monkeypatch 陷阱、Fixture 轻重分离、marker 规范 | P1 |
| `编码心法.md` | Goal Mode 不可收缩、阻塞协议、简洁表达 | P1 |
| `视觉验收.md` | 三阶段验收 + vision-audit 输出协议 JSON schema | P1 |
| `进程管理协议.md` | Supervisor 统一代理进程操作、热更新判定表、熔断机制 | P1 |

**加载时机**：会话首次执行任务前，全部读取一遍。若会话较长，涉及特定领域（如 UI/E2E/进程管理）时重新读取对应文件。

---

## 关键命令（必须用这些，不要发明新命令）

### 后端（在 `backend/` 目录下执行）

```bash
# 环境
uv sync                              # 安装依赖
source .venv/bin/activate            # 激活虚拟环境 (Linux/macOS)
# 或 .venv\Scripts\activate          # Windows

# 运行
uv run python main.py                # 或用 uvicorn
uv run uvicorn main:app --reload --port 8765

# 测试
uv run pytest                        # 全量测试
uv run pytest tests/test_services.py -k "validation"  # 单文件/单关键词
uv run pytest --cov=. --cov-report=term-missing  # 覆盖率

# 校验
uv run ruff check .                  # lint
uv run ruff format --check .         # 格式
uv run mypy .                        # 类型（如配置）
```

### 前端（在 `frontend/` 目录下执行）

```bash
npm install
npm run dev                          # 开发服务器 5173
npm run build                        # 生产构建
npm run typecheck                    # vue-tsc 类型检查
npm run lint                         # ESLint
npm run test:e2e                     # Playwright（需后端先起）
```

### Tauri（在 `frontend/` 目录下执行）

```bash
npm run tauri dev                    # 本地调试（含 sidecar 启动）
npm run tauri build                  # 出 .msi / .dmg
```

### 写作引擎测试（在 `backend/` 目录下执行）

```bash
uv run pytest tests/test_writing_api.py -v     # 写作引擎 API 测试
uv run pytest tests/test_writing_graph.py -v   # LangGraph 管线测试
uv run pytest tests/test_cpms.py -v            # CPMS 提示词系统测试
uv run pytest tests/test_providers.py -v       # LLM Provider 测试
```


### Docker（项目根目录执行）

```bash
# 启动所有容器（后端 + 前端）
docker compose up -d

# 重建并重启（代码/依赖变更后必须执行）
docker compose up -d --build

# 仅重建后端
docker compose up -d --build backend

# 仅重建前端
docker compose up -d --build frontend

# 停止
docker compose down

# 完全重置（含数据卷）
docker compose down -v && docker compose up -d --build
```

> **硬约束：开发期间容器必须保持运行。任何代码变更后必须 `docker compose up -d --build` 重建对应容器，不允许裸机直接跑服务。**

---

## Definition of Done（任务完成判定，缺一不可）

**Codex 不得在回复中声称任务完成，除非以下全部为真：**

1. **代码已写入**：改动已落到磁盘文件，不是仅描述方案。
2. **本地命令已自跑**：受影响范围内的 `pytest` / `npm run typecheck` / `npm run lint` 全部由 Codex 自己执行过，且退出码为 0。
3. **测试已更新**：
   - 新增 public 函数/分支 → 必须有对应测试用例。
   - 修复 bug → 必须有回归测试（先复现再修）。
   - 不允许 `.skip` / `xit` / `@pytest.mark.skip` 跳过测试来让套件变绿。
4. **调用方已同步**：改动 API/模型签名时，必须 `rg` 全仓扫描所有调用点并更新；不允许留下 dangling reference。
5. **文档已同步**：若改动涉及架构、API 路径、数据模型、manifest 规范、错误码 → 同步更新 `docs/architecture.md` 及相关 `README.md`。
6. **错误处理已收口**：后端不允许 `except Exception: pass`；前端不允许 `try/catch` 后吞错；所有非预期异常必须有日志或全局通知。
7. **回复格式合规**（见下方"回复格式"）。

---

## 回复格式（任务结束时必须按此结构输出）

```
[Changed Files]
- path/to/file1.py — 一句话说明改动
- path/to/file2.vue — 一句话说明改动

[Commands Run + Exit Codes]
- uv run pytest — exit 0 (N passed)
- npm run typecheck — exit 0
- uv run ruff check . — exit 0

[Tests Added]
- test_module.py::test_case_name — 说明

[Architecture Doc Updated]
- docs/architecture.md §X — 变更说明

[Remaining TODOs]
- None
  或
- [TODO] 具体未完成项
```

填不出来就说明任务没真正完成，**禁止填"None"造假**。

---

## 禁止行为

- **禁止用 `TODO` / `FIXME` / `pass` / `...` 顶替未实现逻辑**。要么实现，要么明确说"未完成"并停止。
- **禁止删测试**让套件变绿。若测试本身错了，必须先论证为何错、改对，再删。
- **禁止改 `manifest.yaml` 的 schema** 而不更新 `subculture/models/subculture.py` 和 `docs/architecture.md §4.3`。
- **禁止在术语扫描白名单里加例外**绕过红线（见 `docs/architecture.md §6.2`）。如确需新增别名，必须先在 `specs/term-redline-accuracy.md` 立项讨论。
- **禁止静默 catch**：`except Exception: pass` / `except Exception: return None` 一律禁止，至少 `logger.warning(..., exc_info=True)`。
- **禁止向 `docs/` 目录写新文件**，除非任务明确要求。`architecture.md` 是唯一架构真相源。
- **禁止跨服务直接调用数据库**：service 之间只通过显式参数传递，不共享 DB session。
- **禁止前端绕过 `api/client.ts`** 直接 `fetch`/`axios`，所有 HTTP 走统一拦截器。
- **禁止硬编码题材逻辑**：题材差异走 `config/genre_packs/` YAML 配置，不在代码里写死。

---


---

## 铁律（6 条）

1. **NEVER edit code without gitnexus_impact() first**
2. **NEVER commit without gitnexus_detect_changes()**
3. **NEVER write production code without a failing test（TDD 🔴RED first）**
4. **NEVER implement without approved Spec**
5. **NEVER over-engineer — ponytail first, abstraction only when proven**
6. **NEVER skip documentation sync — Doc First, Code Second**

违反任一条 → 立即停止，回退，重来。

---

## 阶段门禁链

| # | 阶段 | 门禁 |
|---|------|------|
| 1 | Context | `impact()` 完成 + 风险等级已汇报 |
| 2 | Spec | Spec approved + Out of Scope 已列出 |
| 3 | Plan | 文档影响清单 + 方案已确认 + P0 文档已同步 |
| 4 | Code | DOC SYNC GATE + 🔴RED + 🟢GREEN |
| 5 | Review | 构建通过 + typecheck 0 + 测试通过 + 覆盖率达标 |
| 6 | Commit | `detect_changes()` 符合预期 + ponytail 检查通过 |

---

## fullstack 规则（常开）

fullstack 技能在本项目常开（SDD+TDD+DOC FIRST）。

### Spec Gate
- MUST: 需求 → `specs/{feature}/spec.md`（approved），Out of Scope 显式列出
- CANNOT: approved 前进入规划

### Plan Gate
- MUST: 文档影响清单 → 方案对比 ≥ 2 → 实施计划
- CANNOT: 用户确认前实现 / "文档稍后补"

### Code Gate
- MUST: DOC SYNC GATE 通过 → 🔴RED → 🟢GREEN
- CANNOT: "先写代码后补测试" / "先快修以后再说" / 修改测试让测试通过

### Review Gate
- MUST: 构建通过 + typecheck 0 + 测试 100% + Lint 0 + 安全扫描无 HIGH
- CANNOT: 有关键问题时批准

### Debug Gate
- MUST: 问题复现 → 根因证据 7 项 → 🔴RED 重现 → 修复 → 回归全过
- CANNOT: "我觉得根因是 X"（无代码证据）/ 3 次修复失败仍继续

---

## ponytail 规则

### 决策阶梯
1. 能不写吗？→ 删掉
2. 标准库能做吗？→ 用标准库
3. 已有的能做吗？→ 复用
4. 简单实现能做吗？→ 写
5. 必须引入新依赖/模式？→ 写注释论证

### 标记格式
`// ponytail: {说明} | 触发条件: {升级条件} | 添加日期: {date}`

---

## 开发工作流补充

### 启动检查
- 每次先观察应用状态：`powershell -File bin/start.ps1 status`
- 优先本地启动 `powershell -File bin/start.ps1 [stop]`，不要用 docker

### 变更前
- 先停止可能锁定的进程（Windows 进程、Docker、WSL 等）再操作

### 数据库
- 只用业务代码操作数据库，不直接操作 DB
- 垃圾数据直接覆盖，不在小事上纠结

### 测试

#### 后端
- 日常开发： `uv run pytest` → 16.58秒（Mock 模式，全量 250 测试）
- 跳过 LLM 测试： `uv run pytest -m "not slow"` → 14.80秒
- 真实 LLM 验证： `$env:SHUXIA_TEST_REAL_LLM="1"; uv run pytest` → 197秒（调用真实 API）

**说明**：默认 Mock 模式下，LLM Provider 自动降级为 MockProvider，不消耗 API 额度。需要验证真实 LLM 行为时设置环境变量 `SHUXIA_TEST_REAL_LLM=1`。

#### E2E 视觉验收：两种模式

- e2e的过程中即时的使用vision-audit 看界面内容，不要把问题堆积起来，如果你已经知道项目本身存在问题的情况下，跑全量e2e完全没意义，大部分时间是 e2e 的 Workflow B 在激活
- 只有你确定你知道没啥问题，就跑一跑e2e 全量，但是e2e全量太重，只能提醒用户主动触发，不要自己尝试。

本项目 E2E 视觉验收分两种模式，AI 按决策树自动选择。**实现细节见 [e2e-module-audit](file:///d:/workspace/ai-dev/shuxia/.codex/skills/e2e-module-audit/SKILL.md) 技能。**

| 模式 | 场景 | 产出 | 速度 |
|------|------|------|------|
| **Workflow A：批量验收** | 全量回归 / CI / 发版 | `_diagnosis.md` + `_logs/` | 分钟级 |
| **Workflow B：即时诊断** | "XX 有问题" / 修 bug 后验证 | 即时结论 → 修复 → 验证 | 秒级 |

##### 模式选择决策树

```
用户输入包含以下关键词？
  ├─ "跑一下 E2E" / "全量" / "回归" / "CI" / "发版"
  │   → Workflow A（批量验收）
  ├─ "XX 页面有问题" / "帮我看看" / "为什么" / "修一下"
  │   → Workflow B（即时诊断）
  ├─ 用户贴了一张截图说有问题
  │   → Workflow B（先复现场景，再收集日志）
  └─ 不确定
      → 问用户："是全量跑模块 E2E 还是针对这个问题即时诊断？"
```

### 网络
- 国内环境，仓库访问超时 → 找最新镜像平替，多准备故障转移配置

### 代码治理
- 修复过程中发现脏逻辑 → 记录并提醒，方便后续执行代码治理
- 优先使用业界已有轮子


## 失败处理协议

- **同一命令连续失败 2 次**：停下来，把两次的错误摘要贴出来，问用户。不要第三次尝试。
- **测试连续失败 2 次同一断言**：停下来分析根因，不要继续打补丁。
- **遇到不熟悉的库 API**：先 `rg` 仓内现有用法，再决定是否引入新依赖。不要凭印象写。
- **sidecar 启动失败**：不要在 backend 单独修，必须连同 `src-tauri/src/main.rs` 一起检查启动协议。

---

## 架构关键约束（改代码前必读）

1. **离线优先**：不允许引入需要联网的依赖（除 manifest 声明的 `compatible_genres` 字段外）。
2. **SQLite 单文件**：所有数据在 `DATA_DIR/shuxia.db`，不允许多 DB 文件。
3. **manifest.yaml 是契约**：导入的 ZIP 必须含 `manifest.yaml` + `docs/`；导出的 ZIP 必须能被自己重新导入。
4. **五维验证**：core_rules / geography / society / culture / daily_life，每维 0-20，总分 100。维度名禁止改。
5. **9 组术语红线**：见 `subculture/services/validation_service.py` 中 `TERM_REDLINES`，规则改动必须同步更新 `docs/architecture.md §6.2`。
6. **引用图**：Markdown 链接 `[text](file.md)` 解析，断裂引用必须出现在 `validations.broken_refs`。
7. **PlotPilot 兼容**：导出格式 = `README.md` + `manifest.yaml` + `docs/`，ZIP 结构不可变。
8. **统一错误响应**：所有 API 错误走 `{success, message, code, details}` 结构，禁止路由层手写 JSON。
9. **DDD 分层**：subculture（亚文化子域）/ engine（写作内核）/ infrastructure（基础设施）/ interfaces（接口层）。不允许跨层依赖。
10. **State-First**：写 LangGraph 节点前先定义 State 字段，再根据 State 反推 SQL DDL。

---

## 文件改动优先级（遇到冲突时）

1. `specs/<feature>.md`（先有规格）
2. `tests/`（先写测试意图）
3. `models/` → `services/` → `routers/`（后端从内到外）
4. `frontend/src/api/` → `stores/` → `views/`（前端从外到内）
5. `docs/architecture.md`（最后同步文档）

---

## 与 Codex 协作的工作流

详见 `specs/` 目录下的功能规格。每个 spec 都是 spec-driven 三段式：

1. **Spec**：需求和验收标准（人写或 Codex 起草人审）
2. **Plan**：实现计划，拆 phase（Codex 写，人审）
3. **Execute**：逐 phase 实现，每 phase 满足 DoD 才进下一个

启动新任务的 prompt 模板见 `prompts/README.md`。

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **shuxia** (10457 symbols, 15881 relationships, 200 execution flows). Use the GitNexus MCP tools to understand code, assess impact, and navigate safely.

> Index stale? Run `node .gitnexus/run.cjs analyze` from the project root — it auto-selects an available runner. No `.gitnexus/run.cjs` yet? `npx gitnexus analyze` (npm 11 crash → `npm i -g gitnexus`; #1939).

## Always Do

- **MUST run impact analysis before editing any symbol.** Before modifying a function, class, or method, run `impact({target: "symbolName", direction: "upstream"})` and report the blast radius (direct callers, affected processes, risk level) to the user.
- **MUST run `detect_changes()` before committing** to verify your changes only affect expected symbols and execution flows. For regression review, compare against the default branch: `detect_changes({scope: "compare", base_ref: "master"})`.
- **MUST warn the user** if impact analysis returns HIGH or CRITICAL risk before proceeding with edits.
- When exploring unfamiliar code, use `query({query: "concept"})` to find execution flows instead of grepping. It returns process-grouped results ranked by relevance.
- When you need full context on a specific symbol — callers, callees, which execution flows it participates in — use `context({name: "symbolName"})`.

## Never Do

- NEVER edit a function, class, or method without first running `impact` on it.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis.
- NEVER rename symbols with find-and-replace — use `rename` which understands the call graph.
- NEVER commit changes without running `detect_changes()` to check affected scope.

## Resources

| Resource | Use for |
|----------|---------|
| `gitnexus://repo/shuxia/context` | Codebase overview, check index freshness |
| `gitnexus://repo/shuxia/clusters` | All functional areas |
| `gitnexus://repo/shuxia/processes` | All execution flows |
| `gitnexus://repo/shuxia/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
|------|---------------------|
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
