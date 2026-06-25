"""剧情设计图 — PlotDesignGraph 编译

7 个 Agent Node + interrupt() 人机协作。
编译后的 Graph 注册到 Supervisor。
"""

from __future__ import annotations

import logging
import json as _json
from datetime import datetime, timezone

from langgraph.graph import StateGraph, END
from langgraph.types import interrupt, Command

from engine.graph.states import PlotDesignState
from engine.graph.plot_design_nodes import (
    outline_node,
    storyline_node,
    foreshadow_node,
    cast_rel_node,
    world_check_node,
    beat_allocate_node,
    human_review_node,
)
from engine.graph.checkpoint import create_checkpointer
from engine.graph.supervisor import get_supervisor

from database import get_db
import aiosqlite

logger = logging.getLogger("shuxia.plot_design_graph")



# ponytail: data validation — empty AI output should error, not reach review
def _plot_design_is_meaningful(state: dict) -> bool:
    """检查剧情设计产出是否有实际内容
    ponytail: outline+storylines 必须非空，其余至少 2/3 非空
    """
    outline = state.get("outline")
    storylines = state.get("storylines")
    foreshadows = state.get("foreshadows")
    cast_relations = state.get("cast_relations")
    beat_allocation = state.get("beat_allocation")

    if not outline or not isinstance(outline, dict):
        return False
    volumes = outline.get("volumes", [])
    if not volumes or not isinstance(volumes, list) or len(volumes) == 0:
        return False
    if not storylines or not isinstance(storylines, list) or len(storylines) == 0:
        return False

    extra = 0
    if foreshadows and isinstance(foreshadows, list) and len(foreshadows) > 0:
        extra += 1
    if cast_relations and isinstance(cast_relations, dict) and len(cast_relations) > 0:
        extra += 1
    if beat_allocation and isinstance(beat_allocation, list) and len(beat_allocation) > 0:
        extra += 1
    return extra >= 2

# ============================================================================
# 并行 Fan-out 的 Send 路由
# ============================================================================


def fanout_after_foreshadow(state: PlotDesignState) -> list:
    """伏笔设计完成后，分叉到角色关系和世界观校验（并行）"""
    from langgraph.types import Send
    return [
        Send("角色关系分析师", state),
        Send("世界观校验师", state),
    ]


def merge_after_parallel(state: PlotDesignState) -> str:
    """并行节点完成后汇合到节拍分配器"""
    return "节拍分配器"


# ============================================================================
# interrupt 路由：人工审阅
# ============================================================================


def after_beat_allocate(state: PlotDesignState) -> str:
    """节拍分配完成后 → 进入人工审阅，触发 interrupt"""
    return "人工审阅"


def human_review_route(state: PlotDesignState) -> str:
    """人工审阅节点：暂停执行。

    在 compile 时通过 interrupt_before 实现，此函数用于占位路由。
    """
    return END


# ============================================================================
# Graph 构建
# ============================================================================


def build_plot_design_graph() -> StateGraph:
    """构建 PlotDesignGraph。

    Graph 结构：
    START → 大纲规划师 → 故事线设计师 → 伏笔设计师
         → [角色关系分析师 | 世界观校验师] (并行)
         → 节拍分配器 → 人工审阅 → END
    """

    builder = StateGraph(PlotDesignState)

    # ── 注册节点 ──
    builder.add_node("大纲规划师", outline_node)
    builder.add_node("故事线设计师", storyline_node)
    builder.add_node("伏笔设计师", foreshadow_node)
    builder.add_node("角色关系分析师", cast_rel_node)
    builder.add_node("世界观校验师", world_check_node)
    builder.add_node("节拍分配器", beat_allocate_node)
    builder.add_node("人工审阅", human_review_node)

    # ── 顺序边 ──
    builder.add_edge("大纲规划师", "故事线设计师")
    builder.add_edge("故事线设计师", "伏笔设计师")

    # ── 并行 Fan-out：伏笔设计师 → [角色关系分析师, 世界观校验师] ──
    builder.add_conditional_edges("伏笔设计师", fanout_after_foreshadow)

    # 并行汇合 → 节拍分配器
    builder.add_edge("角色关系分析师", "节拍分配器")
    builder.add_edge("世界观校验师", "节拍分配器")

    # ── 顺序：节拍分配器 → 人工审阅 → END ──
    builder.add_edge("节拍分配器", "人工审阅")
    builder.add_edge("人工审阅", END)

    # ── 入口 ──
    builder.set_entry_point("大纲规划师")

    return builder


async def compile_plot_design_graph():
    """编译 PlotDesignGraph 并注入 Checkpointer + interrupt。

    interrupt_before=["人工审阅"] → 在人工审阅节点前暂停，等待 Command(resume=...)
    """
    builder = build_plot_design_graph()
    checkpointer = await create_checkpointer()

    graph = builder.compile(
        checkpointer=checkpointer,
        interrupt_before=["人工审阅"],
    )
    return graph


# ============================================================================
# 注册到 Supervisor
# ============================================================================


async def register_plot_design():
    """将编译好的 PlotDesignGraph 挂载到 Supervisor"""
    supervisor = await get_supervisor()
    graph = await compile_plot_design_graph()
    supervisor.plot_graph = graph
    logger.info("PlotDesignGraph 已注册到 Supervisor")
    return graph


# ============================================================================
# 便捷运行函数
# ============================================================================


async def run_plot_design(
    novel_id: str,
    novel_title: str,
    subculture_package_id: str,
    genre_pack_id: str | None = None,
    taboos: list[str] | None = None,
) -> dict:
    """运行剧情设计流程。

    返回：
    - 如果在人工审阅前被 interrupt: {"status": "interrupted", "state": ...}
    - 如果通过人工审阅完成: {"status": "completed", "state": ...}
    """
    graph = (await get_supervisor()).plot_graph
    if graph is None:
        graph = await register_plot_design()

    from engine.graph.checkpoint import thread_config

    initial_state: PlotDesignState = {
        "novel_id": novel_id,
        "novel_title": novel_title,
        "subculture_package_id": subculture_package_id,
        "genre_pack_id": genre_pack_id or "",
        "outline": None,
        "storylines": None,
        "foreshadows": None,
        "cast_relations": None,
        "world_check_result": None,
        "beat_allocation": None,
        "human_review_paused": False,
        "human_confirmed": False,
        "chat_log": [],
        "error": None,
    }

    config = thread_config(novel_id)

    # 逐事件执行（interrupt_before=["人工审阅"] 会在此暂停）
    final_state = None
    async for event in graph.astream(initial_state, config, stream_mode="values"):
        final_state = event

    # stream 结束后，检查 graph 是否在人工审阅前被 interrupt_before 暂停
    try:
        current_state = await graph.aget_state(config)
        if current_state and current_state.next == ("人工审阅",):
            logger.info("剧情设计暂停——等待人工审阅 (novel_id=%s)", novel_id)
            return {"status": "interrupted", "state": current_state.values}
    except Exception as e:
        logger.warning("检查 interrupt 状态失败: %s", e)

    return {"status": "completed", "state": final_state}


async def resume_plot_design(novel_id: str, confirmed: bool = True, feedback: str | None = None) -> dict:
    """恢复人工审阅后的剧情设计执行。

    interrupt_before 暂停后，用 Command(resume=None) 继续执行。
    确认后执行「人工审阅」节点 → 更新状态 → 结束。
    """
    graph = (await get_supervisor()).plot_graph
    if graph is None:
        return {"status": "error", "error": "PlotDesignGraph 未初始化"}

    from engine.graph.checkpoint import thread_config
    config = thread_config(novel_id)

    if not confirmed:
        # 用户拒绝 → 存储反馈后结束
        reason = feedback or "用户取消剧情设计"
        await graph.aupdate_state(
            config,
            {"human_confirmed": False, "error": reason, "reject_feedback": feedback or ""},
        )
        return {"status": "cancelled", "state": {"error": reason, "reject_feedback": feedback or ""}}

    # 用户确认 → 用 update_state 注入确认标记，然后继续执行
    await graph.aupdate_state(
        config,
        {"human_review_paused": False},
    )
    final_state = None
    async for event in graph.astream(None, config, stream_mode="values"):
        final_state = event

    return {"status": "completed", "state": final_state}

async def stream_plot_design(
    novel_id: str,
    novel_title: str,
    subculture_package_id: str,
    genre_pack_id: str | None = None,
):
    """SSE 流式运行剧情设计图 — 逐节点产出事件。

    Yields:
        {"event": "outline"|"storyline"|"foreshadow"|"cast_rel"|
                 "world_check"|"beat_allocate"|"interrupted"|
                 "completed"|"error", "state": ...}
    """
    graph = (await get_supervisor()).plot_graph
    if graph is None:
        graph = await register_plot_design()

    from engine.graph.checkpoint import thread_config

    initial_state: PlotDesignState = {
        "novel_id": novel_id,
        "novel_title": novel_title,
        "subculture_package_id": subculture_package_id,
        "genre_pack_id": genre_pack_id or "",
        "outline": None,
        "storylines": None,
        "foreshadows": None,
        "cast_relations": None,
        "world_check_result": None,
        "beat_allocation": None,
        "human_review_paused": False,
        "human_confirmed": False,
        "chat_log": [],
        "error": None,
    }

    config = thread_config(novel_id)
    logger.debug("stream_plot_design called for novel=%s", novel_id)

    # ponytail: node → chat summary mapping
    _node_summaries = {
        "大纲规划师": lambda r: f"大纲规划完成，产出 {len((r.get('outline') or {}).get('volumes', []))} 卷结构",
        "故事线设计师": lambda r: f"故事线设计完成，{len(r.get('storylines') or [])} 条故事线",
        "伏笔设计师": lambda r: f"伏笔埋设完成，{len(r.get('foreshadows') or [])} 条伏笔",
        "角色关系分析师": lambda r: f"角色关系分析完成，{len(r.get('cast_relations') or {})} 名角色",
        "世界观校验师": lambda r: f"世界观校验{'通过' if (r.get('world_check_result') or {}).get('passed') else '发现问题'}",
        "节拍分配器": lambda r: f"节拍分配完成，{len(r.get('beat_allocation') or [])} 个章节节拍",
    }
    _agent_labels = {
        "大纲规划师": "outline", "故事线设计师": "storyline", "伏笔设计师": "foreshadow",
        "角色关系分析师": "cast_rel", "世界观校验师": "world_check", "节拍分配器": "beat_allocate",
    }

    try:
        import time as _time
        _chat_log = []  # collect messages during streaming, write to checkpoint at end
        async for event in graph.astream(initial_state, config, stream_mode="updates"):
            for node_name, node_result in event.items():
                label = _agent_labels.get(node_name, "")
                summary_fn = _node_summaries.get(node_name)
                summary = summary_fn(node_result) if summary_fn else ""

                # thinking: started
                yield {"event": "thinking", "node": label, "status": "started", "text": f"{node_name}正在分析…"}

                # output event
                if node_name == "大纲规划师":
                    yield {"event": "outline", "state": node_result}
                elif node_name == "故事线设计师":
                    yield {"event": "storyline", "state": node_result}
                elif node_name == "伏笔设计师":
                    yield {"event": "foreshadow", "state": node_result}
                elif node_name == "角色关系分析师":
                    yield {"event": "cast_rel", "state": node_result}
                elif node_name == "世界观校验师":
                    yield {"event": "world_check", "state": node_result}
                elif node_name == "节拍分配器":
                    yield {"event": "beat_allocate", "state": node_result}

                # thinking: done
                yield {"event": "thinking", "node": label, "status": "done", "text": summary}

                # collect chat message for final checkpoint update
                msg = {
                    "id": f"{label}-{int(_time.time()*1000)}",
                    "session_id": "",
                    "role": node_name,
                    "content": summary,
                    "node_name": node_name,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
                _chat_log.append(msg)

        # stream 结束后保存 chat_log 到 checkpoint
        if _chat_log:
            await graph.aupdate_state(config, {"chat_log": _chat_log})

        # 检查是否停在 interrupt_before 人工审阅
        current_state = await graph.aget_state(config)
        if current_state and current_state.next == ("人工审阅",):
            values = current_state.values
            if not _plot_design_is_meaningful(values):
                yield {"event": "error", "state": {"error": "AI 产出为空，请检查 LLM_API_KEY 是否配置正确后重试"}}
                return
            # 更新 checkpoint 状态: 标记 human_review_paused
            await graph.aupdate_state(config, {"human_review_paused": True, "chat_log": _chat_log})
            values["human_review_paused"] = True
            values["chat_log"] = _chat_log
            # 持久化 chat_log 到 DB
            await _persist_chat_log(novel_id, _chat_log)
            yield {"event": "interrupted", "state": values}
        else:
            # 持久化 chat_log 到 DB（完成时也写）
            if _chat_log:
                await _persist_chat_log(novel_id, _chat_log)
            yield {"event": "completed", "state": current_state.values if current_state else {}}
    except Exception as e:
        logger.exception("stream_plot_design 异常")
        yield {"event": "error", "state": {"error": str(e)}}


async def _persist_chat_log(novel_id: str, chat_log: list[dict]) -> None:
    """将 AI Chat 日志写入 chat_logs 表（幂等：先删后插）"""
    try:
        async with get_db() as db:
            await db.execute("DELETE FROM chat_logs WHERE novel_id = ?", (novel_id,))
            for msg in chat_log:
                await db.execute(
                    "INSERT INTO chat_logs (id, novel_id, session_id, role, content, node_name, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        msg.get("id", ""),
                        novel_id,
                        msg.get("session_id", ""),
                        msg.get("role", ""),
                        msg.get("content", ""),
                        msg.get("node_name", ""),
                        msg.get("created_at", ""),
                    ),
                )
            await db.commit()
    except Exception:
        logger.exception("持久化 chat_log 失败")