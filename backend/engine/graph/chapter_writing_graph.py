"""章级写作图 — ChapterWritingGraph 编译

11 个节点 + 并行 Fan-out + 条件路由修正循环（5 轮上限）。
"""

from __future__ import annotations

import logging

from langgraph.graph import StateGraph, END
from langgraph.types import Send

from engine.graph.states import WriterState
from engine.graph.chapter_writing_nodes import (
    doc_gate_node,
    context_node,
    voice_node,
    beat_node,
    foreshadow_push_node,
    prose_node,
    review_node,
    revise_node,
    sync_node,
    escalate_node,
)
from engine.graph.checkpoint import create_checkpointer, thread_config
from engine.graph.supervisor import get_supervisor

logger = logging.getLogger("shuxia.chapter_writing_graph")


# ============================================================================
# 路由函数
# ============================================================================


def fanout_after_context(state: WriterState) -> list[Send]:
    """上下文构建完成后，并行分叉到三个 Agent"""
    return [
        Send("文风分析师", state),
        Send("节拍规划师", state),
        Send("伏笔推进器", state),
    ]


def route_after_review(state: WriterState) -> str:
    """审查完成后条件路由：

    - pass → 状态同步器 → END
    - fail & revision_count < 5 → 定向修正器 → loop 回审查员
    - fail & revision_count >= 5 → 升级节点 → END
    """
    review = state.get("review_result") or {}
    revision_count = state.get("revision_count", 0)
    max_rounds = 5

    if review.get("passed"):
        logger.info("审查通过 → 状态同步器")
        return "状态同步器"

    if revision_count < max_rounds:
        logger.info("审查未通过 (第%d轮) → 定向修正器", revision_count + 1)
        return "定向修正器"

    logger.warning("审查 %d 轮未通过，升级人工介入", max_rounds)
    return "升级节点"


def route_after_gate(state: WriterState) -> str:
    """门禁检查后路由：

    - passed → 上下文构建器
    - not passed → END（直接返回错误）
    """
    gate = state.get("doc_gate_result") or {}
    if gate.get("passed"):
        return "上下文构建器"
    logger.warning("文档门禁未通过: %s", gate.get("missing_items", []))
    return END


# ============================================================================
# Graph 构建
# ============================================================================


def build_chapter_writing_graph() -> StateGraph:
    """构建 ChapterWritingGraph。

    Graph 结构：
    START → 文档门禁 → (条件路由) → 上下文构建器
         → [文风分析师 | 节拍规划师 | 伏笔推进器] (并行)
         → 正文生成器 → 审查员
         → (条件路由):
             pass → 状态同步器 → END
             fail → 定向修正器 → 审查员 (loop)
             fail×5 → 升级节点 → END
    """

    builder = StateGraph(WriterState)

    # ── 注册节点 ──
    logger.debug(f"doc_gate_node id={id(doc_gate_node)}")
    builder.add_node("文档门禁", doc_gate_node)
    builder.add_node("上下文构建器", context_node)
    builder.add_node("文风分析师", voice_node)
    builder.add_node("节拍规划师", beat_node)
    builder.add_node("伏笔推进器", foreshadow_push_node)
    builder.add_node("正文生成器", prose_node)
    builder.add_node("审查员", review_node)
    builder.add_node("定向修正器", revise_node)
    builder.add_node("状态同步器", sync_node)
    builder.add_node("升级节点", escalate_node)

    # ── 边 ──
    # 入口
    builder.set_entry_point("文档门禁")

    # 门禁 → 条件路由
    builder.add_conditional_edges("文档门禁", route_after_gate)

    # 上下文构建器 → 并行 Fan-out
    builder.add_conditional_edges("上下文构建器", fanout_after_context)

    # 并行汇聚 → 正文生成器
    builder.add_edge("文风分析师", "正文生成器")
    builder.add_edge("节拍规划师", "正文生成器")
    builder.add_edge("伏笔推进器", "正文生成器")

    # 正文生成器 → 审查员
    builder.add_edge("正文生成器", "审查员")

    # 审查员 → 条件路由
    builder.add_conditional_edges("审查员", route_after_review)

    # 定向修正器 → 审查员（修正循环）
    builder.add_edge("定向修正器", "审查员")

    # 状态同步器 / 升级节点 → END
    builder.add_edge("状态同步器", END)
    builder.add_edge("升级节点", END)

    return builder


async def compile_chapter_writing_graph():
    """编译 ChapterWritingGraph 并注入 Checkpointer"""
    builder = build_chapter_writing_graph()
    checkpointer = await create_checkpointer()
    graph = builder.compile(checkpointer=checkpointer)
    return graph


# ============================================================================
# 注册到 Supervisor
# ============================================================================


async def register_chapter_writing():
    """将编译好的 ChapterWritingGraph 挂载到 Supervisor"""
    supervisor = await get_supervisor()
    graph = await compile_chapter_writing_graph()
    supervisor.chapter_graph = graph
    logger.info("ChapterWritingGraph 已注册到 Supervisor")
    return graph


# ============================================================================
# 便捷运行函数
# ============================================================================


async def run_chapter_writing(
    novel_id: str,
    chapter_number: int,
    scene_description: str,
    characters_in_scene: list[str],
    *,
    chapter_title: str | None = None,
    subculture_package_id: str = "",
) -> dict:
    """运行章级写作流程（非流式，返回最终结果）。

    Args:
        novel_id: 小说ID
        chapter_number: 章号
        scene_description: 场景描述
        characters_in_scene: 出场角色列表
        chapter_title: 章标题（可选）
        subculture_package_id: 亚文化包ID

    Returns:
        {"status": "completed"|"gate_failed"|"error", "state": ..., "error": ...}
    """
    result = None
    async for event in stream_chapter_writing(
        novel_id=novel_id,
        chapter_number=chapter_number,
        scene_description=scene_description,
        characters_in_scene=characters_in_scene,
        chapter_title=chapter_title,
        subculture_package_id=subculture_package_id,
    ):
        result = event

    if result is None:
        return {"status": "error", "state": {}, "error": "no result"}

    status = result.get("event", "completed")
    state = result.get("state", {})
    error = state.get("error", "") if isinstance(state, dict) else ""

    gate = (state or {}).get("doc_gate_result") or {}
    if not gate.get("passed") and result.get("event") == "doc_gate":
        return {
            "status": "gate_failed",
            "state": state,
            "error": f"文档门禁未通过: {gate.get('missing_items', [])}",
        }

    if error:
        return {"status": "error", "state": state, "error": error}

    return {"status": "completed", "state": state}


async def stream_chapter_writing(
    novel_id: str,
    chapter_number: int,
    scene_description: str,
    characters_in_scene: list[str],
    *,
    chapter_title: str | None = None,
    subculture_package_id: str = "",
):
    """流式运行章级写作流程 — 渐进产出 node 事件 + 正文分块。

    Yields:
        {"event": "doc_gate"|"context"|"voice"|"beat"|"foreshadow"|
                 "prose_chunk"|"prose_done"|"review"|"sync"|"error",
         "state": ..., "text": "..."}
    """
    logger.debug(f"stream_chapter_writing novel={novel_id}")
    graph = (await get_supervisor()).chapter_graph
    if graph is None:
        graph = await register_chapter_writing()

    if not subculture_package_id:
        import aiosqlite
        from database import get_db
        async with get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT subculture_package_id FROM novels WHERE id = ?",
                (novel_id,),
            )
            if rows:
                subculture_package_id = rows[0]["subculture_package_id"] or ""

    initial_state: WriterState = {
        "novel_id": novel_id,
        "subculture_package_id": subculture_package_id,
        "chapter_number": chapter_number,
        "chapter_title": chapter_title,
        "scene_description": scene_description,
        "characters_in_scene": characters_in_scene,
        "doc_gate_result": None,
        "context_layers": None,
        "beat_plan": None,
        "foreshadows_to_push": None,
        "voice_profile": None,
        "draft": None,
        "review_result": None,
        "revision_count": 0,
        "final_draft": None,
        "error": None,
    }

    config = thread_config(novel_id, chapter_number)
    previous_node = ""

    async for event in graph.astream(initial_state, config, stream_mode="updates"):
        for node_name, node_result in event.items():
            if node_name == "文档门禁":
                yield {"event": "doc_gate", "state": node_result}
                gate = node_result.get("doc_gate_result") or {}
                if not gate.get("passed"):
                    return  # 门禁未通过，终止

            elif node_name == "上下文构建器":
                yield {"event": "context", "state": node_result}

            elif node_name == "文风分析师":
                yield {"event": "voice", "state": node_result}
                previous_node = node_name

            elif node_name == "节拍规划师":
                yield {"event": "beat", "state": node_result}

            elif node_name == "伏笔推进器":
                yield {"event": "foreshadow", "state": node_result}

            elif node_name == "正文生成器":
                draft = node_result.get("draft", "")
                # 渐进分块（模拟流式，每 20 字 yield 一次）
                chunk_size = 20
                for i in range(0, len(draft), chunk_size):
                    chunk = draft[i:i+chunk_size]
                    yield {"event": "prose_chunk", "state": node_result, "text": chunk}
                yield {"event": "prose_done", "state": node_result}

            elif node_name == "审查员":
                yield {"event": "review", "state": node_result}

            elif node_name == "定向修正器":
                yield {"event": "revise", "state": node_result}

            elif node_name == "状态同步器":
                yield {"event": "sync", "state": node_result}

            elif node_name == "升级节点":
                yield {"event": "escalate", "state": node_result, "text": "5轮修正未通过，已升级至人工审查"}

    # 最终
    yield {"event": "done", "state": node_result if 'node_result' in dir() else {}}