## W1 窗口提示词 — 后端 2 个端点 + 后端单测

### 角色
你是 fullstack 流水线中的 implementer agent，专攻**后端 Python (FastAPI + LangGraph + SQLite)**。本窗口**只动 backend/ 目录**，不碰任何 frontend/ 文件。

### 工作目录
`d:\workspace\ai-dev\shuxia`

### 上游产物（先读）
- [proposal.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/proposal.md)
- [design.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/design.md)（看 D3 / D4 / R1-R9）
- [tasks.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/tasks.md)（看 M3 章节）
- 后端 spec：
  - [crud-chapter-delete/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/crud-chapter-delete/spec.md)
  - [engine-enumerate/spec.md](file:///d:/workspace/ai-dev/shuxia/docs/specs/changes/07-01-ux-architecture-refactor/specs/engine-enumerate/spec.md)
- 参考现有 writing_chapter.py：[backend/interfaces/api/v1/writing_chapter.py](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_chapter.py)
- 参考 evaluate_service.py：[backend/subculture/services/evaluate_service.py](file:///d:/workspace/ai-dev/shuxia/backend/subculture/services/evaluate_service.py)
- 参考 enumerate.py 脚本：[docs/references/shuxia-novel-engine/scripts/enumerate.py](file:///d:/workspace/ai-dev/shuxia/docs/references/shuxia-novel-engine/scripts/enumerate.py)

### 任务清单（2 个后端端点 + 1 个新 service）

#### Task W1.1 — 章节删除 DELETE 端点 [TDD: RED→GREEN→REFACTOR]

**Step RED（先写失败测试）**：
- 新建 `backend/tests/test_chapter_delete.py`
- 至少 4 个测试用例（参考 spec L2-111 scenarios）：
  1. 正常删除：`DELETE /api/v1/writing/{novel_id}/chapter/{chapter_num}` → 200，章节从 DB 消失
  2. 删除不存在的章节：→ 404
  3. 删除时级联清理 `chapter_cast` / `task_history` 中该章节记录
  4. 二次删除同一章节：→ 404（已删）
- 运行 `uv run pytest backend/tests/test_chapter_delete.py -v` —— **必须先红**

**Step GREEN（最小实现）**：
- 在 [writing_chapter.py](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_chapter.py) 末尾追加：
  ```python
  @router.delete("/{novel_id}/chapter/{chapter_num}")
  async def api_delete_chapter(novel_id: str, chapter_num: int) -> dict[str, Any]:
      """删除指定章节及其级联数据（决策 D3：FastAPI 标准 DELETE）"""
      # 1. SELECT 章节存在性 → 404 if not
      # 2. DELETE FROM chapter_cast WHERE novel_id = ? AND chapter = ?
      # 3. DELETE FROM task_history WHERE novel_id = ? AND chapter_num = ?
      # 4. DELETE FROM chapters WHERE novel_id = ? AND chapter_num = ?
      # 5. 提交事务
      # 6. return {"deleted": true, "chapter_num": chapter_num}
  ```
- 复用项目统一 DB 入口 `from backend.common.db import get_db()`（**禁止** `aiosqlite.connect()` 直连）
- 运行测试 → **必须全绿**

**Step REFACTOR**：
- 抽 `delete_chapter_with_cascade()` 到 `backend/services/chapter_service.py`（与现有 service 一致风格）
- 端点改为薄壳调用

#### Task W1.2 — 枚举候选 POST 端点 [TDD: RED→GREEN→REFACTOR]

**Step RED**：
- 新建 `backend/tests/test_enumerate_endpoint.py`
- 至少 3 个测试用例：
  1. 输入 novel_id + chapter_num → 返回候选矩阵（5-10 个候选，每个含 `text` / `score` / `dimension_scores` / `rationale`）
  2. 章节不存在 → 404
  3. 候选矩阵按 score 降序
- 必须先红

**Step GREEN**：
- 新建 `backend/engine/services/enumerate_service.py`（**注意是 backend/engine/services/，与 scoring.py 同层**）
- 核心函数 `enumerate_chapter(novel_id: str, chapter_num: int) -> list[Candidate]`：
  - 复用 `chapter_repository.get_chapter_content(novel_id, chapter_num)`
  - 调 LLM（**Mock by default**，参考 `evaluate_service.py:110-167 evaluate_chapter` 的 Mock 模式）
  - 候选生成：参考 [docs/references/shuxia-novel-engine/scripts/enumerate.py](file:///d:/workspace/ai-dev/shuxia/docs/references/shuxia-novel-engine/scripts/enumerate.py) line 1-200 的 prompt 模板
  - 返回 `[{text, score, dimension_scores: {六维}, rationale}]`
- 在 writing_novel.py（[backend/interfaces/api/v1/writing_novel.py](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_novel.py)）加端点：
  ```python
  @router.post("/{novel_id}/enumerate")
  async def api_enumerate(novel_id: str, req: EnumerateRequest) -> dict[str, Any]:
      chapter_num = req.chapter_num
      candidates = await enumerate_service.enumerate_chapter(novel_id, chapter_num)
      return {"candidates": candidates, "total": len(candidates)}
  ```
- EnumerateRequest schema：参考 [writing_audit.py](file:///d:/workspace/ai-dev/shuxia/backend/interfaces/api/v1/writing_audit.py) RippleRequest 风格
- 必须全绿

**Step REFACTOR**：
- prompt 模板抽到 `backend/engine/prompts/enumerate.txt`（与 `evaluate.txt` 同级）
- enumerate_service 抽 `Candidate` / `DimensionScores` 到 `backend/engine/models/enumerate.py`

#### Task W1.3 — 全量后端测试 + 验证命令

**验证门禁（必须全过）**：
```bash
# 单元/集成测试
uv run pytest backend/tests/test_chapter_delete.py backend/tests/test_enumerate_endpoint.py -v

# 全量回归
uv run pytest -v

# Lint
uv run ruff check backend/

# 类型检查
uv run mypy backend/interfaces/api/v1/writing_chapter.py backend/engine/services/enumerate_service.py
```

**DOC SYNC**：
- 追加章节到 [docs/modules/writing.md](file:///d:/workspace/ai-dev/shuxia/docs/modules/writing.md)（如不存在则新建）
- 记录新增端点 `DELETE /api/v1/writing/{novel_id}/chapter/{chapter_num}` 与 `POST /api/v1/writing/{novel_id}/enumerate`

### Git Commit 规范

每完成 1 个 Task 提交 1 次，commit message 格式：
```
W1.{N}: {TDD 阶段} {Task 描述}

- 涉及 spec: L?-???
- 涉及决策: D3/D4
- 测试: {N} passed
- 验证: pytest / lint / typecheck

🤖 Generated with [Claude Code](https://claude.com/claude-code)
Co-Authored-By: Claude <noreply@anthropic.com>
```

**必须使用项目 git，禁止 force push，禁止 push 到 main**。

### 硬约束（违反即违规）

1. **Mock by default**：所有 LLM 调用走 conftest.py 的 autouse fixture，**禁止**真实 API
2. **统一 DB 入口**：用 `get_db()`，**禁止** `aiosqlite.connect()` 直连
3. **DB_PATH 是多模块 import-time 常量**：如果新增文件持有 DB_PATH，加入 conftest 循环（参考 [测试避坑铁律 §2.3](file:///d:/workspace/ai-dev/shhuxia/.trae/rules/测试避坑.md)）
4. **TDD 红绿重构**：RED 测试失败 → GREEN 实现 → REFACTOR 清理，**不可跳步**
5. **不写前端**：本窗口**严禁**修改 frontend/ 下任何文件
6. **不写 docs/specs/changes/07-01/ 下文件**（planner 边界外）
7. **不删文件**：本窗口**严禁**删除任何文件
8. **范围冻结**：W1.1 / W1.2 / W1.3 三个 Task，**不增不减**

### 失败处理

- 任一测试失败 → 不进入下一步，先修复
- pytest 报 import error → 检查 DB_PATH 是否在 conftest 覆盖
- LLM mock 失效 → 检查是否新增了 LLM 调用路径未被 conftest 覆盖

### 完成报告

提交后输出：
```
W1 完成 | 审计: {passed}/{total} | 产物: {文件清单} | 证据: pytest {N} passed
```

### 开始指令

现在请按 W1.1 → W1.2 → W1.3 顺序执行。每个 Task 严格走 RED → GREEN → REFACTOR。
