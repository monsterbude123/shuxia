"""写作引擎 API — 任务聊天 / 控制 / 模板 / 内联编辑 / 编排执行路由"""

from __future__ import annotations

import asyncio
import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from .writing_models import (
    TaskChatRequest,
    InlineEditRequest,
    TaskTemplateCreate,
    TaskTemplateUpdate,
    TaskPlanRequest,
    TaskPlanResponse,
    BuilderRunRequest,
    ExecuteInstructionRequest,
)

logger = logging.getLogger("shuxia.writing_api")

router = APIRouter(tags=["写作引擎"])

# 用于取消正在执行的 SSE 任务
_task_cancel_events: dict[str, asyncio.Event] = {}


# ============================================================================
# v0.5: Task Chat — Agent/Skill 对话（Chat + Builder 共用）
# ============================================================================


@router.post("/{novel_id}/task/chat")
async def api_task_chat(novel_id: str, req: TaskChatRequest):
    """Agent/Skill 对话 SSE — 用于 Chat 模式和 Builder 模式

    输入: { agent_id, skill_id?, instruction, context_config?, chapter_num? }
    输出: SSE 流 (status_change | diff_chunk | complete | error)
    持久化: task_history 表
    """
    from engine.task_chat import run_task_chat

    # 验证 novel 存在
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id FROM novels WHERE id = ?", (novel_id,)
        )
        if not row:
            async def _err():
                yield f"data: {json.dumps({'event': 'error', 'task_id': '', 'code': 'NOVEL_NOT_FOUND', 'message': 'Novel 不存在'}, ensure_ascii=False)}\n\n"
            return StreamingResponse(_err(), media_type="text/event-stream")

    # 预生成 task_id + cancel_event
    task_id = uuid.uuid4().hex
    cancel_event = asyncio.Event()
    _task_cancel_events[task_id] = cancel_event

    async def _generate():
        try:
            async for evt in run_task_chat(
                novel_id=novel_id,
                agent_id=req.agent_id,
                instruction=req.instruction,
                skill_id=req.skill_id,
                context_config=req.context_config,
                chapter_num=req.chapter_num,
                task_id=task_id,
                cancel_event=cancel_event,
            ):
                yield evt
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'task_id': task_id, 'code': 'STREAM_ERROR', 'message': str(e)}, ensure_ascii=False)}\n\n"
        finally:
            _task_cancel_events.pop(task_id, None)

    return StreamingResponse(
        _generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ============================================================================
# v0.5: Task Control — 取消 / 状态查询 / 任务模板 CRUD
# ============================================================================


@router.post("/{novel_id}/task/{task_id}/cancel")
async def api_task_cancel(novel_id: str, task_id: str):
    """取消正在执行的 SSE 流任务

    如果任务处于 running 状态，设置 cancel_event 中断 SSE 流，
    并更新 task_history 状态为 'cancelled'。
    如果任务不存在或已完成则返回 400。
    """
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id, novel_id, status FROM task_history WHERE id = ?",
            (task_id,),
        )
        if not row:
            raise HTTPException(status_code=400, detail="任务不存在")
        task = dict(row[0])
        if str(task.get("novel_id")) != novel_id:
            raise HTTPException(status_code=400, detail="任务不属于该 Novel")

    status = task.get("status", "")
    if status in ("completed", "failed", "cancelled"):
        raise HTTPException(status_code=400, detail=f"任务已结束（{status}），无法取消")

    if status != "running":
        raise HTTPException(status_code=400, detail=f"任务状态为 '{status}'，无法取消")

    # 触发取消
    cancel_event = _task_cancel_events.get(task_id)
    if cancel_event:
        cancel_event.set()

    # 更新数据库状态
    now = datetime.now(timezone.utc).isoformat()
    async with get_db() as db:
        await db.execute(
            "UPDATE task_history SET status = 'cancelled', completed_at = ? WHERE id = ?",
            (now, task_id),
        )
        await db.commit()

    return {"success": True, "task_id": task_id, "status": "cancelled"}


@router.get("/{novel_id}/task/{task_id}/status")
async def api_task_status(novel_id: str, task_id: str):
    """查询任务当前状态"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id, novel_id, status, started_at FROM task_history WHERE id = ?",
            (task_id,),
        )
        if not row:
            raise HTTPException(status_code=400, detail="任务不存在")
        task = dict(row[0])
        if str(task.get("novel_id") or "") != novel_id:
            raise HTTPException(status_code=400, detail="任务不属于该 Novel")

    return {
        "task_id": task_id,
        "status": task.get("status"),
        "progress": (
            "running" if task.get("status") == "running" else
            "completed" if task.get("status") == "completed" else
            "cancelled" if task.get("status") == "cancelled" else
            "failed" if task.get("status") == "failed" else
            "pending"
        ),
        "started_at": task.get("started_at"),
    }


# ── 任务模板 CRUD ──


@router.get("/{novel_id}/task/templates")
async def api_task_templates_list(novel_id: str):
    """获取所有任务模板列表"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id, name, description, tasks_json, created_at, updated_at "
            "FROM task_templates ORDER BY created_at DESC"
        )
        templates = []
        for r in rows:
            d = dict(r)
            try:
                d["tasks_json"] = json.loads(d["tasks_json"])
            except (json.JSONDecodeError, TypeError):
                d["tasks_json"] = []
            templates.append(d)
    return {"templates": templates}


@router.post("/{novel_id}/task/templates")
async def api_task_templates_create(novel_id: str, req: TaskTemplateCreate):
    """创建新任务模板"""
    import aiosqlite
    from database import get_db
    template_id = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()

    async with get_db() as db:
        await db.execute(
            "INSERT INTO task_templates (id, name, description, tasks_json, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (template_id, req.name, req.description, json.dumps(req.tasks_json, ensure_ascii=False), now, now),
        )
        await db.commit()

    return {
        "success": True,
        "template": {
            "id": template_id,
            "name": req.name,
            "description": req.description,
            "tasks_json": req.tasks_json,
            "created_at": now,
            "updated_at": now,
        },
    }


@router.put("/{novel_id}/task/templates/{template_id}")
async def api_task_templates_update(novel_id: str, template_id: str, req: TaskTemplateUpdate):
    """更新任务模板"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id FROM task_templates WHERE id = ?", (template_id,)
        )
        if not row:
            raise HTTPException(status_code=400, detail="模板不存在")

        now = datetime.now(timezone.utc).isoformat()
        updates: dict[str, Any] = {"updated_at": now}
        if req.name is not None:
            updates["name"] = req.name
        if req.description is not None:
            updates["description"] = req.description
        if req.tasks_json is not None:
            updates["tasks_json"] = json.dumps(req.tasks_json, ensure_ascii=False)

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        vals = list(updates.values()) + [template_id]
        await db.execute(
            f"UPDATE task_templates SET {set_clause} WHERE id = ?", vals)
        await db.commit()

    return {"success": True, "template_id": template_id}


@router.delete("/{novel_id}/task/templates/{template_id}")
async def api_task_templates_delete(novel_id: str, template_id: str):
    """删除任务模板"""
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id FROM task_templates WHERE id = ?", (template_id,)
        )
        if not row:
            raise HTTPException(status_code=400, detail="模板不存在")

        await db.execute("DELETE FROM task_templates WHERE id = ?", (template_id,))
        await db.commit()

    return {"success": True, "template_id": template_id}


# ============================================================================
# v0.5: Inline Edit — 行内编辑 SSE 流式 diff
# ============================================================================


@router.post("/{novel_id}/chapter/{chapter_num}/inline-edit")
async def api_inline_edit(novel_id: str, chapter_num: int, req: InlineEditRequest):
    """行内编辑 SSE — 选中文本 + 指令 → 流式 diff 响应

    复用 run_task_chat() 的核心 LLM 流式调用逻辑，但不持久化到 task_history。
    agent_id / skill_id 可选，不传则跳过 Agent/Skill 加载流程。
    """
    from engine.task_chat import _event, _load_agent, _load_skill, _build_system_prompt, _load_novel_context
    from infrastructure.ai.llm_client import _get_client, LLM_MODEL, is_mock

    # 验证 novel 存在
    import aiosqlite
    from database import get_db
    async with get_db() as db:
        row = await db.execute_fetchall(
            "SELECT id FROM novels WHERE id = ?", (novel_id,)
        )
        if not row:
            async def _err():
                yield f"data: {json.dumps({'event': 'error', 'code': 'NOVEL_NOT_FOUND', 'message': 'Novel 不存在'}, ensure_ascii=False)}\n\n"
            return StreamingResponse(_err(), media_type="text/event-stream")

    # 自动拼接 instruction
    merged_instruction = (
        f"用户选中了以下文本，请按要求修改并返回 diff 格式的结果：\n"
        f"---\n{req.selected_text}\n---\n"
        f"指令：{req.instruction}"
    )

    async def _generate():
        try:
            # ── 1. thinking 事件 ──
            yield _event("thinking", message="正在分析选中文本并生成修改建议...")

            # ── 2. 构建 messages ──
            user_message = merged_instruction
            messages: list[dict] = []

            if req.agent_id or req.skill_id:
                # 加载 Agent / Skill + Novel 上下文
                async with get_db() as db:
                    agent = None
                    skill = None
                    if req.agent_id:
                        agent = await _load_agent(req.agent_id, db)
                    if req.skill_id:
                        skill = await _load_skill(req.skill_id, db)
                    if agent:
                        system_prompt = _build_system_prompt(agent, skill)
                        messages.append({"role": "system", "content": system_prompt})
                    # 附加 Novel 上下文
                    ctx = await _load_novel_context(novel_id, chapter_num, db)
                    if ctx:
                        user_message += f"\n\n---\n## 写作上下文\n{ctx}"

            messages.append({"role": "user", "content": user_message})

            # ── 4. 调用 LLM 流式生成 ──
            if is_mock():
                mock_text = (
                    f"【行内编辑建议】\n\n"
                    f"选中文本: {req.selected_text[:100]}...\n"
                    f"指令: {req.instruction[:100]}\n\n"
                    f"这是一个 Mock 响应。在真实 LLM 模式下，这里将是 AI 生成的 diff 修改建议。"
                )
                yield _event("diff_chunk", content=mock_text, index=0)
                yield _event("complete", message="行内编辑完成")
            else:
                client = _get_client()
                model_name = LLM_MODEL
                stream = await client.chat.completions.create(
                    model=model_name,
                    temperature=0.7,
                    max_tokens=4096,
                    messages=messages,
                    stream=True,
                )

                chunk_index = 0
                async for chunk in stream:
                    if chunk.choices and len(chunk.choices) > 0:
                        delta = chunk.choices[0].delta
                        if delta and delta.content:
                            yield _event(
                                "diff_chunk",
                                content=delta.content,
                                index=chunk_index,
                            )
                            chunk_index += 1

                yield _event("complete", message="行内编辑完成")

        except Exception as e:
            logger.exception("inline_edit 执行异常: %s", e)
            yield _event("error", code="EXECUTION_ERROR", message=str(e))

    return StreamingResponse(
        _generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ============================================================================
# BE-ORCH-01 / BE-ORCH-02: 编排闭环 — task/plan + task/builder/run
# ============================================================================


@router.post("/{novel_id}/task/plan", response_model=TaskPlanResponse)
async def api_task_plan(novel_id: str, req: TaskPlanRequest) -> TaskPlanResponse:
    """BE-ORCH-01: 任务拆解 — 调用 task_planner.analyze_and_plan() 拆解用户指令为任务 DAG

    流程：
    1. 验证 novel 存在
    2. 加载 novel 上下文（title/chapters 等）
    3. 调用 task_planner.analyze_and_plan() 拆解
    4. 转换为 BuilderTask 格式（id/label/agent_id/instruction/depends_on/status/on_failure）
    5. 返回 {tasks, plan_summary}

    Mock LLM 模式下走关键词匹配预设方案；真实 LLM 模式下走 chat() 调用。
    """
    import aiosqlite
    from database import get_db
    from engine.task_planner import analyze_and_plan
    from engine.task_executor import tasks_from_planner_result

    # ── 1. 验证 novel 存在 + 加载上下文 ──
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id, title, status FROM novels WHERE id = ?",
            (novel_id,),
        )
        if not rows:
            raise HTTPException(status_code=404, detail=f"Novel '{novel_id}' 不存在")

        novel_row = rows[0]
        ch_rows = await db.execute_fetchall(
            "SELECT number, title, status FROM chapters WHERE novel_id = ? ORDER BY number",
            (novel_id,),
        )

    novel_context = {
        "novel_id": novel_id,
        "title": novel_row["title"],
        "status": novel_row["status"],
        "chapter_count": len(ch_rows),
        "chapters": [dict(c) for c in ch_rows[:20]],  # 限制上下文长度
    }

    # 附加 context 中的 chapter_num
    if req.context and req.context.get("chapter_num"):
        novel_context["target_chapter"] = req.context["chapter_num"]

    # ── 2. 调用 task_planner 拆解 ──
    try:
        planner_tasks = await analyze_and_plan(
            instruction=req.instruction,
            novel_context=novel_context,
        )
    except Exception as e:
        logger.exception("task_planner 调用失败: %s", e)
        raise HTTPException(status_code=500, detail=f"任务拆解失败: {e}")

    if not planner_tasks:
        raise HTTPException(status_code=500, detail="任务拆解返回空列表")

    # ── 3. 转换为 BuilderTask 格式 ──
    builder_tasks = tasks_from_planner_result(planner_tasks)

    # ── 4. 构建摘要 ──
    plan_summary = (
        f"已拆解为 {len(builder_tasks)} 个任务"
        f"（涉及 Agent: {', '.join(sorted({t.agent_id for t in builder_tasks}))}）"
    )

    return TaskPlanResponse(
        tasks=[t.model_dump() for t in builder_tasks],
        plan_summary=plan_summary,
    )


# ============================================================================
# BE-ORCH-02: task/builder/run — SSE 流式执行 Builder DAG
# ============================================================================


@router.post("/{novel_id}/task/builder/run")
async def api_task_builder_run(novel_id: str, req: BuilderRunRequest):
    """BE-ORCH-02: Builder 执行 — SSE 流式推送 DAG 执行进度

    事件类型：
    - task_started: 任务开始执行
    - task_progress: 任务进度更新（透传 run_task_chat 事件）
    - task_completed: 任务完成
    - task_failed: 任务失败
    - task_skipped: 任务被跳过（上游失败 + skip_continue）
    - all_done: 全部任务结束
    - error: DAG 校验错误（环/缺失依赖）

    验证：提交 3 任务 DAG，SSE 收到 3 个 completed 事件 + 1 个 all_done
    """
    import aiosqlite
    from database import get_db
    from engine.task_executor import BuilderTask, execute_dag, DAGCycleError, MissingDependencyError

    # ── 1. 验证 novel 存在 ──
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id FROM novels WHERE id = ?",
            (novel_id,),
        )
        if not rows:
            raise HTTPException(status_code=404, detail=f"Novel '{novel_id}' 不存在")

    # ── 2. 解析 BuilderTask 列表 ──
    try:
        builder_tasks = [BuilderTask(**t) for t in req.tasks]
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"任务格式错误: {e}")

    if not builder_tasks:
        raise HTTPException(status_code=422, detail="任务列表不能为空")

    # ── 3. SSE 流式执行 ──
    async def _generate():
        try:
            async for sse_evt in execute_dag(
                tasks=builder_tasks,
                novel_id=novel_id,
                context_config=req.context_config,
                chapter_num=req.chapter_num,
            ):
                yield sse_evt
        except (DAGCycleError, MissingDependencyError) as e:
            yield f"data: {json.dumps({'event': 'error', 'code': 'DAG_VALIDATION_ERROR', 'message': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("builder run 执行异常: %s", e)
            yield f"data: {json.dumps({'event': 'error', 'code': 'EXECUTION_ERROR', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        _generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ============================================================================
# BE-ORCH-03: task/templates/{id}/execute — 加载模板并执行
# ============================================================================


@router.post("/{novel_id}/task/templates/{template_id}/execute")
async def api_task_template_execute(novel_id: str, template_id: str):
    """BE-ORCH-03: 执行任务模板 — 加载模板 tasks_json → 调用 execute_dag

    流程：
    1. 验证 novel 存在
    2. 加载模板 tasks_json
    3. 解析为 BuilderTask 列表
    4. 调用 execute_dag 执行（SSE 流式推送）
    """
    import aiosqlite
    from database import get_db
    from engine.task_executor import BuilderTask, execute_dag, DAGCycleError, MissingDependencyError

    # ── 1. 验证 novel 存在 ──
    async with get_db() as db:
        novel_rows = await db.execute_fetchall(
            "SELECT id FROM novels WHERE id = ?", (novel_id,)
        )
        if not novel_rows:
            raise HTTPException(status_code=404, detail=f"Novel '{novel_id}' 不存在")

        # ── 2. 加载模板 ──
        tpl_rows = await db.execute_fetchall(
            "SELECT id, name, tasks_json FROM task_templates WHERE id = ?",
            (template_id,),
        )
        if not tpl_rows:
            raise HTTPException(status_code=404, detail=f"模板 '{template_id}' 不存在")

    template = dict(tpl_rows[0])
    tasks_data = template["tasks_json"]
    if isinstance(tasks_data, str):
        tasks_data = json.loads(tasks_data)

    if not tasks_data:
        raise HTTPException(status_code=422, detail="模板任务列表为空")

    # ── 3. 解析为 BuilderTask ──
    try:
        builder_tasks = [BuilderTask(**t) for t in tasks_data]
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"模板任务格式错误: {e}")

    # ── 4. SSE 流式执行 ──
    async def _generate():
        try:
            async for sse_evt in execute_dag(
                tasks=builder_tasks,
                novel_id=novel_id,
            ):
                yield sse_evt
        except (DAGCycleError, MissingDependencyError) as e:
            yield f"data: {json.dumps({'event': 'error', 'code': 'DAG_VALIDATION_ERROR', 'message': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.exception("模板执行异常: %s", e)
            yield f"data: {json.dumps({'event': 'error', 'code': 'EXECUTION_ERROR', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        _generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ============================================================================
# BE-FIX-03: POST /{novel_id}/execute — 统一指令执行（Orchestrator SSE）
# ============================================================================


@router.post("/{novel_id}/execute")
async def api_execute_instruction(novel_id: str, req: ExecuteInstructionRequest):
    """统一指令执行入口 — 根据 mode 自动路由 chapter/task 管线

    SSE 事件类型: status_change | complete | error
    """
    from database import get_db
    from engine.orchestrator import execute_instruction

    # 验证 novel 存在
    async with get_db() as db:
        rows = await db.execute_fetchall(
            "SELECT id FROM novels WHERE id = ?", (novel_id,)
        )
        if not rows:
            raise HTTPException(status_code=404, detail=f"Novel '{novel_id}' 不存在")

    async def _generate():
        async for sse_evt in execute_instruction(
            novel_id=novel_id,
            instruction=req.instruction,
            mode=req.mode,
            model=req.model,
        ):
            yield sse_evt

    return StreamingResponse(
        _generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
