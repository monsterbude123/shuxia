"""Unified Orchestrator — 一条指令驱动全流程（BE-FIX-03）

提供统一入口，根据 mode 自动路由到 chapter_writing_graph 或 task_planner→task_executor。

模式:
- "auto": 关键词判断意图 → 自动路由
- "chapter": 跳过判断，直接走章级写作管线
- "task": 跳过判断，直接走 task 拆解→执行

SSE 输出: status_change | diff_chunk | complete | error
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator

import aiosqlite
from database import get_db

logger = logging.getLogger("shuxia.orchestrator")


def _event(event_type: str, **kwargs: Any) -> str:
    payload = {"event": event_type, **kwargs}
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _is_chapter_writing_intent(instruction: str) -> bool:
    """ponytail: 简单关键词匹配判断 chapter 意图，避免多一次 LLM 调用"""
    chapter_keywords = [
        "写第", "写第", "生成第", "创作第", "续写", "推进第",
        "写一章", "写第N", "撰写第", "开始写第", "章",
    ]
    task_keywords = [
        "检查", "审查", "审阅", "修改", "改写", "润色", "纠错",
        "伏笔", "OOC", "角色一致性", "一致性", "文风", "节奏",
        "优化", "改进", "调整",
    ]

    low = instruction.lower()
    chap_hit = any(kw in instruction for kw in chapter_keywords)
    task_hit = any(kw in instruction for kw in task_keywords)

    if chap_hit and not task_hit:
        return True
    if task_hit and not chap_hit:
        return False
    # 都有或都没有 → 默认 task（更安全，task 路径可以拆解出写作子任务）
    return False


async def _run_chapter_pipeline(
    novel_id: str,
    instruction: str,
    task_id: str,
    cancel_event: asyncio.Event | None = None,
) -> AsyncGenerator[str, None]:
    """章级写作管线: chapter_writing_graph → 结果入库"""
    from engine.graph.chapter_writing_graph import compile_graph
    from engine.graph.checkpoint import thread_config
    from engine.graph.states import WriterState

    yield _event("status_change", task_id=task_id, status="running",
                 message=f"启动章级写作管线: {instruction[:50]}...")

    # 从 instruction 中提取章节号（简单位置匹配）
    chapter_num = 1
    import re
    m = re.search(r'第(\d+)章', instruction)
    if m:
        chapter_num = int(m.group(1))

    try:
        graph = compile_graph()
        config = thread_config(novel_id, str(chapter_num))

        initial_state: WriterState = {
            "novel_id": novel_id,
            "chapter_num": chapter_num,
            "instruction": instruction,
            "chapter_content": "",
            "beat_sheet": [],
            "voice_profile": {},
            "review_result": {},
            "revise_count": 0,
            "max_revise": 5,
            "foreshadows": [],
            "context_cache": {},
            "doc_gate_pass": False,
            "error_log": [],
            "output": {},
        }

        async for event in graph.astream(initial_state, config):
            for node_name, node_output in event.items():
                yield _event("status_change", task_id=task_id,
                             status=f"node_{node_name}",
                             message=f"节点完成: {node_name}")

        yield _event("complete", task_id=task_id,
                     message="章级写作管线完成",
                     chapter_num=chapter_num)

    except Exception as e:
        logger.exception("章节写作管线失败: %s", e)
        yield _event("error", task_id=task_id,
                     code="CHAPTER_PIPELINE_ERROR", message=str(e))


async def _run_task_pipeline(
    novel_id: str,
    instruction: str,
    task_id: str,
    cancel_event: asyncio.Event | None = None,
) -> AsyncGenerator[str, None]:
    """Task 路径: task_planner → task_executor"""
    from engine.task_planner import analyze_and_plan
    from engine.task_executor import execute_dag

    yield _event("status_change", task_id=task_id, status="planning",
                 message="正在分析指令并拆解任务...")

    try:
        # Step 1: 规划
        plan_data = await analyze_and_plan(instruction)
        dag_tasks = plan_data.get("tasks", [])
        dag_edges = plan_data.get("edges", [])

        if not dag_tasks:
            yield _event("error", task_id=task_id,
                         code="PLAN_EMPTY", message="未能拆解出有效任务")
            return

        yield _event("status_change", task_id=task_id, status="planned",
                     message=f"已拆解 {len(dag_tasks)} 个任务",
                     plan={"tasks": dag_tasks, "edges": dag_edges})

        # Step 2: 执行 DAG
        async for exec_event in execute_dag(
            novel_id=novel_id,
            tasks=dag_tasks,
            edges=dag_edges,
            cancel_event=cancel_event,
        ):
            yield exec_event

        yield _event("complete", task_id=task_id,
                     message="任务执行完成")

    except Exception as e:
        logger.exception("Task 执行失败: %s", e)
        yield _event("error", task_id=task_id,
                     code="TASK_EXECUTION_ERROR", message=str(e))


async def execute_instruction(
    *,
    novel_id: str,
    instruction: str,
    mode: str = "auto",
    model: str | None = None,
    cancel_event: asyncio.Event | None = None,
) -> AsyncGenerator[str, None]:
    """统一指令执行入口

    Args:
        novel_id: 小说 ID
        instruction: 用户自然语言指令
        mode: "auto" | "chapter" | "task"
        model: LLM 模型名（可选）
        cancel_event: 取消事件

    Yields:
        SSE 事件字符串
    """
    task_id = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()

    # Determine mode
    if mode == "auto":
        mode = "chapter" if _is_chapter_writing_intent(instruction) else "task"

    route_label = "章级写作" if mode == "chapter" else "Task 编排"
    yield _event("status_change", task_id=task_id, status="started",
                 message=f"路由至 {route_label} 模式",
                 mode=mode, instruction=instruction[:100],
                 novel_id=novel_id, started_at=now)

    # Persist start state
    try:
        async with get_db() as db:
            await db.execute(
                "INSERT INTO task_history (id, novel_id, mode, instruction, "
                "status, started_at, created_at) "
                "VALUES (?, ?, ?, ?, 'running', ?, ?)",
                (task_id, novel_id, mode, instruction, now, now),
            )
            await db.commit()
    except Exception as e:
        logger.warning("写入 task_history (running) 失败: %s", e)

    try:
        if mode == "chapter":
            async for ev in _run_chapter_pipeline(
                novel_id, instruction, task_id, cancel_event
            ):
                yield ev
        else:
            async for ev in _run_task_pipeline(
                novel_id, instruction, task_id, cancel_event
            ):
                yield ev

        # Mark complete
        try:
            async with get_db() as db:
                await db.execute(
                    "UPDATE task_history SET status='done', completed_at=?, "
                    "updated_at=? WHERE id=?",
                    (datetime.now(timezone.utc).isoformat(),
                     datetime.now(timezone.utc).isoformat(), task_id),
                )
                await db.commit()
        except Exception as e:
            logger.warning("写入 task_history (done) 失败: %s", e)

    except asyncio.CancelledError:
        yield _event("error", task_id=task_id,
                     code="CANCELLED", message="任务被取消")
        try:
            async with get_db() as db:
                await db.execute(
                    "UPDATE task_history SET status='failed', "
                    "error='任务被取消' WHERE id=?",
                    (task_id,),
                )
                await db.commit()
        except Exception:
            pass
    except Exception as e:
        logger.exception("execute_instruction 异常: %s", e)
        yield _event("error", task_id=task_id,
                     code="EXECUTION_ERROR", message=str(e))
        try:
            async with get_db() as db:
                await db.execute(
                    "UPDATE task_history SET status='failed', error=? WHERE id=?",
                    (str(e)[:500], task_id),
                )
                await db.commit()
        except Exception:
            pass
