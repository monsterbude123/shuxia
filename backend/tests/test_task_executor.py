"""BE-ORCH-05: task_executor.py 单元测试

测试 DAG 执行器核心能力：
- 拓扑排序（Kahn 算法）
- 环检测
- 缺失依赖检测
- 并行同层任务调度
- onFailure 策略（stop_all / skip_continue / retry）
- SSE 事件产出
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest

from engine.task_executor import (
    BuilderTask,
    topological_levels,
    execute_dag,
    DAGCycleError,
    MissingDependencyError,
)


# ============================================================================
# 测试数据辅助
# ============================================================================


def _task(
    tid: str,
    *,
    agent_id: str = "chapter-reviewer",
    depends_on: list[str] | None = None,
    on_failure: str = "skip_continue",
    instruction: str = "test instruction",
) -> BuilderTask:
    return BuilderTask(
        id=tid,
        label=f"label-{tid}",
        agent_id=agent_id,
        instruction=instruction,
        depends_on=depends_on or [],
        status="pending",
        on_failure=on_failure,
    )


# ============================================================================
# 拓扑排序测试
# ============================================================================


class TestTopologicalLevels:
    """Kahn 拓扑排序 — 返回并行执行层级"""

    def test_empty_tasks(self):
        """空任务列表返回空层级"""
        assert topological_levels([]) == []

    def test_single_task(self):
        """单任务单层"""
        tasks = [_task("task-1")]
        levels = topological_levels(tasks)
        assert levels == [["task-1"]]

    def test_linear_chain(self):
        """线性依赖链：task-1 → task-2 → task-3，三层"""
        tasks = [
            _task("task-1"),
            _task("task-2", depends_on=["task-1"]),
            _task("task-3", depends_on=["task-2"]),
        ]
        levels = topological_levels(tasks)
        assert levels == [["task-1"], ["task-2"], ["task-3"]]

    def test_parallel_same_layer(self):
        """无依赖任务在同一层"""
        tasks = [
            _task("task-1"),
            _task("task-2"),
            _task("task-3"),
        ]
        levels = topological_levels(tasks)
        assert len(levels) == 1
        assert set(levels[0]) == {"task-1", "task-2", "task-3"}

    def test_diamond_dependency(self):
        """菱形依赖：task-1 → {task-2, task-3} → task-4"""
        tasks = [
            _task("task-1"),
            _task("task-2", depends_on=["task-1"]),
            _task("task-3", depends_on=["task-1"]),
            _task("task-4", depends_on=["task-2", "task-3"]),
        ]
        levels = topological_levels(tasks)
        assert levels == [["task-1"], ["task-2", "task-3"], ["task-4"]]

    def test_cycle_detection(self):
        """环检测：task-1 → task-2 → task-1 应抛 DAGCycleError"""
        tasks = [
            _task("task-1", depends_on=["task-2"]),
            _task("task-2", depends_on=["task-1"]),
        ]
        with pytest.raises(DAGCycleError):
            topological_levels(tasks)

    def test_missing_dependency(self):
        """缺失依赖：task-1 依赖不存在的 task-x 应抛 MissingDependencyError"""
        tasks = [_task("task-1", depends_on=["task-x"])]
        with pytest.raises(MissingDependencyError):
            topological_levels(tasks)

    def test_self_loop_is_cycle(self):
        """自环：task-1 依赖自身 → 环"""
        tasks = [_task("task-1", depends_on=["task-1"])]
        with pytest.raises(DAGCycleError):
            topological_levels(tasks)


# ============================================================================
# DAG 执行器测试
# ============================================================================


def _parse_sse_events(sse_text: str) -> list[dict[str, Any]]:
    """解析 SSE 文本为事件列表"""
    events: list[dict[str, Any]] = []
    for line in sse_text.split("\n"):
        if line.startswith("data: "):
            try:
                events.append(json.loads(line[6:]))
            except json.JSONDecodeError:
                pass
    return events


class TestExecuteDAG:
    """DAG 执行器 — 拓扑调度 + onFailure 策略 + SSE 产出"""

    @pytest.mark.asyncio
    async def test_three_task_dag_emits_three_completed(self, tmp_path, monkeypatch):
        """提交 3 任务 DAG，SSE 应收到 3 个 task_completed 事件 + 1 个 all_done

        验证 BE-ORCH-02 验收标准：提交 3 任务 DAG，SSE 收到 3 个 completed 事件
        """
        # 准备临时 DB
        import database
        monkeypatch.setattr(database, "DB_PATH", tmp_path / "shuxia.db")
        await database.init_db()

        # Mock run_task_chat：每个任务产出一个 complete 事件
        async def mock_run_task_chat(*, novel_id, agent_id, instruction, task_id=None, **kwargs):
            yield f'data: {json.dumps({"event": "status_change", "task_id": task_id, "status": "running"})}\n\n'
            yield f'data: {json.dumps({"event": "complete", "task_id": task_id, "status": "completed"})}\n\n'

        import engine.task_executor as te
        monkeypatch.setattr(te, "run_task_chat", mock_run_task_chat)

        tasks = [
            _task("task-1", agent_id="chapter-reviewer"),
            _task("task-2", agent_id="plot-designer", depends_on=["task-1"]),
            _task("task-3", agent_id="style-cop", depends_on=["task-1"]),
        ]

        events: list[dict[str, Any]] = []
        async for sse_line in execute_dag(tasks=tasks, novel_id="test-novel"):
            for evt in _parse_sse_events(sse_line):
                events.append(evt)

        # 验证：3 个 task_completed + 1 个 all_done
        completed = [e for e in events if e.get("event") == "task_completed"]
        all_done = [e for e in events if e.get("event") == "all_done"]
        assert len(completed) == 3, f"expected 3 task_completed, got {len(completed)}: {events}"
        assert len(all_done) == 1, f"expected 1 all_done, got {len(all_done)}: {events}"

        # 验证 task_started 也有 3 个
        started = [e for e in events if e.get("event") == "task_started"]
        assert len(started) == 3

    @pytest.mark.asyncio
    async def test_on_failure_stop_all(self, tmp_path, monkeypatch):
        """onFailure=stop_all：第一个任务失败后，后续任务不执行"""
        import database
        monkeypatch.setattr(database, "DB_PATH", tmp_path / "shuxia.db")
        await database.init_db()

        # Mock：task-1 失败（通过 instruction 区分），task-2 不应被调用
        called_instructions: list[str] = []

        async def mock_run_task_chat(*, novel_id, agent_id, instruction, task_id=None, **kwargs):
            called_instructions.append(instruction)
            if instruction == "fail-this":
                yield f'data: {json.dumps({"event": "error", "task_id": task_id, "code": "EXECUTION_ERROR", "message": "mock failure"})}\n\n'
            else:
                yield f'data: {json.dumps({"event": "complete", "task_id": task_id, "status": "completed"})}\n\n'

        import engine.task_executor as te
        monkeypatch.setattr(te, "run_task_chat", mock_run_task_chat)

        tasks = [
            _task("task-1", on_failure="stop_all", instruction="fail-this"),
            _task("task-2", depends_on=["task-1"], on_failure="stop_all", instruction="should-not-run"),
        ]

        events: list[dict[str, Any]] = []
        async for sse_line in execute_dag(tasks=tasks, novel_id="test-novel"):
            for evt in _parse_sse_events(sse_line):
                events.append(evt)

        # task-2 不应被调用（instruction 不在调用记录中）
        assert "should-not-run" not in called_instructions, f"task-2 should not be called, but called_instructions={called_instructions}"

        # 应有 task_failed 事件
        failed = [e for e in events if e.get("event") == "task_failed"]
        assert len(failed) == 1
        assert failed[0]["task_id"] == "task-1"

        # 应有 all_done 事件（标记整体结束）
        all_done = [e for e in events if e.get("event") == "all_done"]
        assert len(all_done) == 1

    @pytest.mark.asyncio
    async def test_on_failure_skip_continue(self, tmp_path, monkeypatch):
        """onFailure=skip_continue：失败任务的下游被跳过，但其他分支继续"""
        import database
        monkeypatch.setattr(database, "DB_PATH", tmp_path / "shuxia.db")
        await database.init_db()

        called_instructions: list[str] = []

        async def mock_run_task_chat(*, novel_id, agent_id, instruction, task_id=None, **kwargs):
            called_instructions.append(instruction)
            if instruction == "fail-this":
                yield f'data: {json.dumps({"event": "error", "task_id": task_id, "code": "EXECUTION_ERROR", "message": "mock failure"})}\n\n'
            else:
                yield f'data: {json.dumps({"event": "complete", "task_id": task_id, "status": "completed"})}\n\n'

        import engine.task_executor as te
        monkeypatch.setattr(te, "run_task_chat", mock_run_task_chat)

        # task-1 失败 → task-2 (依赖 task-1) 被跳过
        # task-3 (独立) 继续执行
        tasks = [
            _task("task-1", on_failure="skip_continue", instruction="fail-this"),
            _task("task-2", depends_on=["task-1"], on_failure="skip_continue", instruction="should-not-run"),
            _task("task-3", on_failure="skip_continue", instruction="ok-to-run"),
        ]

        events: list[dict[str, Any]] = []
        async for sse_line in execute_dag(tasks=tasks, novel_id="test-novel"):
            for evt in _parse_sse_events(sse_line):
                events.append(evt)

        # task-1 和 task-3 被调用，task-2 不被调用（跳过）
        assert "fail-this" in called_instructions
        assert "ok-to-run" in called_instructions
        assert "should-not-run" not in called_instructions

        # task-2 应有 task_skipped 事件
        skipped = [e for e in events if e.get("event") == "task_skipped"]
        assert len(skipped) == 1
        assert skipped[0]["task_id"] == "task-2"

    @pytest.mark.asyncio
    async def test_parallel_same_layer_concurrent(self, tmp_path, monkeypatch):
        """同层任务并行执行（asyncio.gather）"""
        import database
        monkeypatch.setattr(database, "DB_PATH", tmp_path / "shuxia.db")
        await database.init_db()

        # Mock：记录开始/结束时间，验证并行
        import time
        start_times: dict[str, float] = {}
        end_times: dict[str, float] = {}

        async def mock_run_task_chat(*, novel_id, agent_id, instruction, task_id=None, **kwargs):
            start_times[task_id] = time.monotonic()
            await asyncio.sleep(0.1)  # 模拟耗时
            end_times[task_id] = time.monotonic()
            yield f'data: {json.dumps({"event": "complete", "task_id": task_id, "status": "completed"})}\n\n'

        import engine.task_executor as te
        monkeypatch.setattr(te, "run_task_chat", mock_run_task_chat)

        # 3 个无依赖任务，应并行执行
        tasks = [_task(f"task-{i}") for i in range(1, 4)]

        async for _ in execute_dag(tasks=tasks, novel_id="test-novel"):
            pass

        # 验证：所有任务几乎同时开始（间隔 < 50ms）
        starts = sorted(start_times.values())
        max_gap = max(starts) - min(starts)
        assert max_gap < 0.05, f"tasks should start concurrently, max gap={max_gap:.3f}s"

    @pytest.mark.asyncio
    async def test_cycle_raises_before_execution(self, tmp_path, monkeypatch):
        """环检测应在执行前抛出 DAGCycleError"""
        import database
        monkeypatch.setattr(database, "DB_PATH", tmp_path / "shuxia.db")
        await database.init_db()

        tasks = [
            _task("task-1", depends_on=["task-2"]),
            _task("task-2", depends_on=["task-1"]),
        ]

        with pytest.raises(DAGCycleError):
            async for _ in execute_dag(tasks=tasks, novel_id="test-novel"):
                pass
