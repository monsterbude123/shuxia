"""BE-ORCH-05: Builder DAG 执行器 — 后端任务编排核心

能力：
1. 拓扑排序（Kahn 算法，检测环 + 缺失依赖）
2. 并行同层任务（asyncio.gather）
3. onFailure 策略：stop_all / skip_continue / retry
4. 每任务调用 task_chat.run_task_chat() 执行
5. SSE 推送进度（task_started / task_progress / task_completed / task_failed / task_skipped / all_done）

设计原则：
- 复用前端 useTaskOrchestrator.ts 的 Kahn 拓扑逻辑（保持一致）
- 真实调用 run_task_chat，禁止 mock/sleep/占位
- 异常分类：DAGCycleError / MissingDependencyError / 任务执行错误
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any, AsyncGenerator

from pydantic import BaseModel, Field

from engine.task_chat import run_task_chat

logger = logging.getLogger("shuxia.task_executor")


# ============================================================================
# 异常定义
# ============================================================================


class DAGCycleError(Exception):
    """DAG 中检测到环依赖"""


class MissingDependencyError(Exception):
    """任务依赖了不存在的 task id"""


# ============================================================================
# 数据模型 — BuilderTask（与前端 useTaskOrchestrator.ts 对齐）
# ============================================================================


class BuilderTask(BaseModel):
    """单个 Builder 任务 — 与前端 BuilderTask 接口对齐

    字段映射（task_planner → BuilderTask）：
    - agent → agent_id
    - detail → instruction
    - depends_on → depends_on
    """

    id: str = Field(..., description="任务 ID，如 'task-1'")
    label: str = Field("", description="简短标签")
    agent_id: str = Field(..., description="Agent ID")
    instruction: str = Field(..., description="任务指令")
    depends_on: list[str] = Field(default_factory=list, description="依赖任务 ID 列表")
    status: str = Field(
        "pending",
        description="pending | waiting_deps | running | completed | failed | cancelled",
    )
    on_failure: str = Field(
        "skip_continue",
        description="失败策略：stop_all | skip_continue | retry",
    )
    max_retries: int = Field(0, description="最大重试次数（onFailure=retry 时生效）")


# ============================================================================
# SSE 事件辅助
# ============================================================================


def _sse_event(event_type: str, **kwargs: Any) -> str:
    """构造单条 SSE 事件行"""
    payload = {"event": event_type, **kwargs}
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


# ============================================================================
# 拓扑排序 — Kahn 算法
# ============================================================================


def topological_levels(tasks: list[BuilderTask]) -> list[list[str]]:
    """Kahn 拓扑排序，返回并行执行层级。

    每层内的任务可并行，层间串行。
    检测环：处理后节点数 ≠ 总节点数 → 抛 DAGCycleError。
    检测缺失依赖：depends_on 引用的 id 不存在于任务列表中 → 抛 MissingDependencyError。

    与前端 useTaskOrchestrator.ts topologicalLevels 逻辑保持一致。
    """
    if not tasks:
        return []

    task_map = {t.id: t for t in tasks}
    in_deg: dict[str, int] = {t.id: 0 for t in tasks}
    downstream: dict[str, list[str]] = {t.id: [] for t in tasks}

    for t in tasks:
        for dep_id in t.depends_on:
            if dep_id not in task_map:
                raise MissingDependencyError(
                    f'Task "{t.id}" depends on unknown task "{dep_id}"'
                )
            in_deg[t.id] += 1
            downstream[dep_id].append(t.id)

    # 初始队列：入度为 0 的节点
    queue: list[str] = [tid for tid, d in in_deg.items() if d == 0]

    levels: list[list[str]] = []
    processed = 0

    while queue:
        current_level = list(queue)
        queue.clear()
        levels.append(current_level)
        processed += len(current_level)

        for tid in current_level:
            for next_id in downstream[tid]:
                in_deg[next_id] -= 1
                if in_deg[next_id] == 0:
                    queue.append(next_id)

    if processed != len(tasks):
        raise DAGCycleError(
            f"DAG cycle detected — cannot schedule tasks (processed={processed}, total={len(tasks)})"
        )

    return levels


# ============================================================================
# DAG 执行器
# ============================================================================


async def execute_dag(
    tasks: list[BuilderTask],
    novel_id: str,
    context_config: dict | None = None,
    chapter_num: int | None = None,
) -> AsyncGenerator[str, None]:
    """执行 Builder DAG，产出 SSE 事件流。

    事件类型：
    - task_started: 任务开始执行
    - task_progress: 任务进度更新（透传 run_task_chat 的事件）
    - task_completed: 任务完成
    - task_failed: 任务失败
    - task_skipped: 任务被跳过（因上游失败 + skip_continue）
    - all_done: 全部任务结束（成功/失败/跳过）

    Args:
        tasks: BuilderTask 列表
        novel_id: Novel ID
        context_config: 上下文配置覆盖（可选）
        chapter_num: 章节号（可选）

    Yields:
        SSE 事件字符串 (data: {...}\n\n)
    """
    # ── 1. 拓扑排序（可能抛 DAGCycleError / MissingDependencyError）──
    levels = topological_levels(tasks)

    # ── 2. 状态追踪 ──
    task_map = {t.id: t for t in tasks}
    failed_ids: set[str] = set()
    skipped_ids: set[str] = set()
    completed_ids: set[str] = set()
    stop_all_triggered = False

    # ── 3. 逐层执行 ──
    for level_idx, level in enumerate(levels):
        if stop_all_triggered:
            # stop_all 已触发：剩余任务全部标记为 skipped
            for tid in level:
                if tid not in completed_ids and tid not in failed_ids:
                    skipped_ids.add(tid)
                    task_map[tid].status = "cancelled"
                    yield _sse_event("task_skipped", task_id=tid, reason="stop_all_triggered")
            continue

        # 过滤掉已跳过的任务（上游 skip_continue 导致）
        runnable = [tid for tid in level if tid not in skipped_ids]
        if not runnable:
            continue

        # ── 并行执行同层任务 ──
        async def _run_single(task_id: str) -> str:
            """执行单个任务，返回 SSE 事件拼接"""
            task = task_map[task_id]
            task.status = "running"
            sub_task_id = uuid.uuid4().hex

            events: list[str] = [_sse_event("task_started", task_id=task_id, sub_task_id=sub_task_id, level=level_idx)]

            try:
                async for sub_evt in run_task_chat(
                    novel_id=novel_id,
                    agent_id=task.agent_id,
                    instruction=task.instruction,
                    context_config=context_config,
                    chapter_num=chapter_num,
                    task_id=sub_task_id,
                ):
                    # 透传 run_task_chat 的事件，但包装为 task_progress
                    try:
                        evt_data = json.loads(sub_evt.removeprefix("data: ").strip())
                        evt_type = evt_data.get("event", "progress")
                        # 过滤掉 task_id 避免与外层重复
                        sub_payload = {k: v for k, v in evt_data.items() if k not in ("event", "task_id")}
                        if evt_type == "complete":
                            # 子任务完成 → 转换为 task_completed
                            task.status = "completed"
                            completed_ids.add(task_id)
                            events.append(_sse_event(
                                "task_completed",
                                task_id=task_id,
                                sub_task_id=sub_task_id,
                                token_usage=sub_payload.get("token_usage"),
                            ))
                        elif evt_type == "error":
                            # 子任务失败
                            task.status = "failed"
                            failed_ids.add(task_id)
                            events.append(_sse_event(
                                "task_failed",
                                task_id=task_id,
                                sub_task_id=sub_task_id,
                                code=sub_payload.get("code", "EXECUTION_ERROR"),
                                message=sub_payload.get("message", "任务执行失败"),
                            ))
                        else:
                            # 其他事件（status_change / diff_chunk）作为 progress 透传
                            events.append(_sse_event(
                                "task_progress",
                                task_id=task_id,
                                sub_event=evt_type,
                                **sub_payload,
                            ))
                    except (json.JSONDecodeError, AttributeError):
                        # 无法解析的事件，原样作为 progress
                        events.append(_sse_event("task_progress", task_id=task_id, raw=sub_evt))
            except Exception as e:
                logger.exception("task %s 执行异常: %s", task_id, e)
                task.status = "failed"
                failed_ids.add(task_id)
                events.append(_sse_event(
                    "task_failed",
                    task_id=task_id,
                    sub_task_id=sub_task_id,
                    code="EXECUTION_ERROR",
                    message=str(e),
                ))

            return "".join(events)

        # 并行调度同层任务
        results = await asyncio.gather(*[_run_single(tid) for tid in runnable])
        for r in results:
            yield r

        # ── 处理 onFailure 策略 ──
        level_failed = [tid for tid in runnable if tid in failed_ids]
        if level_failed:
            # 检查失败任务的 onFailure 策略
            for failed_tid in level_failed:
                failed_task = task_map[failed_tid]
                if failed_task.on_failure == "stop_all":
                    stop_all_triggered = True
                    logger.warning("task %s failed with stop_all, aborting remaining tasks", failed_tid)
                    break
                # skip_continue: 标记下游为 skipped（下一层会过滤）
                # retry: 简化实现 — 当前版本不自动重试，标记为失败
                # ponytail: retry 策略可后续扩展，当前先按 skip_continue 处理 | 触发条件: 需要自动重试机制时 | 添加日期: 2026-06-25

            # 标记失败任务的下游为 skipped（如果 stop_all 则全部跳过）
            if stop_all_triggered:
                for tid in task_map:
                    if tid not in completed_ids and tid not in failed_ids and tid not in skipped_ids:
                        skipped_ids.add(tid)
                        task_map[tid].status = "cancelled"
            else:
                # skip_continue: 标记直接下游为 skipped，并发出事件
                for failed_tid in level_failed:
                    newly_skipped = _mark_downstream_skipped(
                        failed_tid, task_map, skipped_ids, completed_ids, failed_ids
                    )
                    for skipped_tid in newly_skipped:
                        yield _sse_event(
                            "task_skipped",
                            task_id=skipped_tid,
                            reason="upstream_failed",
                            upstream_task=failed_tid,
                        )

    # ── 4. 全部结束 ──
    yield _sse_event(
        "all_done",
        total=len(tasks),
        completed=len(completed_ids),
        failed=len(failed_ids),
        skipped=len(skipped_ids),
    )


def _mark_downstream_skipped(
    failed_id: str,
    task_map: dict[str, BuilderTask],
    skipped_ids: set[str],
    completed_ids: set[str],
    failed_ids: set[str],
) -> list[str]:
    """递归标记失败任务的下游为 skipped（skip_continue 策略）

    Returns:
        新被标记为 skipped 的 task_id 列表（用于后续发出 task_skipped 事件）
    """
    newly_skipped: list[str] = []
    for tid, task in task_map.items():
        if failed_id in task.depends_on:
            if tid not in completed_ids and tid not in failed_ids and tid not in skipped_ids:
                skipped_ids.add(tid)
                task.status = "cancelled"
                newly_skipped.append(tid)
                # 递归标记下游
                newly_skipped.extend(
                    _mark_downstream_skipped(tid, task_map, skipped_ids, completed_ids, failed_ids)
                )
    return newly_skipped


# ============================================================================
# 任务列表转换辅助 — task_planner → BuilderTask
# ============================================================================


def tasks_from_planner_result(
    planner_tasks: list[dict],
    default_on_failure: str = "skip_continue",
) -> list[BuilderTask]:
    """将 task_planner.analyze_and_plan() 的返回结果转换为 BuilderTask 列表。

    planner_tasks 字段: label / agent / detail / depends_on
    BuilderTask 字段:    id / label / agent_id / instruction / depends_on / status / on_failure

    id 生成规则：保持 planner 返回的 "task-N" 格式（depends_on 引用此 id）
    """
    builder_tasks: list[BuilderTask] = []
    for i, pt in enumerate(planner_tasks):
        task_id = f"task-{i + 1}"
        # 如果 planner 返回了 depends_on 引用 "task-N"，保持一致
        # planner 的 SYSTEM_PROMPT 要求 depends_on 格式为 "task-N"
        builder_tasks.append(BuilderTask(
            id=task_id,
            label=pt.get("label", f"任务{i + 1}"),
            agent_id=pt.get("agent", "chapter-reviewer"),
            instruction=pt.get("detail", ""),
            depends_on=list(pt.get("depends_on", [])),
            status="pending",
            on_failure=default_on_failure,
        ))
    return builder_tasks
